import os

from PIL import Image
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QApplication

from nightreign_armory.capture import PANEL_HEIGHT, PANEL_WIDTH, GameWindow
from nightreign_armory.i18n import get_language, set_language, t
from nightreign_armory.overlay import ArmoryApp, ControlPanel, OverlayCanvas


CHARACTERS = [
    {"id": 1, "name": "Wylder", "armament_types": ["Greatsword"], "STR": "A", "DEX": "B", "INT": "C", "FAI": "C", "ARC": "C"},
    {"id": 2, "name": "Selvagem", "armament_types": ["Greatsword"], "STR": "A", "DEX": "B", "INT": "C", "FAI": "C", "ARC": "C"},
]
ARMAMENTS = [
    {"id": 1, "name": "Test Greatsword", "type": "Greatsword", "STR": 54, "DEX": 44, "INT": 0, "FAI": 0, "ARC": 0},
]


def sample_stats(*pairs: tuple[str, str], color: str = "#ffffff") -> list[dict[str, str]]:
    return [
        {"label": label, "letter": letter, "display": letter, "color": color}
        for label, letter in pairs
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
        self.card = None

    def set_text(self, text: str) -> None:
        self.text = text
        self.card = None

    def set_card(
        self,
        name: str,
        type_line: str,
        grade: str,
        grade_label: str,
        scaling: list[dict[str, str]],
    ) -> None:
        self.card = {
            "name": name,
            "type_line": type_line,
            "grade": grade,
            "grade_label": grade_label,
            "scaling": scaling,
        }
        scaling_text = "  ".join(
            f"{item['label']} {item.get('display', item['letter'])}" for item in scaling
        )
        self.text = f"{name}\n{type_line}\n{scaling_text}\n{grade_label}"

    def place_on_game(self, *_args) -> None:
        return None

    def show(self) -> None:
        return None

    def set_saved_position(self, _position) -> None:
        return None

    def set_edit_mode(self, enabled: bool) -> None:
        self.edit_mode = enabled

    def relative_position(self) -> tuple[float, float] | None:
        return (0.4, 0.2)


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
    def __init__(
        self,
        characters,
        on_character,
        on_language,
        on_toggle,
        on_move,
        on_reset,
        on_quit,
    ) -> None:
        self.characters = characters
        self.on_character = on_character
        self.on_language = on_language
        self.on_move = on_move
        self.on_reset = on_reset
        self.status_text = ""
        self.selected_language = "en"
        self.selected_character = None
        self.character = FakeCombo()
        self.toggle = FakeToggle()
        self.moving = False

    def set_move_mode(self, moving: bool) -> None:
        self.moving = moving

    def set_status(self, text: str) -> None:
        self.status_text = text

    def select_character(self, character_id: int) -> None:
        self.selected_character = character_id

    def select_language(self, lang: str) -> None:
        self.selected_language = lang

    def set_characters(self, characters, selected_id) -> None:
        self.characters = characters
        self.selected_character = selected_id

    def apply_language(self, enabled: bool, moving: bool = False) -> None:
        self.enabled = enabled
        self.moving = moving

    def move(self, *_args) -> None:
        return None

    def show(self) -> None:
        return None

    def raise_(self) -> None:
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
    _qt_app()
    FakeWorker.instances = []
    monkeypatch.setattr("nightreign_armory.overlay.OverlayCanvas", FakeCanvas)
    monkeypatch.setattr("nightreign_armory.overlay.ControlPanel", FakePanel)
    monkeypatch.setattr("nightreign_armory.overlay.QTimer", FakeTimer)
    monkeypatch.setattr("nightreign_armory.overlay.load_characters", lambda lang=None: list(CHARACTERS))
    monkeypatch.setattr("nightreign_armory.overlay.load_armaments", lambda lang=None: list(ARMAMENTS))
    monkeypatch.setattr("nightreign_armory.overlay.load_character_id", lambda: None)
    monkeypatch.setattr("nightreign_armory.overlay.load_overlay_position", lambda: None)
    monkeypatch.setattr("nightreign_armory.settings.CONFIG_PATH", tmp_path / "nightreign-armory.json")
    monkeypatch.setattr("nightreign_armory.overlay.save_character_id", lambda character_id: None)
    monkeypatch.setattr("nightreign_armory.overlay.save_lang", lambda lang: None)
    monkeypatch.setattr("nightreign_armory.overlay.save_overlay_position", lambda x, y: None)
    monkeypatch.setattr("nightreign_armory.overlay.clear_overlay_position", lambda: None)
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
    assert app.latest_card is not None
    assert app.latest_card["name"] == "Test Greatsword"
    str_stat = next(item for item in app.latest_card["scaling"] if item["label"] == "STR")
    assert str_stat["tone"] == "good"
    assert str_stat["display"] == "B+"
    assert str_stat["color"] == "#7dce82"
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
    assert app.latest_card is None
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
        on_move=lambda: None,
        on_reset=lambda: None,
        on_quit=on_quit,
    )


def test_control_panel_is_normal_always_on_top_window():
    panel = _control_panel(lambda: None)
    flags = panel.windowFlags()
    assert flags & Qt.WindowType.WindowStaysOnTopHint
    assert flags & Qt.WindowType.WindowType_Mask == Qt.WindowType.Window
    assert panel.windowTitle() == "Nightreign Armory"
    assert panel.width() == PANEL_WIDTH
    assert panel.height() == PANEL_HEIGHT
    assert "#120e0c" in panel.styleSheet()
    assert "#f4e7c5" in panel.styleSheet()


def test_control_panel_hint_fits_in_english_and_portuguese():
    panel = _control_panel(lambda: None)
    panel.show()
    _qt_app().processEvents()
    assert panel.hint.geometry().bottom() < panel.height()
    set_language("pt")
    panel.apply_language(True)
    panel.status.setText("Estudioso: Espada de Sta. Trina")
    _qt_app().processEvents()
    assert panel.hint.text() == t("hint")
    assert panel.hint.geometry().bottom() < panel.height()


def test_overlay_canvas_stays_out_of_taskbar_tool_window():
    _qt_app()
    canvas = OverlayCanvas()
    flags = canvas.windowFlags()
    assert flags & Qt.WindowType.WindowType_Mask == Qt.WindowType.Tool
    assert flags & Qt.WindowType.WindowTransparentForInput
    assert canvas.windowTitle() == "Nightreign Armory Overlay"


def test_overlay_canvas_card_uses_grade_color_and_escapes_name():
    _qt_app()
    canvas = OverlayCanvas()
    canvas.resize(1920, 1080)
    canvas.set_card(
        "Sword & Board",
        "Greatsword",
        "great",
        "Good match",
        sample_stats(("STR", "B"), color="#7dce82"),
    )
    html = canvas.label.text()
    assert "Sword &amp; Board" in html
    assert "Good match" in html
    assert "#7dce82" in html
    assert "STR B" in html
    assert canvas.label.isHidden() is False
    canvas.set_card(
        "Cajado",
        "Cajado de Pedrilhante",
        "poor",
        "Combina pouco",
        sample_stats(("Int", "B"), color="#e07a6a"),
    )
    assert "Combina pouco" in canvas.label.text()
    assert "#e07a6a" in canvas.label.text()
    canvas.set_card("Claymore", "Greatsword", "decent", "Match", sample_stats(("STR", "C")))
    assert "#e6c15a" in canvas.label.text()
    canvas.set_card(
        "Unknown",
        "Greatsword",
        "mystery",
        "Unknown",
        [{"label": "STR & DEX", "letter": "-", "display": "·", "color": "#ffffff"}],
    )
    assert "#f4e7c5" in canvas.label.text()
    assert "STR &amp; DEX ·" in canvas.label.text()
    assert "#ffffff" in canvas.label.text()
    assert "padding-right: 18px" in canvas.label.text()
    canvas.set_card(
        "Espada",
        "Espada Colossal",
        "poor",
        "Combina pouco",
        [
            {"label": "For", "letter": "A", "display": "A+", "color": "#7dce82"},
            {"label": "Des", "letter": "C", "display": "C", "color": "#ffffff"},
            {"label": "Int", "letter": "-", "display": "·", "color": "#ffffff"},
            {"label": "Fé", "letter": "E", "display": "E-", "color": "#e07a6a"},
            {"label": "Arc", "letter": "-", "display": "·", "color": "#ffffff"},
        ],
    )
    html = canvas.label.text()
    assert html.count("padding-right: 18px") == 5
    assert "For A+" in html
    assert "Des C" in html
    assert "Int ·" in html
    assert "Fé E-" in html
    assert "Arc ·" in html
    canvas.set_text("")
    assert canvas.label.isHidden()


def test_overlay_canvas_places_card_above_the_analyzed_weapon():
    from nightreign_armory.ocr import NAME_BOX
    from nightreign_armory.overlay import CARD_AREA_BOTTOM

    _qt_app()
    canvas = OverlayCanvas()
    canvas.set_text("Weapon")
    canvas.place_on_game(0, 0, 1920, 1080)
    name_top, _name_bottom, name_left, _name_right = NAME_BOX
    assert canvas.label.x() == int(1920 * name_left)
    assert canvas.label.y() == int(1080 * CARD_AREA_BOTTOM) - canvas.label.height() - 8
    assert canvas.label.y() + canvas.label.height() <= int(1080 * CARD_AREA_BOTTOM)
    assert canvas.label.y() + canvas.label.height() < int(1080 * name_top)
    assert canvas.label.maximumWidth() == int(1920 * 0.36)


def test_overlay_canvas_keeps_card_inside_a_narrow_window():
    _qt_app()
    canvas = OverlayCanvas()
    canvas.set_card(
        "A very long weapon name that should wrap",
        "Greatsword",
        "great",
        "Good match",
        sample_stats(("STR", "B")),
    )
    canvas.place_on_game(0, 0, 400, 300)
    assert canvas.label.x() >= 16
    assert canvas.label.x() + canvas.label.width() <= 400
    assert canvas.label.y() >= 16


def test_overlay_fonts_are_bundled():
    from nightreign_armory.fonts import FONT_FILES, font_dir, load_overlay_fonts

    _qt_app()
    for name in FONT_FILES:
        assert (font_dir() / name).is_file()
    assert (font_dir() / "OFL.txt").is_file()
    assert load_overlay_fonts() == "Noto Sans"


def test_overlay_fonts_fall_back_when_files_are_missing(monkeypatch, tmp_path):
    from nightreign_armory import fonts

    _qt_app()
    monkeypatch.setattr(fonts, "font_dir", lambda: tmp_path)
    assert fonts.load_overlay_fonts() == "Sans Serif"


def test_refresh_ui_shows_card_when_a_weapon_is_matched(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.latest_card = {
        "name": "Test Greatsword",
        "type_line": "Greatsword",
        "grade": "great",
        "grade_label": "Good match",
        "scaling": sample_stats(("STR", "B"), color="#7dce82"),
    }
    app.latest_text = "Test Greatsword"
    app.refresh_ui()
    assert app.canvas.card is not None
    assert app.canvas.card["grade"] == "great"
    app.latest_card = None
    app.latest_text = "Test Greatsword\nChoose a Nightfarer"
    app.refresh_ui()
    assert app.canvas.card is None
    assert "Choose a Nightfarer" in app.canvas.text


def test_loop_asks_for_nightfarer_when_weapon_is_read(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.last_window = GameWindow("uuid", "ELDEN RING NIGHTREIGN", 0, 0, 1920, 1080)
    monkeypatch.setattr(
        "nightreign_armory.overlay.capture_window",
        lambda uuid: Image.new("RGB", (8, 8), "white"),
    )
    monkeypatch.setattr("nightreign_armory.overlay.read_character_text", lambda image, lang=None: "")
    monkeypatch.setattr("nightreign_armory.overlay.read_weapon_text", lambda image, lang=None: "Test Greatsword")
    monkeypatch.setattr("nightreign_armory.overlay.match_character", lambda text, characters: None)
    monkeypatch.setattr("nightreign_armory.overlay.place_armory_windows", lambda window: None)
    monkeypatch.setattr(app.stop_event, "wait", _stop_after_wait(app))
    app.loop()
    assert app.latest_card is not None
    assert app.latest_card["name"] == "Test Greatsword"
    assert t("choose_nightfarer") in app.latest_card["grade_label"]
    assert all(item["color"] == "#ffffff" for item in app.latest_card["scaling"])
    assert "Test Greatsword" in app.latest_text
    assert t("choose_nightfarer") in app.latest_text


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
        on_move=lambda: None,
        on_reset=lambda: None,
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


def test_overlay_uses_saved_relative_position():
    _qt_app()
    canvas = OverlayCanvas()
    canvas.set_text("Weapon")
    canvas.place_on_game(0, 0, 1920, 1080)
    canvas.set_saved_position((0.5, 0.4))
    assert canvas.label.x() == int(1920 * 0.5)
    assert canvas.label.y() == int(1080 * 0.4)


def _send_mouse(canvas: OverlayCanvas, event_type, pos: QPoint, buttons) -> None:
    event = QMouseEvent(
        event_type,
        QPointF(pos),
        QPointF(canvas.mapToGlobal(pos)),
        Qt.MouseButton.LeftButton,
        buttons,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(canvas, event)


def test_overlay_edit_mode_allows_dragging_and_restores_click_through():
    _qt_app()
    canvas = OverlayCanvas()
    canvas.place_on_game(0, 0, 1920, 1080)
    canvas.set_text("Weapon")
    canvas.set_edit_mode(True)
    assert canvas.windowFlags() & Qt.WindowType.WindowTransparentForInput == 0
    assert canvas.geometry().getRect() == (0, 0, 1920, 1080)
    assert canvas.mask().contains(canvas.label.geometry().center())
    assert canvas.mask().contains(QPoint(8, 8)) is False
    start_x, start_y = canvas.label.x(), canvas.label.y()
    canvas.move_label_to(start_x + 40, start_y + 30)
    assert canvas.label.x() == start_x + 40
    assert canvas.label.y() == start_y + 30
    canvas.move_label_to(-40, 4000)
    assert canvas.label.x() == 16
    assert canvas.label.y() <= 1080 - canvas.label.height() - 16
    canvas.set_edit_mode(False)
    assert canvas.windowFlags() & Qt.WindowType.WindowTransparentForInput
    assert canvas.mask().isEmpty()
    assert canvas.geometry().getRect() == (0, 0, 1920, 1080)


def test_overlay_edit_mode_drag_follows_mouse_events():
    _qt_app()
    canvas = OverlayCanvas()
    canvas.place_on_game(0, 0, 1920, 1080)
    canvas.set_text("Weapon")
    canvas.set_edit_mode(True)
    start = canvas.label.pos()
    press_at = canvas.label.geometry().center()
    _send_mouse(canvas, QEvent.Type.MouseButtonPress, press_at, Qt.MouseButton.LeftButton)
    _send_mouse(
        canvas,
        QEvent.Type.MouseMove,
        QPoint(press_at.x() + 50, press_at.y() + 20),
        Qt.MouseButton.LeftButton,
    )
    _send_mouse(
        canvas,
        QEvent.Type.MouseButtonRelease,
        QPoint(press_at.x() + 50, press_at.y() + 20),
        Qt.MouseButton.NoButton,
    )
    assert canvas.label.x() == start.x() + 50
    assert canvas.label.y() == start.y() + 20
    assert canvas.mask().contains(canvas.label.geometry().center())


def test_refresh_ui_does_not_reset_card_while_moving(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    saved: list[tuple[float, float]] = []
    monkeypatch.setattr(
        "nightreign_armory.overlay.save_overlay_position",
        lambda x, y: saved.append((x, y)),
    )
    app.toggle_move()
    assert app.edit_mode is True
    assert app.panel.moving is True
    assert app.canvas.text == t("overlay_placeholder")
    app.latest_text = ""
    app.refresh_ui()
    assert app.canvas.text == t("overlay_placeholder")
    app.toggle_move()
    assert app.edit_mode is False
    assert app.panel.moving is False
    assert saved == [(0.4, 0.2)]


def test_turning_overlay_off_finishes_move_mode(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.toggle_move()
    app.toggle()
    assert app.enabled is False
    assert app.edit_mode is False
    assert app.canvas.text == ""


def test_reset_overlay_position_clears_saved_place(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    cleared: list[bool] = []
    monkeypatch.setattr(
        "nightreign_armory.overlay.clear_overlay_position",
        lambda: cleared.append(True),
    )
    app.reset_overlay_position()
    assert cleared == [True]


def test_escape_finishes_move_mode(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path)
    app.toggle_move()
    app._escape_move()
    assert app.edit_mode is False
    assert app.panel.moving is False


def test_control_panel_move_buttons_follow_language():
    panel = _control_panel(lambda: None)
    assert panel.move_button.text() == "Move overlay"
    assert panel.reset_button.text() == "Reset position"
    set_language("pt")
    panel.apply_language(True, moving=True)
    assert panel.move_button.text() == "Concluir movimento"
    assert panel.reset_button.text() == "Redefinir posição"
