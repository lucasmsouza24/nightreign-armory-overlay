from nightreign_armory.startup import PrepareWorker, missing_runtime, prepare_overlay, show_missing_dialog


class FakeSignal:
    def __init__(self) -> None:
        self._slots = []

    def connect(self, slot) -> None:
        self._slots.append(slot)

    def emit(self, *args) -> None:
        for slot in self._slots:
            slot(*args)


class FakeProgress:
    def __init__(self, *args, **kwargs) -> None:
        pass

    def setWindowTitle(self, *_args) -> None:
        pass

    def setCancelButton(self, *_args) -> None:
        pass

    def setMinimumDuration(self, *_args) -> None:
        pass

    def setAutoClose(self, *_args) -> None:
        pass

    def setAutoReset(self, *_args) -> None:
        pass

    def show(self) -> None:
        pass

    def close(self) -> None:
        pass

    def repaint(self) -> None:
        pass


class FakeWorker:
    def __init__(self, lang: str) -> None:
        self.lang = lang
        self.failed = FakeSignal()
        self.succeeded = FakeSignal()

    def start(self) -> None:
        try:
            from nightreign_armory import startup

            startup.ensure_tessdata(self.lang)
            startup.ensure_catalog(lang=self.lang)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))
            return
        self.succeeded.emit()

    def isRunning(self) -> bool:
        return False

    def wait(self) -> None:
        pass


def test_missing_runtime_empty_when_dependencies_exist(monkeypatch):
    monkeypatch.setattr("nightreign_armory.startup.find_game_dir", lambda: "/game")
    monkeypatch.setattr("nightreign_armory.startup.find_tesseract", lambda: "/usr/bin/tesseract")
    monkeypatch.setattr("nightreign_armory.startup.find_wine", lambda: "/usr/bin/wine")
    monkeypatch.setattr("nightreign_armory.startup.ensure_oodle_helper", lambda: "/helper")
    assert missing_runtime() == []


def test_prepare_overlay_returns_false_when_dependency_missing(monkeypatch):
    shown: list[list[str]] = []
    monkeypatch.setattr("nightreign_armory.startup.missing_runtime", lambda: ["Wine"])
    monkeypatch.setattr(
        "nightreign_armory.startup.show_missing_dialog",
        lambda parent, missing: shown.append(missing),
    )
    assert prepare_overlay("en") is False
    assert shown == [["Wine"]]


def test_prepare_worker_runs_tessdata_and_catalog(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr("nightreign_armory.startup.ensure_tessdata", lambda lang: calls.append(f"tess:{lang}"))
    monkeypatch.setattr("nightreign_armory.startup.ensure_catalog", lambda lang=None: calls.append(f"catalog:{lang}"))
    worker = PrepareWorker("pt")
    worker.run()
    assert calls == ["tess:pt", "catalog:pt"]


def test_prepare_overlay_returns_true_when_already_ready(monkeypatch):
    monkeypatch.setattr("nightreign_armory.startup.missing_runtime", lambda: [])
    monkeypatch.setattr("nightreign_armory.startup.find_traineddata", lambda lang: "/tess")
    monkeypatch.setattr("nightreign_armory.startup.catalog_is_current", lambda lang=None: True)
    assert prepare_overlay("en") is True


def test_prepare_overlay_runs_worker_when_catalog_missing(monkeypatch):
    monkeypatch.setattr("nightreign_armory.startup.missing_runtime", lambda: [])
    monkeypatch.setattr("nightreign_armory.startup.find_traineddata", lambda lang: None)
    monkeypatch.setattr("nightreign_armory.startup.catalog_is_current", lambda lang=None: False)
    monkeypatch.setattr("nightreign_armory.startup.ensure_tessdata", lambda lang: None)
    monkeypatch.setattr("nightreign_armory.startup.ensure_catalog", lambda lang=None: None)
    monkeypatch.setattr("nightreign_armory.startup.QProgressDialog", FakeProgress)
    monkeypatch.setattr("nightreign_armory.startup.PrepareWorker", FakeWorker)
    assert prepare_overlay("en") is True


def test_prepare_overlay_returns_false_when_worker_fails(monkeypatch):
    class FakeBox:
        Icon = type("Icon", (), {"Critical": 0})

        def __init__(self, *_args) -> None:
            pass

        def setIcon(self, *_args) -> None:
            pass

        def setWindowTitle(self, *_args) -> None:
            pass

        def setText(self, *_args) -> None:
            pass

        def exec(self) -> int:
            return 0

    monkeypatch.setattr("nightreign_armory.startup.missing_runtime", lambda: [])
    monkeypatch.setattr("nightreign_armory.startup.find_traineddata", lambda lang: None)
    monkeypatch.setattr("nightreign_armory.startup.catalog_is_current", lambda lang=None: False)
    monkeypatch.setattr(
        "nightreign_armory.startup.ensure_tessdata",
        lambda lang: (_ for _ in ()).throw(RuntimeError("tessdata failed")),
    )
    monkeypatch.setattr("nightreign_armory.startup.QProgressDialog", FakeProgress)
    monkeypatch.setattr("nightreign_armory.startup.PrepareWorker", FakeWorker)
    monkeypatch.setattr("nightreign_armory.startup.QMessageBox", FakeBox)
    assert prepare_overlay("en") is False


def test_prepare_worker_emits_failure(monkeypatch):
    errors: list[str] = []
    monkeypatch.setattr(
        "nightreign_armory.startup.ensure_tessdata",
        lambda lang: (_ for _ in ()).throw(RuntimeError("tessdata failed")),
    )
    worker = PrepareWorker("en")
    worker.failed.connect(errors.append)
    worker.run()
    assert errors == ["tessdata failed"]


def test_show_missing_dialog_lists_items(monkeypatch):
    seen: dict[str, str] = {}

    class FakeBox:
        class Icon:
            Critical = 0

        def __init__(self, *_args) -> None:
            pass

        def setIcon(self, *_args) -> None:
            pass

        def setWindowTitle(self, title: str) -> None:
            seen["title"] = title

        def setText(self, text: str) -> None:
            seen["text"] = text

        def setInformativeText(self, text: str) -> None:
            seen["info"] = text

        def exec(self) -> int:
            return 0

    monkeypatch.setattr("nightreign_armory.startup.QMessageBox", FakeBox)
    show_missing_dialog(None, ["Wine"])
    assert "Wine" in seen["info"]
