from __future__ import annotations

import sys
import time
from threading import Event, Thread

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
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
from nightreign_armory.ocr import read_character_text, read_weapon_text
from nightreign_armory.recommend import recommendation
from nightreign_armory.settings import load_character_id, save_character_id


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
    def __init__(self, characters: list[dict], on_character, on_toggle, on_quit) -> None:
        super().__init__()
        self.setWindowTitle("Nightreign Armory")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setFixedSize(340, 210)
        layout = QVBoxLayout(self)

        self.status = QLabel("Procurando o Nightreign...")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        row = QHBoxLayout()
        row.addWidget(QLabel("Nightfarer"))
        self.character = QComboBox()
        self.character.addItem("Escolher...", None)
        for character in characters:
            self.character.addItem(character["name"], character["id"])
        self.character.currentIndexChanged.connect(
            lambda index: on_character(self.character.itemData(index))
        )
        row.addWidget(self.character)
        layout.addLayout(row)

        buttons = QHBoxLayout()
        self.toggle = QPushButton("Desligar")
        self.toggle.clicked.connect(on_toggle)
        quit_button = QPushButton("Sair")
        quit_button.clicked.connect(on_quit)
        buttons.addWidget(self.toggle)
        buttons.addWidget(quit_button)
        layout.addLayout(buttons)

        hint = QLabel("Abra o inventário e selecione uma arma. Janela sem borda.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

    def set_status(self, text: str) -> None:
        self.status.setText(text)

    def select_character(self, character_id: int) -> None:
        index = self.character.findData(character_id)
        if index >= 0 and self.character.currentIndex() != index:
            self.character.blockSignals(True)
            self.character.setCurrentIndex(index)
            self.character.blockSignals(False)


class ArmoryApp:
    def __init__(self) -> None:
        self.characters = load_characters()
        self.armaments = load_armaments()
        self.character_by_id = {character["id"]: character for character in self.characters}
        self.selected_id: int | None = None
        self.enabled = True
        self.stop_event = Event()
        self.latest_text = ""
        self.latest_status = "Procurando o Nightreign..."
        self.game_geom = (1600, 0, 1920, 1080)

        self.canvas = OverlayCanvas()
        self.panel = ControlPanel(
            self.characters,
            on_character=self.set_character,
            on_toggle=self.toggle,
            on_quit=self.quit,
        )
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_ui)
        self.timer.start(150)
        self.worker = Thread(target=self.loop, daemon=True)
        self.last_window = None
        self.last_place = 0.0
        saved_id = load_character_id()
        if saved_id in self.character_by_id:
            self.selected_id = saved_id

    def set_character(self, character_id: int | None) -> None:
        if character_id is None and self.selected_id is not None:
            self.panel.select_character(self.selected_id)
            return
        self.selected_id = character_id
        save_character_id(character_id)

    def toggle(self) -> None:
        self.enabled = not self.enabled
        self.panel.toggle.setText("Desligar" if self.enabled else "Ligar")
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
                    self.latest_status = "Nightreign não está aberto."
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
                    self.latest_status = "Overlay desligado."
                    self.stop_event.wait(0.4)
                    continue
                try:
                    image = capture_window(window.uuid)
                except Exception:
                    self.last_window = None
                    raise
                if self.selected_id is None:
                    detected = match_character(read_character_text(image), self.characters)
                    if detected:
                        self.selected_id = detected["id"]
                        save_character_id(self.selected_id)
                ocr_text = read_weapon_text(image)
                weapon = match_weapon(ocr_text, self.armaments)
                character = self.character_by_id.get(self.selected_id) if self.selected_id else None
                if weapon and character:
                    rec = recommendation(character, weapon)
                    preferred = "  tipo preferido" if rec["preferred_type"] else ""
                    self.latest_text = (
                        f"{weapon['name']}\n"
                        f"{rec['type_label']}{preferred}\n"
                        f"{rec['scaling_text']}\n"
                        f"{rec['grade_label']}"
                    )
                    self.latest_status = f"{character['name']}: {weapon['name']}"
                elif weapon:
                    self.latest_text = f"{weapon['name']}\nEscolha o Nightfarer"
                    self.latest_status = "Arma lida. Escolha o personagem."
                else:
                    self.latest_text = ""
                    self.latest_status = "Inventário sem arma reconhecida."
            except Exception as exc:
                self.latest_status = f"Erro: {exc}"
            self.stop_event.wait(0.45)


def run(character_name: str | None = None) -> int:
    app = QApplication(sys.argv)
    armory = ArmoryApp()
    if character_name:
        for character in armory.characters:
            if character["name"] == character_name:
                armory.selected_id = character["id"]
                save_character_id(character["id"])
                break
    armory.start()
    return app.exec()
