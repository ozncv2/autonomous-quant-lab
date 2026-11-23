import hashlib
from io import BytesIO
from urllib.parse import parse_qs, urlsplit

from lab.data import hyblock_fetch


def listing(*names):
    return "<html><body>" + "".join(
        f'<div id="entry-{key}" class="flip-entry"><a href="https://drive.google.com/{kind}/{key}/view">'
        f'<div class="flip-entry-title">{name}</div></a></div>'
        for key, name, kind in names
    ) + "</body></html>"


def mock_http(monkeypatch, html, files):
    calls = []

    def open_url(url, *, timeout):
        assert timeout == 60
        parsed = urlsplit(url)
        params = parse_qs(parsed.query)
        if parsed.path == "/embeddedfolderview":
            assert parsed.netloc == "drive.google.com" and params == {"id": ["test-folder"]}
            calls.append("listing")
            return BytesIO(html.encode())
        assert parsed.netloc == "drive.usercontent.google.com" and parsed.path == "/download"
        assert params["export"] == ["download"] and params["confirm"] == ["t"]
        key = params["id"][0]
        calls.append(key)
        return BytesIO(files[key])

    monkeypatch.setattr(hyblock_fetch.request, "urlopen", open_url)
    return calls


def checksums(**files):
    return "".join(f"{hashlib.sha256(data).hexdigest()}  {name}.zip\n" for name, data in files.items()).encode()


def test_parse_listing_titles_links_and_subfolders():
    parsed = hyblock_fetch.parse_listing(listing(
        ("a-1", "liquidation.zip", "file/d"),
        ("folder", "A &amp; B", "drive/folders"),
    ))
    assert [(entry.name, entry.file_id, entry.folder) for entry in parsed] == [
        ("liquidation.zip", "a-1", False), ("A & B", "folder", True),
    ]


def test_fetch_downloads_checksums_first_skips_valid_and_replaces_corrupt(data_root, hyblock_source, monkeypatch, capsys):
    (hyblock_source / "valid.zip").write_bytes(b"valid")
    (hyblock_source / "corrupt.zip").write_bytes(b"broke")
    sha = checksums(valid=b"valid", corrupt=b"fixed", new=b"new")
    calls = mock_http(monkeypatch, listing(
        ("valid", "valid.zip", "file/d"),
        ("corrupt", "corrupt.zip", "file/d"),
        ("sha", "SHA256SUMS.txt", "file/d"),
        ("new", "new.zip", "file/d"),
        ("readme", "ONCE_OKU.txt", "file/d"),
        ("folder", "Subfolder", "drive/folders"),
    ), {"sha": sha, "corrupt": b"fixed", "new": b"new", "readme": b"Instructions"})
    totals = hyblock_fetch.fetch_hyblock(data_root)
    assert totals == {"ok": 1, "downloaded": 4, "failed": 0, "skipped-folder": 1}
    assert calls == ["listing", "sha", "corrupt", "new", "readme"]
    assert (hyblock_source / "SHA256SUMS.txt").read_bytes() == sha
    assert (hyblock_source / "corrupt.zip").read_bytes() == b"fixed"
    assert (hyblock_source / "new.zip").read_bytes() == b"new"
    assert (hyblock_source / "ONCE_OKU.txt").read_bytes() == b"Instructions"
    assert list(hyblock_source.glob("*.part")) == []
    output = capsys.readouterr().out
    assert "ok valid.zip" in output and "downloaded corrupt.zip" in output and "skipped-folder Subfolder" in output


def test_fetch_retries_checksum_mismatch_and_removes_part(data_root, hyblock_source, monkeypatch, capsys):
    target = hyblock_source / "bad.zip"
    target.write_bytes(b"previous")
    calls = mock_http(monkeypatch, listing(
        ("sha", "SHA256SUMS.txt", "file/d"), ("bad", "bad.zip", "file/d"),
    ), {"sha": checksums(bad=b"authentic"), "bad": b"corrupt"})
    assert hyblock_fetch.fetch_hyblock(data_root)["failed"] == 1
    assert calls == ["listing", "sha", "bad", "bad", "bad", "bad"]
    assert target.read_bytes() == b"previous"
    assert not (hyblock_source / "bad.zip.part").exists()
    assert "failed bad.zip" in capsys.readouterr().out


def test_fetch_reports_all_unverified_zips_when_checksums_are_unavailable(data_root, hyblock_source, monkeypatch, capsys):
    calls = mock_http(monkeypatch, listing(
        ("sha", "SHA256SUMS.txt", "file/d"), ("zip", "archive.zip", "file/d"),
    ), {"sha": b"invalid"})
    assert hyblock_fetch.fetch_hyblock(data_root)["failed"] == 2
    assert calls == ["listing", "sha", "sha", "sha", "sha"]
    assert capsys.readouterr().out.splitlines()[:2] == ["failed SHA256SUMS.txt", "failed archive.zip"]
    assert list(hyblock_source.iterdir()) == []
