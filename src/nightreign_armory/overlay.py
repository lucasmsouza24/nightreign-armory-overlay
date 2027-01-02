from __future__ import annotations

import html
import sys
import time
from threading import Event, Lock, Thread

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QCloseEvent, QFont, QKeySequence, QMouseEvent, QRegion, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from nightreign_armory.capture import (
    PANEL_HEIGHT,
    PANEL_WIDTH,
    available_geometry_for_rect,
    capture_window,
    ensure_overlay_rules,
    find_game_window,
    panel_origin,
    place_armory_windows,
)
from nightreign_armory.catalog import load_armaments, load_characters, match_character, match_weapon
from nightreign_armory.fonts import load_overlay_fonts
from nightreign_armory.i18n import get_language, set_language, t
from nightreign_armory.ocr import NAME_BOX, read_character_text, read_weapon_text
from nightreign_armory.recommend import recommendation, scaling_stats, type_label
from nightreign_armory.settings import (
    clear_overlay_position,
    load_character_id,
    load_lang,
    load_overlay_position,
    save_character_id,
    save_lang,
    save_overlay_position,
)
from nightreign_armory.startup import PrepareWorker, prepare_overlay


GRADE_COLORS = {
    "great": "#7dce82",
    "decent": "#e6c15a",
    "poor": "#e07a6a",
}
# NAME_BOX starts on the game's own weapon name. Keep the card above that panel.
CARD_AREA_BOTTOM = 0.22
STAT_GAP_PX = 18
OVERLAY_BOX_STYLE = (
    "color: #f4e7c5; background: rgba(12, 10, 8, 220); padding: 12px 14px;"
    " border: 1px solid rgba(244, 231, 197, 70); border-radius: 8px;"
)
PANEL_STYLE = """
QWidget {
    background: #120e0c;
    color: #f4e7c5;
    font-size: 13px;
}
QLabel {
    color: #f4e7c5;
}
QComboBox, QPushButton {
    background: #1c1612;
    color: #f4e7c5;
    border: 1px solid #5a4a38;
    padding: 4px 8px;
}
QPushButton:hover, QComboBox:hover {
    border-color: #cbb892;
}
"""


class OverlayCanvas(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Nightreign Armory Overlay")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.font_family = load_overlay_fonts()
        self.edit_mode = False
        self.saved_position: tuple[float, float] | None = None
        self.game_geom = (0, 0, 1920, 1080)
        self._drag_offset: QPoint | None = None
        self.label = QLabel("", self)
        self.label.setFont(QFont(self.font_family, 14, QFont.Weight.Bold))
        self.label.setStyleSheet(OVERLAY_BOX_STYLE)
        self.label.setWordWrap(True)
        self.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.label.hide()

    def set_text(self, text: str) -> None:
        self.label.setTextFormat(Qt.TextFormat.PlainText)
        self.label.setText(text)
        self.label.setVisible(bool(text))
        self._place_label()
        self._update_input_mask()

    def set_card(
        self,
        name: str,
        type_line: str,
        grade: str,
        grade_label: str,
        scaling: list[dict[str, str]],
    ) -> None:
        color = GRADE_COLORS.get(grade, "#f4e7c5")
        scaling_html = (
            "<table cellspacing='0' cellpadding='0'><tr>"
            + "".join(
                "<td style='color: {color}; padding-right: {gap}px;'>{label} {display}</td>".format(
                    color=html.escape(item.get("color", "#ffffff")),
                    gap=STAT_GAP_PX,
                    label=html.escape(item.get("label", "")),
                    display=html.escape(item.get("display", item.get("letter", ""))),
                )
                for item in scaling
            )
            + "</tr></table>"
        )
        self.label.setTextFormat(Qt.TextFormat.RichText)
        self.label.setText(
            "<div style='font-family: \"{family}\";'>"
            "<div style='font-size: 20px; font-weight: 700; color: #f4e7c5;'>{name}</div>"
            "<div style='font-size: 14px; color: #d8c7a0; margin-top: 4px;'>{type_line}</div>"
            "<div style='font-size: 16px; font-weight: 700; color: {color}; margin-top: 6px;'>{grade}</div>"
            "<div style='font-size: 12px; margin-top: 6px;'>{scaling}</div>"
            "</div>".format(
                family=html.escape(self.font_family),
                name=html.escape(name),
                type_line=html.escape(type_line),
                color=color,
                grade=html.escape(grade_label),
                scaling=scaling_html,
            )
        )
        self.label.show()
        self._place_label()
        self._update_input_mask()

    def place_on_game(self, x: int, y: int, width: int, height: int) -> None:
        self.game_geom = (x, y, width, height)
        if self.geometry().getRect() != (x, y, width, height):
            self.setGeometry(x, y, width, height)
        self._place_label()
        self._update_input_mask()

    def set_saved_position(self, position: tuple[float, float] | None) -> None:
        self.saved_position = position
        if self._drag_offset is None:
            self._place_label()
            self._update_input_mask()

    def set_edit_mode(self, enabled: bool) -> None:
        if enabled and self.label.isHidden():
            self.set_text(t("overlay_placeholder"))
        if not enabled and self.edit_mode:
            position = self.relative_position()
            if position is not None:
                self.saved_position = position
        self.edit_mode = enabled
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        if not enabled:
            flags |= Qt.WindowType.WindowTransparentForInput
        visible = self.isVisible()
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        if visible:
            self.show()
        x, y, width, height = self.game_geom
        self.setGeometry(x, y, width, height)
        cursor = Qt.CursorShape.SizeAllCursor if enabled else Qt.CursorShape.ArrowCursor
        self.setCursor(cursor)
        self.label.setCursor(cursor)
        self.setMouseTracking(enabled)
        self._place_label()
        self._update_input_mask()

    def relative_position(self) -> tuple[float, float] | None:
        if self.label.isHidden():
            return None
        width = max(self.width(), 1)
        height = max(self.height(), 1)
        return self.label.x() / width, self.label.y() / height

    def move_label_to(self, x: int, y: int) -> None:
        self._move_label_clamped(QPoint(x, y))
        self._update_input_mask()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self.edit_mode and event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.position().toPoint() - self.label.pos()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.edit_mode and self._drag_offset is not None:
            self._move_label_clamped(event.position().toPoint() - self._drag_offset)
            self._update_input_mask()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self.edit_mode and event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = None
            position = self.relative_position()
            if position is not None:
                self.saved_position = position
            self._update_input_mask()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _place_label(self) -> None:
        if self._drag_offset is not None:
            return
        width = max(self.width(), 1)
        height = max(self.height(), 1)
        self.label.setMaximumWidth(max(int(width * 0.36), 240))
        self.label.adjustSize()
        if self.saved_position is not None:
            label_x = int(width * self.saved_position[0])
            label_y = int(height * self.saved_position[1])
        else:
            _name_top, _name_bottom, name_left, _name_right = NAME_BOX
            label_x = int(width * name_left)
            label_y = int(height * CARD_AREA_BOTTOM) - self.label.height() - 8
        self._move_label_clamped(QPoint(label_x, label_y))

    def _move_label_clamped(self, point: QPoint) -> None:
        width = max(self.width(), 1)
        height = max(self.height(), 1)
        max_x = max(16, width - self.label.width() - 16)
        max_y = max(16, height - self.label.height() - 16)
        label_x = min(max(point.x(), 16), max_x)
        label_y = min(max(point.y(), 16), max_y)
        self.label.move(label_x, label_y)

    def _update_input_mask(self) -> None:
        if self.edit_mode and not self.label.isHidden():
            self.setMask(QRegion(self.label.geometry()))
            return
        self.clearMask()


class ControlPanel(QWidget):
    def __init__(
        self,
        characters: list[dict],
        on_character,
        on_language,
        on_toggle,
        on_move,
        on_reset,
        on_quit,
    ) -> None:
        super().__init__()
        self.on_quit = on_quit
        self.setWindowTitle("Nightreign Armory")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedSize(PANEL_WIDTH, PANEL_HEIGHT)
        self.setStyleSheet(PANEL_STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.status = QLabel(t("searching"))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        row = QHBoxLayout()
        self.nightfarer_label = QLabel("Nightfarer")
        row.addWidget(self.nightfarer_label)
        self.character = QComboBox()
        self.character.addItem(t("choose"), None)
        for character in characters:
            self.character.addItem(character["name"], character["id"])
        self.character.currentIndexChanged.connect(
            lambda index: on_character(self.character.itemData(index))
        )
        row.addWidget(self.character)
        layout.addLayout(row)

        lang_row = QHBoxLayout()
        self.language_label = QLabel(t("language"))
        lang_row.addWidget(self.language_label)
        self.language = QComboBox()
        self.language.blockSignals(True)
        self.language.addItem(t("lang_en"), "en")
        self.language.addItem(t("lang_pt"), "pt")
        self.language.blockSignals(False)
        self.language.currentIndexChanged.connect(
            lambda index: on_language(self.language.itemData(index))
        )
        lang_row.addWidget(self.language)
        layout.addLayout(lang_row)

        buttons = QHBoxLayout()
        self.toggle = QPushButton(t("turn_off"))
        self.toggle.clicked.connect(on_toggle)
        self.quit_button = QPushButton(t("quit"))
        self.quit_button.clicked.connect(on_quit)
        buttons.addWidget(self.toggle)
        buttons.addWidget(self.quit_button)
        layout.addLayout(buttons)

        move_row = QHBoxLayout()
        self.move_button = QPushButton(t("move_overlay"))
        self.move_button.clicked.connect(on_move)
        self.reset_button = QPushButton(t("reset_position"))
        self.reset_button.clicked.connect(on_reset)
        move_row.addWidget(self.move_button)
        move_row.addWidget(self.reset_button)
        layout.addLayout(move_row)

        self.hint = QLabel(t("hint"))
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)

    def set_status(self, text: str) -> None:
        self.status.setText(text)

    def select_character(self, character_id: int) -> None:
        index = self.character.findData(character_id)
        if index >= 0 and self.character.currentIndex() != index:
            self.character.blockSignals(True)
            self.character.setCurrentIndex(index)
            self.character.blockSignals(False)

    def select_language(self, lang: str) -> None:
        index = self.language.findData(lang)
        if index >= 0 and self.language.currentIndex() != index:
            self.language.blockSignals(True)
            self.language.setCurrentIndex(index)
            self.language.blockSignals(False)

    def set_characters(self, characters: list[dict], selected_id: int | None) -> None:
        self.character.blockSignals(True)
        self.character.clear()
        self.character.addItem(t("choose"), None)
        for character in characters:
            self.character.addItem(character["name"], character["id"])
        self.character.blockSignals(False)
        if selected_id is not None:
            self.select_character(selected_id)

    def apply_language(self, enabled: bool, moving: bool = False) -> None:
        self.language_label.setText(t("language"))
        self.hint.setText(t("hint"))
        self.toggle.setText(t("turn_off") if enabled else t("turn_on"))
        self.quit_button.setText(t("quit"))
        self.move_button.setText(t("done_moving") if moving else t("move_overlay"))
        self.reset_button.setText(t("reset_position"))
        choose_index = self.character.findData(None)
        if choose_index >= 0:
            self.character.setItemText(choose_index, t("choose"))

    def set_move_mode(self, moving: bool) -> None:
        self.move_button.setText(t("done_moving") if moving else t("move_overlay"))

    def closeEvent(self, event: QCloseEvent) -> None:
        self.on_quit()
        event.accept()


class ArmoryApp:
    def __init__(self) -> None:
        self.lock = Lock()
        self.characters = load_characters()
        self.armaments = load_armaments()
        self.character_by_id = {character["id"]: character for character in self.characters}
        self.selected_id: int | None = None
        self.enabled = True
        self.edit_mode = False
        self.stop_event = Event()
        self.latest_text = ""
        self.latest_card: dict | None = None
        self.latest_status = t("searching")
        self.game_geom = (1600, 0, 1920, 1080)

        self.canvas = OverlayCanvas()
        self.canvas.set_saved_position(load_overlay_position())
        self.panel = ControlPanel(
            self.characters,
            on_character=self.set_character,
            on_language=self.change_language,
            on_toggle=self.toggle,
            on_move=self.toggle_move,
            on_reset=self.reset_overlay_position,
            on_quit=self.quit,
        )
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_ui)
        self.timer.start(150)
        shortcut_parent = self.panel if isinstance(self.panel, QWidget) else QApplication.instance()
        self.escape_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), shortcut_parent)
        self.escape_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self.escape_shortcut.activated.connect(self._escape_move)
        self.worker = Thread(target=self.loop, daemon=True)
        self.last_window = None
        self.last_place = 0.0
        self.language_worker: PrepareWorker | None = None
        saved_id = load_character_id()
        if saved_id in self.character_by_id:
            self.selected_id = saved_id
        self.panel.select_language(get_language())

    def set_character(self, character_id: int | None) -> None:
        if character_id is None and self.selected_id is not None:
            self.panel.select_character(self.selected_id)
            return
        self.selected_id = character_id
        save_character_id(character_id)

    def change_language(self, lang: str | None) -> None:
        if lang not in {"en", "pt"} or lang == get_language() or self.language_worker is not None:
            self.panel.select_language(get_language())
            return
        previous = get_language()
        self.panel.set_status(t("preparing", language=t(f"lang_{lang}")))
        worker = PrepareWorker(lang)
        self.language_worker = worker

        def on_ok() -> None:
            self._apply_language(lang)
            self.language_worker = None

        def on_fail(detail: str) -> None:
            self.language_worker = None
            self.panel.select_language(previous)
            self.latest_status = t("error", detail=detail)
            self.panel.set_status(self.latest_status)

        worker.succeeded.connect(on_ok)
        worker.failed.connect(on_fail)
        worker.start()

    def _apply_language(self, lang: str) -> None:
        with self.lock:
            set_language(lang)
            save_lang(lang)
            self.characters = load_characters(lang)
            self.armaments = load_armaments(lang)
            self.character_by_id = {character["id"]: character for character in self.characters}
            self.latest_text = ""
            self.latest_card = None
            self.latest_status = t("searching")
        self.panel.set_characters(self.characters, self.selected_id)
        self.panel.apply_language(self.enabled, self.edit_mode)
        self.panel.select_language(lang)

    def toggle(self) -> None:
        self.enabled = not self.enabled
        self.panel.toggle.setText(t("turn_off") if self.enabled else t("turn_on"))
        if not self.enabled:
            if self.edit_mode:
                self.finish_move()
            self.canvas.set_text("")

    def toggle_move(self) -> None:
        if self.edit_mode:
            self.finish_move()
            return
        if not self.enabled:
            return
        self.edit_mode = True
        self.canvas.place_on_game(*self.game_geom)
        self.canvas.set_edit_mode(True)
        self.panel.set_move_mode(True)
        self.panel.raise_()
        if self.latest_card is None and not self.latest_text:
            self.canvas.set_text(t("overlay_placeholder"))

    def finish_move(self) -> None:
        position = self.canvas.relative_position()
        if position is not None:
            save_overlay_position(*position)
            self.canvas.set_saved_position(position)
        self.edit_mode = False
        self.canvas.set_edit_mode(False)
        self.panel.set_move_mode(False)

    def _escape_move(self) -> None:
        if self.edit_mode:
            self.finish_move()

    def reset_overlay_position(self) -> None:
        clear_overlay_position()
        self.canvas.set_saved_position(None)

    def quit(self) -> None:
        self.stop_event.set()
        QApplication.instance().quit()

    def start(self) -> None:
        ensure_overlay_rules()
        game_x, game_y, game_width, game_height = self.game_geom
        self.panel.move(
            *panel_origin(
                game_x,
                game_y,
                game_width,
                game_height,
                available_geometry_for_rect(game_x, game_y, game_width, game_height),
            )
        )
        self.panel.show()
        self.canvas.show()
        if self.selected_id is not None:
            self.panel.select_character(self.selected_id)
        self.worker.start()

    def refresh_ui(self) -> None:
        x, y, w, h = self.game_geom
        self.canvas.place_on_game(x, y, w, h)
        self.panel.set_status(self.latest_status)
        if self.enabled:
            if self.latest_card is not None:
                self.canvas.set_card(
                    self.latest_card["name"],
                    self.latest_card["type_line"],
                    self.latest_card["grade"],
                    self.latest_card["grade_label"],
                    self.latest_card["scaling"],
                )
            elif self.edit_mode and not self.latest_text:
                self.canvas.set_text(t("overlay_placeholder"))
            else:
                self.canvas.set_text(self.latest_text)
        if self.selected_id is not None and not self.panel.character.view().isVisible():
            self.panel.select_character(self.selected_id)

    def loop(self) -> None:
        while not self.stop_event.is_set():
            try:
                window = self.last_window or find_game_window()
                if window is None:
                    self.latest_status = t("not_running")
                    self.latest_text = ""
                    self.latest_card = None
                    self.stop_event.wait(0.8)
                    continue
                self.last_window = window
                self.game_geom = (window.x, window.y, window.width, window.height)
                now = time.time()
                if now - self.last_place >= 1.2:
                    place_armory_windows(window)
                    self.last_place = now
                if not self.enabled:
                    self.latest_status = t("overlay_off")
                    self.stop_event.wait(0.4)
                    continue
                try:
                    image = capture_window(window.uuid)
                except Exception:
                    self.last_window = None
                    raise
                with self.lock:
                    lang = get_language()
                    characters = self.characters
                    armaments = self.armaments
                    selected_id = self.selected_id
                    character_by_id = self.character_by_id
                if selected_id is None:
                    detected = match_character(read_character_text(image, lang=lang), characters)
                    if detected:
                        self.selected_id = detected["id"]
                        save_character_id(self.selected_id)
                        selected_id = detected["id"]
                ocr_text = read_weapon_text(image, lang=lang)
                weapon = match_weapon(ocr_text, armaments)
                character = character_by_id.get(selected_id) if selected_id else None
                if weapon and character:
                    rec = recommendation(character, weapon, lang=lang)
                    preferred = t("preferred_type", lang=lang) if rec["preferred_type"] else ""
                    type_line = f"{rec['type_label']}{preferred}"
                    self.latest_card = {
                        "name": weapon["name"],
                        "type_line": type_line,
                        "grade": rec["grade"],
                        "grade_label": rec["grade_label"],
                        "scaling": rec["scaling_stats"],
                    }
                    self.latest_text = (
                        f"{weapon['name']}\n"
                        f"{type_line}\n"
                        f"{rec['scaling_text']}\n"
                        f"{rec['grade_label']}"
                    )
                    self.latest_status = f"{character['name']}: {weapon['name']}"
                elif weapon:
                    type_line = type_label(str(weapon.get("type", "")), lang=lang)
                    white_stats = scaling_stats(None, weapon, lang=lang)
                    self.latest_card = {
                        "name": weapon["name"],
                        "type_line": type_line,
                        "grade": "",
                        "grade_label": t("choose_nightfarer", lang=lang),
                        "scaling": white_stats,
                    }
                    self.latest_text = f"{weapon['name']}\n{t('choose_nightfarer', lang=lang)}"
                    self.latest_status = t("weapon_read", lang=lang)
                else:
                    self.latest_card = None
                    self.latest_text = ""
                    self.latest_status = t("no_weapon", lang=lang)
            except Exception as exc:
                self.latest_status = t("error", detail=str(exc))
            self.stop_event.wait(0.45)


def run(character_name: str | None = None, lang: str | None = None) -> int:
    resolved = set_language(lang or load_lang() or "en")
    save_lang(resolved)
    app = QApplication(sys.argv)
    app.setApplicationName("Nightreign Armory Overlay")
    app.setDesktopFileName("nightreign-armory-overlay")
    app.setFont(QFont(load_overlay_fonts(), 11))
    if not prepare_overlay(resolved):
        return 1
    armory = ArmoryApp()
    if character_name:
        for character in armory.characters:
            if character["name"] == character_name:
                armory.selected_id = character["id"]
                save_character_id(character["id"])
                break
    armory.start()
    return app.exec()
