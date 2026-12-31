import os

from PIL import Image
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from nightreign_armory.capture import GameWindow
from nightreign_armory.i18n import get_language, set_language, t
from nightreign_armory.overlay import ArmoryApp, ControlPanel, OverlayCanvas


CHARACTERS = [
    {"id": 1, "name": "Wylder", "armament_types": ["Greatsword"], "STR": "A", "DEX": "B", "INT": "C", "FAI": "C", "ARC": "C"},
    {"id": 2, "name": "Selvagem", "armament_types": ["Greatsword"], "STR": "A", "DEX": "B", "INT": "C", "FAI": "C", "ARC": "C"},
]
ARMAMENTS = [
    {"id": 1, "name": "Test Greatsword", "type": "Greatsword", "STR": 54, "DEX": 44, "INT": 0, "FAI": 0, "ARC": 0},
]


class FakeSignal:
    def __init__(self) -> None:
        self._slots = []

    def connect(self, slot) -> None:
        self._slots.append(slot)

    def emit(self, *args) -> None:
        for slot in self._slots:
            slot(*args)


class FakeCanvas:
    def __init__(self) -> None:
        self.text = "unset"

    def set_text(self, text: str) -> None:
        self.text = text

    def place_on_game(self, *_args) -> None:
        return None

    def show(self) -> None:
        return None


class FakeCombo:
    def __init__(self) -> None:
        self._visible = False

    def view(self):
        return self

    def isVisible(self) -> bool:
        return self._visible


class FakeToggle:
    def __init__(self) -> None:
        self.text = ""

    def setText(self, text: str) -> None:
        self.text = text


class FakePanel:
    def __init__(self, characters, on_character, on_language, on_toggle, on_quit) -> None:
        self.characters = characters
        self.on_character = on_character
        self.on_language = on_language
        self.status_text = ""
        self.selected_language = "en"
        self.selected_character = None
        self.character = FakeCombo()
        self.toggle = FakeToggle()

    def set_status(self, text: str) -> None:
        self.status_text = text

    def select_character(self, character_id: int) -> None:
        self.selected_character = character_id

    def select_language(self, lang: str) -> None:
        self.selected_language = lang

    def set_characters(self, characters, selected_id) -> None:
        self.characters = characters
        self.selected_character = selected_id

    def apply_language(self, enabled: bool) -> None:
        self.enabled = enabled

    def move(self, *_args) -> None:
        return None

    def show(self) -> None:
        return None


class FakeTimer:
    def __init__(self) -> None:
        self.timeout = FakeSignal()

    def start(self, *_args) -> None:
        return None


class FakeWorker:
    instances: list["FakeWorker"] = []

    def __init__(self, lang: str) -> None:
        self.lang = lang
        self.failed = FakeSignal()
        self.succeeded = FakeSignal()
        self.started = False
        FakeWorker.instances.append(self)

    def start(self) -> None:
        self.started = True


def make_app(monkeypatch, tmp_path) -> ArmoryApp:
    FakeWorker.instances = []
    monkeypatch.setattr("nightreign_armory.overlay.OverlayCanvas", FakeCanvas)
    monkeypatch.setattr("nightreign_armory.overlay.ControlPanel", FakePanel)
    monkeypatch.setattr("nightreign_armory.overlay.QTimer", FakeTimer)
    monkeypatch.setattr("nightreign_armory.overlay.load_characters", lambda lang=None: list(CHARACTERS))
    monkeypatch.setattr("nightreign_armory.overlay.load_armaments", lambda lang=None: list(ARMAMENTS))
    monkeypatch.setattr("nightreign_armory.overlay.load_character_id", lambda: None)
    monkeypatch.setattr("nightreign_armory.settings.CONFIG_PATH", tmp_path / "nightreign-armory.json")
    monkeypatch.setattr("nightreign_armory.overlay.save_character_id", lambda character_id: None)
    monkeypatch.setattr("nightreign_armory.overlay.save_lang", lambda lang: None)
    set_language("en")
    return ArmoryApp()


def test_set_character_saves_id_and_ignores_empty_choice(monkeypatch, tmp_path):
    saved: list[int | None] = []
    app = make_app(monkeypatch, tmp_path)
    monkeypatch.setattr("nightreign_armory.overlay.save_character_id", saved.append)
    app.set_character(1)
    assert app.selected_id == 1
    assert saved == [1]
    app.set_character(None)
    assert app.selected_id == 1
    assert app.panel.selected_character == 1


def test_toggle_turns_overlay_off_and_clears_text(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.canvas.set_text("weapon")
    app.toggle()
    assert app.enabled is False
    assert app.canvas.text == ""
    assert app.panel.toggle.text == t("turn_on")
    app.toggle()
    assert app.enabled is True
    assert app.panel.toggle.text == t("turn_off")


def test_change_language_starts_worker_and_applies_on_success(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    monkeypatch.setattr("nightreign_armory.overlay.PrepareWorker", FakeWorker)
    app.change_language("pt")
    assert FakeWorker.instances[0].started is True
    assert get_language() == "en"
    FakeWorker.instances[0].succeeded.emit()
    assert get_language() == "pt"
    assert app.panel.selected_language == "pt"
    assert app.language_worker is None


def test_change_language_keeps_previous_language_on_failure(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    monkeypatch.setattr("nightreign_armory.overlay.PrepareWorker", FakeWorker)
    app.change_language("pt")
    FakeWorker.instances[0].failed.emit("catalog failed")
    assert get_language() == "en"
    assert app.panel.selected_language == "en"
    assert "catalog failed" in app.panel.status_text


def test_change_language_ignores_second_request_while_busy(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    monkeypatch.setattr("nightreign_armory.overlay.PrepareWorker", FakeWorker)
    app.change_language("pt")
    app.change_language("pt")
    assert len(FakeWorker.instances) == 1


def test_loop_uses_loaded_catalog_without_ensuring_again(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.selected_id = 1
    calls = {"ensure": 0}

    def fail_ensure(*_args, **_kwargs):
        calls["ensure"] += 1
        raise AssertionError("ensure_catalog should not run in the overlay loop")

    monkeypatch.setattr("nightreign_armory.catalog.ensure_catalog", fail_ensure)
    monkeypatch.setattr(
        "nightreign_armory.overlay.capture_window",
        lambda uuid: Image.new("RGB", (8, 8), "white"),
    )
    monkeypatch.setattr("nightreign_armory.overlay.read_weapon_text", lambda image, lang=None: "Test Greatsword")
    monkeypatch.setattr("nightreign_armory.overlay.place_armory_windows", lambda window: None)
    app.last_window = GameWindow("uuid", "ELDEN RING NIGHTREIGN", 0, 0, 1920, 1080)

    def stop_after_wait(_timeout):
        app.stop_event.set()
        return True

    monkeypatch.setattr(app.stop_event, "wait", stop_after_wait)
    app.loop()
    assert calls["ensure"] == 0
    assert "Test Greatsword" in app.latest_text
    assert app.latest_status.startswith("Wylder:")


def _stop_after_wait(app):
    def stop_after_wait(_timeout):
        app.stop_event.set()
        return True

    return stop_after_wait


def test_loop_reports_when_game_is_not_running(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    monkeypatch.setattr("nightreign_armory.overlay.find_game_window", lambda: None)
    monkeypatch.setattr(app.stop_event, "wait", _stop_after_wait(app))
    app.loop()
    assert app.latest_status == t("not_running")
    assert app.latest_text == ""


def test_loop_skips_ocr_when_overlay_is_off(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.enabled = False
    app.last_window = GameWindow("uuid", "ELDEN RING NIGHTREIGN", 0, 0, 1920, 1080)
    monkeypatch.setattr("nightreign_armory.overlay.place_armory_windows", lambda window: None)

    def fail_capture(_uuid):
        raise AssertionError("OCR capture should not run while the overlay is off")

    monkeypatch.setattr("nightreign_armory.overlay.capture_window", fail_capture)
    monkeypatch.setattr(app.stop_event, "wait", _stop_after_wait(app))
    app.loop()
    assert app.latest_status == t("overlay_off")


def test_loop_clears_window_after_capture_failure(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.last_window = GameWindow("uuid", "ELDEN RING NIGHTREIGN", 0, 0, 1920, 1080)
    monkeypatch.setattr("nightreign_armory.overlay.place_armory_windows", lambda window: None)

    def fail_capture(_uuid):
        raise RuntimeError("capture failed")

    monkeypatch.setattr("nightreign_armory.overlay.capture_window", fail_capture)
    monkeypatch.setattr(app.stop_event, "wait", _stop_after_wait(app))
    app.loop()
    assert app.last_window is None
    assert "capture failed" in app.latest_status


def test_loop_reports_unrecognized_weapon(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.selected_id = 1
    app.last_window = GameWindow("uuid", "ELDEN RING NIGHTREIGN", 0, 0, 1920, 1080)
    monkeypatch.setattr(
        "nightreign_armory.overlay.capture_window",
        lambda uuid: Image.new("RGB", (8, 8), "white"),
    )
    monkeypatch.setattr("nightreign_armory.overlay.read_weapon_text", lambda image, lang=None: "???")
    monkeypatch.setattr("nightreign_armory.overlay.place_armory_windows", lambda window: None)
    monkeypatch.setattr(app.stop_event, "wait", _stop_after_wait(app))
    app.loop()
    assert app.latest_text == ""
    assert app.latest_status == t("no_weapon")


def test_loop_detects_nightfarer_from_ocr(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    saved: list[int | None] = []
    monkeypatch.setattr("nightreign_armory.overlay.save_character_id", saved.append)
    monkeypatch.setattr(
        "nightreign_armory.overlay.capture_window",
        lambda uuid: Image.new("RGB", (8, 8), "white"),
    )
    monkeypatch.setattr("nightreign_armory.overlay.read_character_text", lambda image, lang=None: "Wylder")
    monkeypatch.setattr("nightreign_armory.overlay.read_weapon_text", lambda image, lang=None: "Test Greatsword")
    monkeypatch.setattr("nightreign_armory.overlay.match_character", lambda text, characters: CHARACTERS[0])
    monkeypatch.setattr("nightreign_armory.overlay.place_armory_windows", lambda window: None)
    app.last_window = GameWindow("uuid", "ELDEN RING NIGHTREIGN", 0, 0, 1920, 1080)
    monkeypatch.setattr(app.stop_event, "wait", _stop_after_wait(app))
    app.loop()
    assert app.selected_id == 1
    assert saved == [1]
    assert "Test Greatsword" in app.latest_text


_QT_APP: QApplication | None = None


def _qt_app() -> QApplication:
    global _QT_APP
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    if _QT_APP is None:
        _QT_APP = QApplication.instance() or QApplication([])
    return _QT_APP


def _control_panel(on_quit) -> ControlPanel:
    _qt_app()
    set_language("en")
    return ControlPanel(
        CHARACTERS,
        on_character=lambda _character_id: None,
        on_language=lambda _lang: None,
        on_toggle=lambda: None,
        on_quit=on_quit,
    )


def test_control_panel_is_normal_always_on_top_window():
    panel = _control_panel(lambda: None)
    flags = panel.windowFlags()
    assert flags & Qt.WindowType.WindowStaysOnTopHint
    assert flags & Qt.WindowType.WindowType_Mask == Qt.WindowType.Window
    assert panel.windowTitle() == "Nightreign Armory"


def test_overlay_canvas_stays_out_of_taskbar_tool_window():
    _qt_app()
    canvas = OverlayCanvas()
    flags = canvas.windowFlags()
    assert flags & Qt.WindowType.WindowType_Mask == Qt.WindowType.Tool
    assert flags & Qt.WindowType.WindowTransparentForInput
    assert canvas.windowTitle() == "Nightreign Armory Overlay"


def test_control_panel_close_quits_overlay():
    quit_calls: list[bool] = []
    panel = _control_panel(lambda: quit_calls.append(True))
    panel.close()
    assert quit_calls == [True]


def test_control_panel_quit_button_quits_overlay():
    quit_calls: list[bool] = []
    panel = _control_panel(lambda: quit_calls.append(True))
    panel.quit_button.click()
    assert quit_calls == [True]


def test_control_panel_can_minimize_and_restore():
    panel = _control_panel(lambda: None)
    panel.show()
    panel.showMinimized()
    assert panel.isMinimized()
    panel.showNormal()
    assert panel.isMinimized() is False
    assert panel.isVisible()


def test_control_panel_keeps_kwin_title_in_portuguese():
    _qt_app()
    set_language("pt")
    panel = ControlPanel(
        CHARACTERS,
        on_character=lambda _character_id: None,
        on_language=lambda _lang: None,
        on_toggle=lambda: None,
        on_quit=lambda: None,
    )
    canvas = OverlayCanvas()
    assert panel.windowTitle() == "Nightreign Armory"
    assert canvas.windowTitle() == "Nightreign Armory Overlay"


def test_quit_stops_worker_and_application(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    quit_calls: list[bool] = []

    class FakeQtApp:
        def quit(self) -> None:
            quit_calls.append(True)

    monkeypatch.setattr("nightreign_armory.overlay.QApplication.instance", lambda: FakeQtApp())
    app.quit()
    assert app.stop_event.is_set()
    assert quit_calls == [True]
