from __future__ import annotations

import hashlib
import shutil
import urllib.error
import urllib.request
from pathlib import Path

DOWNLOAD_TIMEOUT = 60


class DownloadError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_verified(url: str, dest: Path, expected_sha256: str, timeout: float = DOWNLOAD_TIMEOUT) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest.with_name(dest.name + ".download")
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response, tmp_path.open("wb") as handle:
            shutil.copyfileobj(response, handle)
        digest = sha256_file(tmp_path)
        if digest != expected_sha256:
            raise DownloadError(f"Downloaded file failed checksum verification: {dest.name}")
        tmp_path.replace(dest)
        return dest
    except Exception:
        tmp_path.unlink(missing_ok=True)
        dest.unlink(missing_ok=True)
        raise
