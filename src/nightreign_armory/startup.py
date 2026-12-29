from __future__ import annotations

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QMessageBox, QProgressDialog, QWidget

from nightreign_armory.gamedata import GameDataError, catalog_is_current, ensure_catalog, ensure_oodle_helper, find_game_dir
from nightreign_armory.i18n import t
from nightreign_armory.ocr import ensure_tessdata
from nightreign_armory.runtime import find_tesseract, find_traineddata, find_wine


class PrepareWorker(QThread):
    failed = pyqtSignal(str)
    succeeded = pyqtSignal()

    def __init__(self, lang: str) -> None:
        super().__init__()
        self.lang = lang

    def run(self) -> None:
        try:
            ensure_tessdata(self.lang)
            ensure_catalog(lang=self.lang)
        except Exception as exc:  # noqa: BLE001 - shown in the GUI
            self.failed.emit(str(exc))
            return
        self.succeeded.emit()


def missing_runtime() -> list[str]:
    missing: list[str] = []
    try:
        find_game_dir()
    except GameDataError:
        missing.append(t("missing_nightreign"))
    if not find_tesseract():
        missing.append(t("missing_tesseract"))
    if not find_wine():
        missing.append(t("missing_wine"))
    try:
        ensure_oodle_helper()
    except GameDataError:
        missing.append(t("missing_helper"))
    return missing


def show_missing_dialog(parent: QWidget | None, missing: list[str]) -> None:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Critical)
    box.setWindowTitle(t("missing_title"))
    box.setText(t("missing_intro"))
    box.setInformativeText("\n".join(f"- {item}" for item in missing))
    box.exec()


def prepare_overlay(lang: str, parent: QWidget | None = None) -> bool:
    missing = missing_runtime()
    if missing:
        show_missing_dialog(parent, missing)
        return False
    needs_work = find_traineddata(lang) is None or not catalog_is_current(lang=lang)
    if not needs_work:
        return True

    progress = QProgressDialog(t("preparing_body"), None, 0, 0, parent)
    progress.setWindowTitle(t("preparing_title"))
    progress.setCancelButton(None)
    progress.setMinimumDuration(0)
    progress.setAutoClose(False)
    progress.setAutoReset(False)
    progress.show()

    worker = PrepareWorker(lang)
    result = {"ok": False, "error": ""}

    def on_fail(detail: str) -> None:
        result["error"] = detail
        progress.close()

    def on_ok() -> None:
        result["ok"] = True
        progress.close()

    worker.failed.connect(on_fail)
    worker.succeeded.connect(on_ok)
    worker.start()
    while worker.isRunning():
        progress.repaint()
        QThread.msleep(50)
        from PyQt6.QtWidgets import QApplication

        QApplication.processEvents()
    worker.wait()
    if result["ok"]:
        return True
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Critical)
    box.setWindowTitle(t("missing_title"))
    box.setText(t("prepare_failed", detail=result["error"] or "unknown error"))
    box.exec()
    return False
