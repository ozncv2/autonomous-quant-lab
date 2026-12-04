"""Low-memory columnar spooling and disk-backed read-only mmap helpers for large tables."""

import atexit
from collections import deque
from collections.abc import Iterable
import mmap
import os
from pathlib import Path
import tempfile
import weakref

import numpy as np
import pandas as pd


MMAP_ROW_THRESHOLD = 2_000_000
CHUNK_ROWS = 4_000_000

_WINDOWS_MMAPS: list[tuple[weakref.ReferenceType, Path]] = []


def _cleanup_windows_path(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def _cleanup_windows_atexit() -> None:
    for ref, path in list(_WINDOWS_MMAPS):
        mm = ref()
        if mm is not None:
            try:
                mm.close()
            except Exception:
                pass
        _cleanup_windows_path(path)
    _WINDOWS_MMAPS.clear()


if os.name == "nt":
    atexit.register(_cleanup_windows_atexit)


def _open_spool_file(directory: Path) -> tuple[object, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        mode="w+b", dir=directory, prefix=".hyblock-mmap-", suffix=".bin", delete=False,
    )
    return handle, Path(handle.name)


def _write_array(handle, array: np.ndarray, dtype: np.dtype) -> None:
    contiguous = np.ascontiguousarray(array, dtype=dtype)
    if contiguous.nbytes:
        handle.write(memoryview(contiguous).cast("B"))


def _finalize_mmap_file(handle, path: Path, dtype, count: int) -> np.ndarray:
    np_dtype = np.dtype(dtype)
    if count == 0:
        handle.close()
        _cleanup_windows_path(path)
        return np.empty(0, dtype=np_dtype)
    handle.flush()
    nbytes = count * np_dtype.itemsize
    mm = mmap.mmap(handle.fileno(), nbytes, access=mmap.ACCESS_READ)
    handle.close()
    if os.name != "nt":
        path.unlink(missing_ok=True)
    else:
        _WINDOWS_MMAPS.append((weakref.ref(mm), path))

        def _release(target: Path = path) -> None:
            _cleanup_windows_path(target)

        weakref.finalize(mm, _release)
    return np.frombuffer(mm, dtype=np_dtype)


def _minimal_code_dtype(n_categories: int) -> np.dtype:
    if n_categories <= 127:
        return np.dtype(np.int8)
    if n_categories <= 32767:
        return np.dtype(np.int16)
    return np.dtype(np.int32)


def _is_masked_dtype(dtype) -> bool:
    return isinstance(dtype, pd.core.arrays.masked.BaseMaskedDtype)


def _is_string_or_cat(dtype) -> bool:
    return isinstance(dtype, (pd.StringDtype, pd.CategoricalDtype))


def _build_categorical(codes: np.ndarray, categories: list, cat_dtype) -> pd.Categorical:
    cat_index = pd.Index(categories, dtype=cat_dtype)
    return pd.Categorical._simple_new(codes, pd.CategoricalDtype(categories=cat_index, ordered=False))


def _build_masked(data: np.ndarray, mask: np.ndarray, dtype):
    array_cls = dtype.construct_array_type()
    return array_cls(data, mask, copy=False)


class ColumnarBuilder:
    """Stream chunks column-by-column, spilling to disk-backed mmap once large."""

    def __init__(
        self,
        schema: dict[str, object],
        *,
        categorical_columns: set[str] | frozenset[str] = frozenset(),
        mmap_dir: Path | None = None,
        threshold: int | None = None,
    ) -> None:
        self.columns = list(schema)
        self.schema = dict(schema)
        self.categorical_columns = set(categorical_columns)
        self.mmap_dir = mmap_dir
        self.threshold = MMAP_ROW_THRESHOLD if threshold is None else threshold
        self.total_rows = 0
        self._spilled = False
        self._closed = False
        self._kinds: dict[str, str] = {}
        self._np_dtypes: dict[str, np.dtype] = {}
        self._masked_dtypes: dict[str, object] = {}
        self._cat_maps: dict[str, dict[object, int]] = {}
        self._cat_dtypes: dict[str, object] = {}
        self._mem: dict[str, list] = {}
        self._files: dict[str, tuple[object, Path]] = {}
        self._mask_files: dict[str, tuple[object, Path]] = {}

        for name, dtype in self.schema.items():
            if name in self.categorical_columns:
                self._kinds[name] = "categorical"
                self._np_dtypes[name] = np.dtype(np.int32)
                self._cat_maps[name] = {}
                self._cat_dtypes[name] = (
                    dtype.categories.dtype if isinstance(dtype, pd.CategoricalDtype)
                    else pd.StringDtype()
                )
                self._mem[name] = []
            elif _is_masked_dtype(dtype):
                self._kinds[name] = "masked"
                self._masked_dtypes[name] = dtype
                self._np_dtypes[name] = np.dtype(dtype.numpy_dtype)
                self._mem[name] = []
            else:
                self._kinds[name] = "numpy"
                self._np_dtypes[name] = np.dtype(dtype)
                self._mem[name] = []

    def __enter__(self) -> "ColumnarBuilder":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for store in (self._files, self._mask_files):
            for handle, path in store.values():
                try:
                    handle.close()
                except Exception:
                    pass
                _cleanup_windows_path(path)
            store.clear()
        self._mem.clear()

    def _spill_to_disk(self) -> None:
        if self._spilled or self.mmap_dir is None:
            return
        for name in self.columns:
            kind = self._kinds[name]
            handle, path = _open_spool_file(self.mmap_dir)
            self._files[name] = (handle, path)
            if kind == "masked":
                m_handle, m_path = _open_spool_file(self.mmap_dir)
                self._mask_files[name] = (m_handle, m_path)
                for data_chunk, mask_chunk in self._mem[name]:
                    _write_array(handle, data_chunk, self._np_dtypes[name])
                    _write_array(m_handle, mask_chunk, np.dtype(np.bool_))
            else:
                target_dtype = self._np_dtypes[name]
                for chunk in self._mem[name]:
                    _write_array(handle, chunk, target_dtype)
            self._mem[name].clear()
        self._spilled = True

    def encode_categorical(self, name: str, series: pd.Series) -> np.ndarray:
        cat_map = self._cat_maps[name]
        if isinstance(series.dtype, pd.CategoricalDtype):
            cats = series.cat.categories
            if len(cats) and not cat_map and not isinstance(cats.dtype, pd.StringDtype):
                self._cat_dtypes[name] = cats.dtype
            lut = np.empty(len(cats), dtype=np.int32)
            for idx, val in enumerate(cats):
                code = cat_map.get(val)
                if code is None:
                    code = len(cat_map)
                    cat_map[val] = code
                lut[idx] = code
            raw_codes = series.cat.codes.to_numpy(copy=False)
            out = np.full(len(raw_codes), -1, dtype=np.int32)
            valid = raw_codes >= 0
            if valid.any():
                out[valid] = lut[raw_codes[valid]]
            return out
        raw_codes, uniques = pd.factorize(series, sort=False, use_na_sentinel=True)
        lut = np.empty(len(uniques), dtype=np.int32)
        for idx, val in enumerate(uniques):
            code = cat_map.get(val)
            if code is None:
                code = len(cat_map)
                cat_map[val] = code
            lut[idx] = code
        out = np.full(len(raw_codes), -1, dtype=np.int32)
        valid = raw_codes >= 0
        if valid.any():
            out[valid] = lut[raw_codes[valid]]
        return out

    def encode_constant_categorical(self, name: str, value: object, count: int) -> np.ndarray:
        cat_map = self._cat_maps[name]
        code = cat_map.get(value)
        if code is None:
            code = len(cat_map)
            cat_map[value] = code
        return np.full(count, code, dtype=np.int32)

    def extract_column(self, name: str, series: pd.Series):
        kind = self._kinds[name]
        if kind == "categorical":
            return self.encode_categorical(name, series)
        if kind == "masked":
            target_dtype = self._masked_dtypes[name]
            arr = series.array if series.dtype == target_dtype else series.astype(target_dtype).array
            return (
                np.ascontiguousarray(arr._data, dtype=self._np_dtypes[name]),
                np.ascontiguousarray(arr._mask, dtype=np.bool_),
            )
        return np.ascontiguousarray(series.to_numpy(dtype=self._np_dtypes[name], copy=False))

    def append_arrays(self, arrays: dict[str, object], count: int) -> None:
        if count == 0:
            return
        if not self._spilled and self.mmap_dir is not None and self.total_rows + count >= self.threshold:
            self._spill_to_disk()
        for name in self.columns:
            kind = self._kinds[name]
            item = arrays[name]
            if self._spilled:
                handle = self._files[name][0]
                if kind == "masked":
                    data_arr, mask_arr = item
                    _write_array(handle, data_arr, self._np_dtypes[name])
                    _write_array(self._mask_files[name][0], mask_arr, np.dtype(np.bool_))
                else:
                    _write_array(handle, item, self._np_dtypes[name])
            else:
                self._mem[name].append(item)
        self.total_rows += count

    def append_frame(self, frame: pd.DataFrame, *, constants: dict[str, object] | None = None) -> None:
        count = len(frame)
        if count == 0:
            return
        constants = constants or {}
        if count > CHUNK_ROWS:
            for start in range(0, count, CHUNK_ROWS):
                stop = min(count, start + CHUNK_ROWS)
                self.append_frame(frame.iloc[start:stop], constants=constants)
            return
        arrays = {}
        for name in self.columns:
            if name in constants:
                arrays[name] = self.encode_constant_categorical(name, constants[name], count)
            else:
                arrays[name] = self.extract_column(name, frame[name])
        self.append_arrays(arrays, count)

    def _raw_column_view(self, name: str) -> tuple[np.ndarray, object | None]:
        """Return a read-only 1D view of an accumulated numpy/categorical column."""
        dtype = self._np_dtypes[name]
        if self.total_rows == 0:
            return np.empty(0, dtype=dtype), None
        if not self._spilled:
            chunks = self._mem[name]
            arr = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
            return arr, None
        handle, _ = self._files[name]
        handle.flush()
        mm = mmap.mmap(handle.fileno(), self.total_rows * dtype.itemsize, access=mmap.ACCESS_READ)
        return np.frombuffer(mm, dtype=dtype), mm

    def sorted_category_codes(self, name: str) -> tuple[list, np.ndarray, np.dtype]:
        cat_map = self._cat_maps[name]
        sorted_cats = sorted(cat_map.keys())
        code_dtype = _minimal_code_dtype(len(sorted_cats))
        remap = np.empty(len(cat_map), dtype=code_dtype)
        for new_idx, val in enumerate(sorted_cats):
            remap[cat_map[val]] = new_idx
        return sorted_cats, remap, code_dtype

    def compute_order(self, keys: list[str]) -> np.ndarray:
        """Compute stable indirect sort order matching sequential stable sorts on reversed keys."""
        if self.total_rows <= 1:
            return np.arange(self.total_rows, dtype=np.int32 if self.total_rows < 2**31 else np.int64)
        idx_dtype = np.int32 if self.total_rows < 2**31 else np.int64
        order = None
        for key in reversed(keys):
            raw, mm = self._raw_column_view(key)
            try:
                if self._kinds[key] == "categorical":
                    _, remap, _ = self.sorted_category_codes(key)
                    if order is None:
                        vals = np.where(raw >= 0, remap[np.maximum(raw, 0)], -1)
                        order = np.argsort(vals, kind="mergesort").astype(idx_dtype, copy=False)
                        del vals
                    else:
                        sub = raw[order]
                        vals = np.where(sub >= 0, remap[np.maximum(sub, 0)], -1)
                        del sub
                        step = np.argsort(vals, kind="mergesort")
                        del vals
                        order = order[step]
                        del step
                else:
                    if order is None:
                        order = np.argsort(raw, kind="mergesort").astype(idx_dtype, copy=False)
                    else:
                        sub = raw[order]
                        step = np.argsort(sub, kind="mergesort")
                        del sub
                        order = order[step]
                        del step
            finally:
                if mm is not None:
                    del raw
                    mm.close()
        return order

    def is_monotonic_increasing(self, name: str) -> bool:
        if self.total_rows <= 1:
            return True
        raw, mm = self._raw_column_view(name)
        chunk = None
        try:
            for start in range(0, self.total_rows, CHUNK_ROWS):
                stop = min(self.total_rows, start + CHUNK_ROWS)
                chunk = raw[start:stop]
                if start > 0 and raw[start - 1] > chunk[0]:
                    return False
                if len(chunk) > 1 and not bool(np.all(chunk[:-1] <= chunk[1:])):
                    return False
            return True
        finally:
            chunk = None
            raw = None
            if mm is not None:
                mm.close()

    def _remap_and_reorder_cat_disk(self, name: str, order: np.ndarray | None) -> pd.Categorical:
        sorted_cats, remap, code_dtype = self.sorted_category_codes(name)
        old_handle, old_path = self._files.pop(name)
        old_handle.flush()
        n = self.total_rows
        old_mm = mmap.mmap(old_handle.fileno(), n * np.dtype(np.int32).itemsize, access=mmap.ACCESS_READ)
        old_arr = np.frombuffer(old_mm, dtype=np.int32)
        new_handle, new_path = _open_spool_file(self.mmap_dir)
        raw_chunk = None
        try:
            for start in range(0, n, CHUNK_ROWS):
                stop = min(n, start + CHUNK_ROWS)
                raw_chunk = old_arr[order[start:stop]] if order is not None else old_arr[start:stop]
                mapped = np.full(len(raw_chunk), -1, dtype=code_dtype)
                valid = raw_chunk >= 0
                if valid.any():
                    mapped[valid] = remap[raw_chunk[valid]]
                _write_array(new_handle, mapped, code_dtype)
                raw_chunk = None
                del mapped, valid
        except BaseException:
            new_handle.close()
            _cleanup_windows_path(new_path)
            raise
        finally:
            raw_chunk = None
            old_arr = None
            old_mm.close()
            old_handle.close()
            _cleanup_windows_path(old_path)
        ro_codes = _finalize_mmap_file(new_handle, new_path, code_dtype, n)
        return _build_categorical(ro_codes, sorted_cats, self._cat_dtypes[name])

    def _reorder_array_disk(self, store: dict, name: str, dtype: np.dtype, order: np.ndarray) -> np.ndarray:
        old_handle, old_path = store.pop(name)
        old_handle.flush()
        n = self.total_rows
        old_mm = mmap.mmap(old_handle.fileno(), n * dtype.itemsize, access=mmap.ACCESS_READ)
        old_arr = np.frombuffer(old_mm, dtype=dtype)
        new_handle, new_path = _open_spool_file(self.mmap_dir)
        chunk = None
        try:
            for start in range(0, n, CHUNK_ROWS):
                stop = min(n, start + CHUNK_ROWS)
                chunk = np.ascontiguousarray(old_arr[order[start:stop]], dtype=dtype)
                _write_array(new_handle, chunk, dtype)
                chunk = None
        except BaseException:
            new_handle.close()
            _cleanup_windows_path(new_path)
            raise
        finally:
            chunk = None
            old_arr = None
            old_mm.close()
            old_handle.close()
            _cleanup_windows_path(old_path)
        return _finalize_mmap_file(new_handle, new_path, dtype, n)

    def finalize(self, *, order: np.ndarray | None = None) -> pd.DataFrame:
        n = self.total_rows
        if n == 0:
            self.close()
            result_cols = {}
            for name in self.columns:
                kind = self._kinds[name]
                if kind == "categorical":
                    result_cols[name] = _build_categorical(
                        np.empty(0, dtype=np.int8), [], self._cat_dtypes[name],
                    )
                elif kind == "masked":
                    result_cols[name] = _build_masked(
                        np.empty(0, dtype=self._np_dtypes[name]),
                        np.empty(0, dtype=np.bool_),
                        self._masked_dtypes[name],
                    )
                else:
                    result_cols[name] = np.empty(0, dtype=self._np_dtypes[name])
            return pd.DataFrame(result_cols, copy=False)

        result_cols = {}
        if not self._spilled:
            for name in self.columns:
                kind = self._kinds[name]
                chunks = self._mem.pop(name)
                if kind == "categorical":
                    sorted_cats, remap, code_dtype = self.sorted_category_codes(name)
                    raw = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
                    del chunks
                    if order is not None:
                        raw = raw[order]
                    mapped = np.full(len(raw), -1, dtype=code_dtype)
                    valid = raw >= 0
                    if valid.any():
                        mapped[valid] = remap[raw[valid]]
                    del raw, valid
                    result_cols[name] = _build_categorical(mapped, sorted_cats, self._cat_dtypes[name])
                elif kind == "masked":
                    data_arr = chunks[0][0] if len(chunks) == 1 else np.concatenate([c[0] for c in chunks])
                    mask_arr = chunks[0][1] if len(chunks) == 1 else np.concatenate([c[1] for c in chunks])
                    del chunks
                    if order is not None:
                        data_arr = data_arr[order]
                        mask_arr = mask_arr[order]
                    result_cols[name] = _build_masked(data_arr, mask_arr, self._masked_dtypes[name])
                else:
                    arr = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
                    del chunks
                    if order is not None:
                        arr = arr[order]
                    result_cols[name] = arr
            self._closed = True
            return pd.DataFrame(result_cols, copy=False)

        for name in self.columns:
            kind = self._kinds[name]
            if kind == "categorical":
                result_cols[name] = self._remap_and_reorder_cat_disk(name, order)
            elif kind == "masked":
                dtype = self._np_dtypes[name]
                if order is None:
                    d_handle, d_path = self._files.pop(name)
                    m_handle, m_path = self._mask_files.pop(name)
                    data_arr = _finalize_mmap_file(d_handle, d_path, dtype, n)
                    mask_arr = _finalize_mmap_file(m_handle, m_path, np.bool_, n)
                else:
                    data_arr = self._reorder_array_disk(self._files, name, dtype, order)
                    mask_arr = self._reorder_array_disk(self._mask_files, name, np.dtype(np.bool_), order)
                result_cols[name] = _build_masked(data_arr, mask_arr, self._masked_dtypes[name])
            else:
                dtype = self._np_dtypes[name]
                if order is None:
                    handle, path = self._files.pop(name)
                    result_cols[name] = _finalize_mmap_file(handle, path, dtype, n)
                else:
                    result_cols[name] = self._reorder_array_disk(self._files, name, dtype, order)
        self._closed = True
        return pd.DataFrame(result_cols, copy=False)


def _schema_from_frames(frames: list[pd.DataFrame], columns: list[str]) -> tuple[dict[str, object], set[str]]:
    first = frames[0]
    schema: dict[str, object] = {}
    cat_cols: set[str] = set()
    for name in columns:
        dtype = first[name].dtype
        if _is_string_or_cat(dtype):
            cat_cols.add(name)
            schema[name] = dtype
        else:
            schema[name] = dtype
    return schema, cat_cols


def finalize_hyblock_frame(
    frame: pd.DataFrame,
    columns: list[str],
    *,
    mmap_dir: Path | None = None,
    threshold: int | None = None,
) -> pd.DataFrame:
    """Ensure exact column order, categorical strings, and monotonic available_ts without duplicating large frames."""
    has_string = any(isinstance(frame[name].dtype, pd.StringDtype) for name in columns)
    same_cols = list(frame.columns) == columns
    avail = frame["available_ts"].to_numpy(copy=False)
    is_mono = len(avail) <= 1
    if not is_mono:
        is_mono = True
        for start in range(0, len(avail), CHUNK_ROWS):
            stop = min(len(avail), start + CHUNK_ROWS)
            chunk = avail[start:stop]
            if start > 0 and avail[start - 1] > chunk[0]:
                is_mono = False
                break
            if len(chunk) > 1 and not bool(np.all(chunk[:-1] <= chunk[1:])):
                is_mono = False
                break
    if same_cols and not has_string and is_mono:
        if isinstance(frame.index, pd.RangeIndex) and frame.index.start == 0 and frame.index.step == 1:
            return frame
        return frame.reset_index(drop=True)
    return concat_and_sort_hyblock([frame], columns, mmap_dir=mmap_dir, threshold=threshold)


def concat_and_sort_hyblock(
    frames: Iterable[pd.DataFrame],
    columns: list[str],
    *,
    mmap_dir: Path | None = None,
    threshold: int | None = None,
) -> pd.DataFrame:
    """Concatenate Hyblock frames and stably sort by available_ts with low peak memory."""
    iterator = iter(frames)
    first = next(iterator)
    schema, cat_cols = _schema_from_frames([first], columns)
    with ColumnarBuilder(schema, categorical_columns=cat_cols, mmap_dir=mmap_dir, threshold=threshold) as builder:
        if not first.empty:
            builder.append_frame(first)
        del first
        for frame in iterator:
            if not frame.empty:
                builder.append_frame(frame)
            del frame
        order = None if builder.is_monotonic_increasing("available_ts") else builder.compute_order(["available_ts"])
        return builder.finalize(order=order)


def perturb_numeric_column(
    series: pd.Series,
    perturbation: str,
    *,
    mmap_dir: Path | None = None,
    threshold: int | None = None,
) -> tuple[pd.Series | None, bool]:
    """Perturb finite values of a numeric column ('zero' or 'reverse') with minimal anonymous RAM."""
    limit = MMAP_ROW_THRESHOLD if threshold is None else threshold
    n = len(series)
    if n == 0:
        return None, False
    is_masked = _is_masked_dtype(series.dtype)
    if is_masked:
        arr_obj = series.array
        valid = (~arr_obj._mask) & np.isfinite(arr_obj._data)
        if not valid.any():
            return None, False
        data = np.array(arr_obj._data, copy=True)
        if perturbation == "zero":
            data[valid] = 0
        elif perturbation == "reverse":
            data[valid] = data[valid][::-1]
        else:
            raise ValueError(f"Unknown perturbation: {perturbation}")
        masked = _build_masked(data, np.array(arr_obj._mask, copy=True), series.dtype)
        return pd.Series(masked, index=series.index, name=series.name, copy=False), True
    raw = series.to_numpy(copy=False)
    out_dtype = np.dtype(raw.dtype)

    n_finite = 0
    for start in range(0, n, CHUNK_ROWS):
        stop = min(n, start + CHUNK_ROWS)
        n_finite += int(np.isfinite(raw[start:stop]).sum())
    if n_finite == 0:
        return None, False

    if perturbation == "zero":
        if n_finite == n and not is_masked:
            zero_view = np.broadcast_to(np.zeros((), dtype=out_dtype), (n,))
            return pd.Series(zero_view, index=series.index, name=series.name, copy=False), True
        if mmap_dir is not None and n >= limit:
            handle, path = _open_spool_file(mmap_dir)
            try:
                for start in range(0, n, CHUNK_ROWS):
                    stop = min(n, start + CHUNK_ROWS)
                    chunk = np.array(raw[start:stop], dtype=out_dtype, copy=True)
                    chunk[np.isfinite(chunk)] = 0
                    _write_array(handle, chunk, out_dtype)
                    del chunk
            except BaseException:
                handle.close()
                _cleanup_windows_path(path)
                raise
            arr = _finalize_mmap_file(handle, path, out_dtype, n)
            return pd.Series(arr, index=series.index, name=series.name, copy=False), True
        values = np.array(raw, dtype=out_dtype, copy=True)
        values[np.isfinite(values)] = 0
        return pd.Series(values, index=series.index, name=series.name, copy=False), True

    if perturbation == "reverse":
        if mmap_dir is not None and n >= limit:
            handle, path = _open_spool_file(mmap_dir)
            try:
                rev_pos = n
                buf: deque[np.ndarray] = deque()
                buf_len = 0
                for start in range(0, n, CHUNK_ROWS):
                    stop = min(n, start + CHUNK_ROWS)
                    chunk = np.array(raw[start:stop], dtype=out_dtype, copy=True)
                    finite_mask = np.isfinite(chunk)
                    need = int(finite_mask.sum())
                    if need:
                        while buf_len < need and rev_pos > 0:
                            r_start = max(0, rev_pos - CHUNK_ROWS)
                            r_slice = raw[r_start:rev_pos]
                            r_fin = np.ascontiguousarray(r_slice[np.isfinite(r_slice)][::-1], dtype=out_dtype)
                            rev_pos = r_start
                            if len(r_fin):
                                buf.append(r_fin)
                                buf_len += len(r_fin)
                        pieces = []
                        remaining = need
                        while remaining > 0:
                            head = buf[0]
                            if len(head) <= remaining:
                                pieces.append(buf.popleft())
                                buf_len -= len(head)
                                remaining -= len(head)
                            else:
                                pieces.append(head[:remaining])
                                buf[0] = head[remaining:]
                                buf_len -= remaining
                                remaining = 0
                        chunk[finite_mask] = pieces[0] if len(pieces) == 1 else np.concatenate(pieces)
                        del pieces
                    _write_array(handle, chunk, out_dtype)
                    del chunk, finite_mask
            except BaseException:
                handle.close()
                _cleanup_windows_path(path)
                raise
            arr = _finalize_mmap_file(handle, path, out_dtype, n)
            return pd.Series(arr, index=series.index, name=series.name, copy=False), True
        values = np.array(raw, dtype=out_dtype, copy=True)
        finite = np.isfinite(values)
        values[finite] = values[finite][::-1]
        return pd.Series(values, index=series.index, name=series.name, copy=False), True

    raise ValueError(f"Unknown perturbation: {perturbation}")
