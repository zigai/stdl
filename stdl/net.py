import os
import warnings
from contextlib import suppress
from http.client import HTTPMessage
from urllib.request import urlopen, urlretrieve

try:
    from tqdm import tqdm
except ImportError:  # pragma: no cover - optional dependency
    tqdm = None

from stdl.fs import bytes_readable, readable_size_to_bytes

if tqdm is not None:

    class ProgressBarTQDM(tqdm):
        def update_to(self, b: int = 1, bsize: int = 1, tsize: int | None = None) -> None:
            if tsize is not None:
                self.total = tsize

            self.update(b * bsize - self.n)
else:
    ProgressBarTQDM = None


class DownloadSizeExceededError(Exception):
    """
    Exception raised when a file download exceeds the maximum allowed size.

    Attributes:
        filesize (int): The actual file size in bytes.
        maxsize (int): The maximum allowed size in bytes.
    """

    def __init__(self, filesize: int, maxsize: int) -> None:
        self.filesize = filesize
        self.maxsize = maxsize

    def __str__(self) -> str:
        return f"File size {self.filesize} ({bytes_readable(self.filesize)}) exceeds maximum size limit of {self.maxsize} bytes ({bytes_readable(self.maxsize)})"


def _close_response(response: object) -> None:
    close = getattr(response, "close", None)
    if callable(close):
        close()


def _check_content_length(url: str, maxsize: int) -> None:
    response = urlopen(url)
    try:
        content_length = response.headers.get("Content-Length")
    finally:
        _close_response(response)

    if content_length is not None:
        filesize = int(content_length)
        if filesize > maxsize:
            raise DownloadSizeExceededError(filesize, maxsize)


def _check_temp_size(temp_path: str, maxsize: int | None, tsize: int | None = None) -> None:
    if maxsize is None:
        return

    if tsize is not None and tsize > maxsize:
        raise DownloadSizeExceededError(tsize, maxsize)

    if os.path.lexists(temp_path):
        current_size = os.path.getsize(temp_path)
        if current_size > maxsize:
            raise DownloadSizeExceededError(current_size, maxsize)


def _retrieve_to_temp(
    url: str,
    temp_path: str,
    *,
    maxsize: int | None,
    progressbar: bool,
) -> tuple[str, HTTPMessage]:
    if progressbar and ProgressBarTQDM is not None:
        with ProgressBarTQDM(unit="B", unit_scale=True, unit_divisor=1024) as t:

            def progress_hook(b: int = 1, bsize: int = 1, tsize: int | None = None) -> None:
                _check_temp_size(temp_path, maxsize, tsize)
                t.update_to(b, bsize, tsize)

            result = urlretrieve(url, temp_path, reporthook=progress_hook, data=None)

        t.total = t.n

        return result

    if progressbar and ProgressBarTQDM is None:
        warnings.warn(
            "progressbar=True requested but tqdm is not installed; downloading without progress bar.",
            RuntimeWarning,
            stacklevel=2,
        )

    if maxsize is not None:

        def size_hook(_b: int = 1, _bsize: int = 1, tsize: int | None = None) -> None:
            _check_temp_size(temp_path, maxsize, tsize)

        return urlretrieve(url, temp_path, reporthook=size_hook, data=None)

    return urlretrieve(url, temp_path)


def download(
    url: str,
    path: str,
    *,
    maxsize: int | str | None = None,
    progressbar: bool = False,
    overwrite: bool = False,
) -> tuple[str, HTTPMessage]:
    """
    Download a file.

    Args:
        url (str): File URL
        path (str): Save path
        maxsize (int | str | None, optional): Maximum file size in bytes or human readable format.
        progressbar (bool, optional): Display progress bar in console.
        overwrite (bool, optional): Overwrite destination path if it already exists.

    Raises:
        FileExistsError: if path already exists and overwrite is set to False
        DownloadSizeExceededError: if file size exceeds maxsize
    """
    if maxsize is not None:
        if isinstance(maxsize, str):
            maxsize = readable_size_to_bytes(maxsize)

        _check_content_length(url, maxsize)

    if os.path.lexists(path) and not overwrite:
        raise FileExistsError(path)

    temp_path = os.path.join(
        os.path.dirname(path),
        f".{os.path.basename(path)}.tmp-{os.urandom(8).hex()}",
    )

    try:
        r = _retrieve_to_temp(url, temp_path, maxsize=maxsize, progressbar=progressbar)
        _check_temp_size(temp_path, maxsize)

        if overwrite:
            os.replace(temp_path, path)
        else:
            os.link(temp_path, path)
            os.remove(temp_path)
    except BaseException:
        if os.path.lexists(temp_path):
            with suppress(OSError):
                os.remove(temp_path)

        raise

    return path, r[1]


__all__ = ["download"]
