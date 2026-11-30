"""Fetch the public Hyblock Drive archive and verify downloads before publishing."""

from dataclasses import dataclass
import hashlib
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
import re
import shutil
from urllib import request
from urllib.parse import parse_qs, urlencode, urlsplit

from lab.config import load_data_config
from lab.data.hyblock import archive_dir


CHECKSUMS = "SHA256SUMS.txt"
_RETRIES = 3
_TIMEOUT = 60


@dataclass(frozen=True)
class DriveEntry:
    name: str
    file_id: str
    folder: bool


def _target(href: str) -> tuple[str, bool] | None:
    url = urlsplit(href)
    match = re.search(r"/(file/d|folders)/([\w-]+)(?:/|$)", url.path)
    if match:
        return match[2], match[1] == "folders"
    if url.path.endswith("/embeddedfolderview"):
        folder_id = parse_qs(url.query).get("id")
        if folder_id:
            return folder_id[0], True
    return None


class _Listing(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.entries: list[DriveEntry] = []
        self.depth = 0
        self.entry_depth: int | None = None
        self.title_depth: int | None = None
        self.target: tuple[str, bool] | None = None
        self.title: list[str] = []

    def handle_starttag(self, tag, attrs) -> None:
        attrs = dict(attrs)
        if tag == "div":
            self.depth += 1
            classes = (attrs.get("class") or "").split()
            if "flip-entry" in classes:
                self.entry_depth = self.depth
                self.target = None
                self.title = []
            if "flip-entry-title" in classes:
                self.title_depth = self.depth
        if tag == "a" and attrs.get("href"):
            if target := _target(attrs["href"]):
                self.target = target

    def handle_data(self, data) -> None:
        if self.title_depth is not None:
            self.title.append(data)

    def handle_endtag(self, tag) -> None:
        if tag != "div":
            return
        if self.depth == self.title_depth:
            self.title_depth = None
            if self.entry_depth is None:
                self._finish()
        if self.depth == self.entry_depth:
            self.entry_depth = None
            self._finish()
        self.depth -= 1

    def _finish(self) -> None:
        if self.target and (name := "".join(self.title).strip()):
            self.entries.append(DriveEntry(name, *self.target))
        self.target = None
        self.title = []


def parse_listing(html: str) -> list[DriveEntry]:
    parser = _Listing()
    parser.feed(html)
    parser.close()
    return parser.entries


def _safe_name(name: str) -> bool:
    return bool(name and name not in {".", ".."} and not re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                and not name.endswith((" ", ".")))


def _parse_checksums(path: Path) -> dict[str, str]:
    checksums = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64})\s+(.+)", line)
        if not match or not _safe_name(match[2]) or not match[2].lower().endswith(".zip"):
            raise ValueError("Invalid Hyblock SHA256SUMS.txt entry")
        checksum, name = match.groups()
        if name in checksums:
            raise ValueError(f"Repeated checksum for {name}")
        checksums[name] = checksum.lower()
    if not checksums:
        raise ValueError("No zip checksums in Hyblock SHA256SUMS.txt")
    return checksums


def _sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _download(entry: DriveEntry, directory: Path, checksum: str | None = None) -> dict[str, str]:
    url = "https://drive.usercontent.google.com/download?" + urlencode(
        {"id": entry.file_id, "export": "download", "confirm": "t"},
    )
    target = directory / entry.name
    part = target.with_name(target.name + ".part")
    for attempt in range(_RETRIES + 1):
        try:
            with request.urlopen(url, timeout=_TIMEOUT) as response, part.open("wb") as output:
                shutil.copyfileobj(response, output, length=1024 * 1024)
            if checksum is not None and _sha256(part) != checksum:
                raise ValueError("SHA-256 mismatch")
            checksums = _parse_checksums(part) if entry.name == CHECKSUMS else {}
            part.replace(target)
            return checksums
        except (OSError, HTTPException, ValueError):
            if attempt == _RETRIES:
                raise
        finally:
            part.unlink(missing_ok=True)
    raise AssertionError("Unreachable retry state")


def _list_folder(folder_id: str) -> list[DriveEntry]:
    url = "https://drive.google.com/embeddedfolderview?" + urlencode({"id": folder_id})
    for attempt in range(_RETRIES + 1):
        try:
            with request.urlopen(url, timeout=_TIMEOUT) as response:
                return parse_listing(response.read().decode("utf-8"))
        except (OSError, HTTPException, ValueError):
            if attempt == _RETRIES:
                raise
    raise AssertionError("Unreachable retry state")


def fetch_hyblock(root: Path) -> dict[str, int]:
    from lab.native.settings import native_enabled
    if native_enabled(root):
        raise PermissionError("Native research uses the fixed Hyblock archive; additional Hyblock API calls are disabled")
    config = load_data_config(root)
    if not config.hyblock_drive_folder_id:
        raise ValueError("Hyblock fetch requires [hyblock] drive_folder_id")
    source = archive_dir(root, config)
    totals = dict.fromkeys(("ok", "downloaded", "failed", "skipped-folder"), 0)

    def report(status: str, name: str) -> None:
        totals[status] += 1
        print(f"{status} {name}")

    try:
        listing = _list_folder(config.hyblock_drive_folder_id)
    except (OSError, HTTPException, ValueError):
        report("failed", CHECKSUMS)
    else:
        files = {}
        for entry in listing:
            if entry.folder:
                report("skipped-folder", entry.name)
            elif not _safe_name(entry.name) or entry.name in files:
                report("failed", entry.name)
            else:
                files[entry.name] = entry
        checksums = {}
        entry = files.pop(CHECKSUMS, None)
        try:
            if entry is None:
                raise ValueError("Missing SHA256SUMS.txt")
            source.mkdir(parents=True, exist_ok=True)
            checksums = _download(entry, source)
        except (OSError, HTTPException, ValueError):
            report("failed", CHECKSUMS)
        else:
            report("downloaded", CHECKSUMS)
        for name, entry in files.items():
            checksum = checksums.get(name)
            target = source / name
            try:
                if name.lower().endswith(".zip") and checksum is None:
                    raise ValueError("Missing SHA-256")
                if target.is_file() and (checksum is None or _sha256(target) == checksum):
                    report("ok", name)
                    continue
                _download(entry, source, checksum)
                report("downloaded", name)
            except (OSError, HTTPException, ValueError):
                report("failed", name)
        for name in sorted(checksums.keys() - files.keys()):
            report("failed", name)
    print("total " + " ".join(f"{status}={count}" for status, count in totals.items()))
    return totals
