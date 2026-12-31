from __future__ import annotations

import sys
import time
from threading import Event, Lock, Thread

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QCloseEvent, QFont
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
    capture_window,
    ensure_overlay_rules,
    find_game_window,
    place_armory_windows,
)
from nightreign_armory.catalog import load_armaments, load_characters, match_character, match_weapon
from nightreign_armory.i18n import get_language, set_language, t
from nightreign_armory.ocr import read_character_text, read_weapon_text
from nightreign_armory.recommend import recommendation
from nightreign_armory.settings import load_character_id, load_lang, save_character_id, save_lang
from nightreign_armory.startup import PrepareWorker, prepare_overlay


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
        self.label = QLabel("", self)
        self.label.setFont(QFont("Noto Sans", 14, QFont.Weight.Bold))
        self.label.setStyleSheet(
            "color: #f4e7c5; background: rgba(12, 10, 8, 170); padding: 8px 10px; border-radius: 6px;"
        )
        self.label.move(40, 80)
        self.label.adjustSize()

    def set_text(self, text: str) -> None:
        self.label.setText(text)
        self.label.adjustSize()

    def place_on_game(self, x: int, y: int, width: int, height: int) -> None:
        if self.geometry().getRect() != (x, y, width, height):
            self.setGeometry(x, y, width, height)
        self.label.move(int(width * 0.36), int(height * 0.52))


class ControlPanel(QWidget):
    def __init__(self, characters: list[dict], on_character, on_language, on_toggle, on_quit) -> None:
        super().__init__()
        self.on_quit = on_quit
        self.setWindowTitle("Nightreign Armory")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedSize(340, 250)
        layout = QVBoxLayout(self)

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

    def apply_language(self, enabled: bool) -> None:
        self.language_label.setText(t("language"))
        self.hint.setText(t("hint"))
        self.toggle.setText(t("turn_off") if enabled else t("turn_on"))
        self.quit_button.setText(t("quit"))
        choose_index = self.character.findData(None)
        if choose_index >= 0:
            self.character.setItemText(choose_index, t("choose"))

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
        self.stop_event = Event()
        self.latest_text = ""
        self.latest_status = t("searching")
        self.game_geom = (1600, 0, 1920, 1080)

        self.canvas = OverlayCanvas()
        self.panel = ControlPanel(
            self.characters,
            on_character=self.set_character,
            on_language=self.change_language,
            on_toggle=self.toggle,
            on_quit=self.quit,
        )
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_ui)
        self.timer.start(150)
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
            self.latest_status = t("searching")
        self.panel.set_characters(self.characters, self.selected_id)
        self.panel.apply_language(self.enabled)
        self.panel.select_language(lang)

    def toggle(self) -> None:
        self.enabled = not self.enabled
        self.panel.toggle.setText(t("turn_off") if self.enabled else t("turn_on"))
        if not self.enabled:
            self.canvas.set_text("")

    def quit(self) -> None:
        self.stop_event.set()
        QApplication.instance().quit()

    def start(self) -> None:
        ensure_overlay_rules()
        self.panel.move(1560, 760)
        self.panel.show()
        self.canvas.show()
        if self.selected_id is not None:
            self.panel.select_character(self.selected_id)
        self.worker.start()

    def refresh_ui(self) -> None:
        x, y, w, h = self.game_geom
        self.canvas.place_on_game(x, y, w, h)
        self.panel.status.setText(self.latest_status)
        if self.enabled:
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
                    self.latest_text = (
                        f"{weapon['name']}\n"
                        f"{rec['type_label']}{preferred}\n"
                        f"{rec['scaling_text']}\n"
                        f"{rec['grade_label']}"
                    )
                    self.latest_status = f"{character['name']}: {weapon['name']}"
                elif weapon:
                    self.latest_text = f"{weapon['name']}\n{t('choose_nightfarer', lang=lang)}"
                    self.latest_status = t("weapon_read", lang=lang)
                else:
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
