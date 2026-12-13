import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from stdl import net
from stdl.net import DownloadSizeExceededError


class FakeResponse:
    def __init__(self, headers: dict[str, str] | None = None) -> None:
        self.headers = headers or {}
        self.closed = False

    def close(self) -> None:
        self.closed = True


def test_download_maxsize_without_content_length_rejects_oversized_mock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    dest = tmp_path / "big.bin"
    response = FakeResponse({})

    def fake_retrieve(url: str, path: str, **kwargs: object):
        Path(path).write_bytes(b"x" * 10_000)
        return str(path), None

    monkeypatch.setattr(net, "urlopen", lambda url, **kw: response)
    monkeypatch.setattr(net, "urlretrieve", fake_retrieve)

    with pytest.raises(DownloadSizeExceededError):
        net.download("http://127.0.0.1:9/big.bin", str(dest), maxsize=100)

    assert response.closed
    assert not dest.exists()
    assert list(tmp_path.iterdir()) == []


def test_download_maxsize_without_content_length_loopback(tmp_path: Path):
    payload = b"a" * 512

    class ChunkedHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            chunk = f"{len(payload):x}\r\n".encode("ascii") + payload + b"\r\n0\r\n\r\n"
            self.wfile.write(chunk)

        def log_message(self, fmt: str, *args: object) -> None:
            return None

    server = HTTPServer(("127.0.0.1", 0), ChunkedHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/chunked.bin"
        too_big = tmp_path / "too_big.bin"
        with pytest.raises(DownloadSizeExceededError):
            net.download(url, str(too_big), maxsize=100)

        assert not too_big.exists()

        ok_path = tmp_path / "ok.bin"
        returned_path, _ = net.download(url, str(ok_path), maxsize=1024)
        assert returned_path == str(ok_path)
        assert ok_path.read_bytes() == payload
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_download_failure_preserves_existing_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    dest = tmp_path / "dl.bin"
    dest.write_bytes(b"OBJECT-ORIGINAL")

    def failing(url: str, path: str, **kwargs: object):
        Path(path).write_bytes(b"PARTIAL")
        raise OSError("network dropped")

    monkeypatch.setattr(net, "urlretrieve", failing)

    with pytest.raises(OSError, match="network dropped"):
        net.download("http://127.0.0.1:9/x", str(dest), overwrite=True)

    assert dest.read_bytes() == b"OBJECT-ORIGINAL"
    assert [p.name for p in tmp_path.iterdir()] == ["dl.bin"]


def test_download_overwrite_false_rejects_existing_and_dangling_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    dest = tmp_path / "link.bin"
    dest.symlink_to(tmp_path / "missing")

    monkeypatch.setattr(
        net,
        "urlretrieve",
        lambda url, path, **kw: (Path(path).write_bytes(b"new"), (str(path), None))[1],
    )

    with pytest.raises(FileExistsError):
        net.download("http://127.0.0.1:9/x", str(dest), overwrite=False)

    assert dest.is_symlink()
