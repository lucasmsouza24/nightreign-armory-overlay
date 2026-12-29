import hashlib

import pytest

from nightreign_armory.download import DownloadError, download_verified, sha256_file
from nightreign_armory.i18n import set_language, t


class FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            data = self.payload
            self.payload = b""
            return data
        data = self.payload[:size]
        self.payload = self.payload[size:]
        return data

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> None:
        return None


def test_download_verified_writes_matching_file(tmp_path, monkeypatch):
    payload = b"trained-data"
    dest = tmp_path / "eng.traineddata"
    expected = hashlib.sha256(payload).hexdigest()

    monkeypatch.setattr(
        "nightreign_armory.download.urllib.request.urlopen",
        lambda url, timeout: FakeResponse(payload),
    )
    assert download_verified("https://example.test/eng", dest, expected) == dest
    assert dest.read_bytes() == payload
    assert not dest.with_name(dest.name + ".download").exists()


def test_download_verified_rejects_bad_checksum(tmp_path, monkeypatch):
    dest = tmp_path / "eng.traineddata"
    monkeypatch.setattr(
        "nightreign_armory.download.urllib.request.urlopen",
        lambda url, timeout: FakeResponse(b"corrupt"),
    )
    set_language("en")
    with pytest.raises(DownloadError, match="checksum"):
        download_verified("https://example.test/eng", dest, "0" * 64)
    assert not dest.exists()
    assert not dest.with_name(dest.name + ".download").exists()
    set_language("pt")
    with pytest.raises(DownloadError, match="checksum"):
        download_verified("https://example.test/eng", dest, "0" * 64)
    assert t("download_checksum", lang="pt", name=dest.name).startswith("O arquivo baixado")


def test_download_verified_times_out(tmp_path, monkeypatch):
    dest = tmp_path / "eng.traineddata"

    def fail(url, timeout):
        raise TimeoutError("timed out")

    monkeypatch.setattr("nightreign_armory.download.urllib.request.urlopen", fail)
    set_language("en")
    with pytest.raises(DownloadError, match="timed out"):
        download_verified("https://example.test/eng", dest, "0" * 64, timeout=1)
    assert not dest.exists()
    set_language("pt")
    with pytest.raises(DownloadError, match="tempo limite"):
        download_verified("https://example.test/eng", dest, "0" * 64, timeout=1)


def test_download_verified_wraps_network_failure(tmp_path, monkeypatch):
    dest = tmp_path / "eng.traineddata"

    def fail(url, timeout):
        raise OSError("network down")

    monkeypatch.setattr("nightreign_armory.download.urllib.request.urlopen", fail)
    set_language("en")
    with pytest.raises(DownloadError, match="Failed to download"):
        download_verified("https://example.test/eng", dest, "0" * 64)
    set_language("pt")
    with pytest.raises(DownloadError, match="Falha ao baixar"):
        download_verified("https://example.test/eng", dest, "0" * 64)
    assert not dest.exists()


def test_sha256_file_matches_known_digest(tmp_path):
    path = tmp_path / "sample.bin"
    path.write_bytes(b"abc")
    assert sha256_file(path) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
