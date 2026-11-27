# main.py
import logging
import subprocess
import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QFontDatabase, QIcon

from app import APP_TITLE, __version__
from app.content import store
from app.main_window import MainWindow
from app.paths import app_data_dir, is_frozen, resource_root
from app.styles import STYLESHEET

ROOT = resource_root()          # project folder, or the bundle folder in the built app
log = logging.getLogger("calc_app")


def setup_logging():
    """Write warnings and errors to %LOCALAPPDATA%\\CalcLearningApp\\app.log (and the console)."""
    log_path = app_data_dir() / "app.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(log_path, mode="w", encoding="utf-8"),
                  logging.StreamHandler()])
    logging.getLogger("matplotlib").setLevel(logging.WARNING)

    def log_uncaught(exc_type, exc, tb):          # crashes end up in the log too
        log.critical("Uncaught exception", exc_info=(exc_type, exc, tb))
        sys.__excepthook__(exc_type, exc, tb)
    sys.excepthook = log_uncaught
    log.info("Log file: %s", log_path)


def set_windows_app_id():
    """Without this, Windows groups the window under python.exe and shows Python's
    taskbar icon instead of ours. Must run before the first window is created."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"CalcLearningApp.{__version__}")
        except Exception:
            log.warning("Couldn't set the Windows app id; the taskbar may show Python's icon")


def load_icon(app):
    """Window/taskbar icon: assets/icon.ico or assets/icon.png, whichever exists."""
    for name in ("icon.ico", "icon.png"):
        path = ROOT / "assets" / name
        if path.exists():
            app.setWindowIcon(QIcon(str(path)))
            return
    log.info("No app icon found (add assets/icon.ico or assets/icon.png)")


def load_fonts():
    for font_file in (ROOT / "assets" / "fonts").glob("*.ttf"):
        font_id = QFontDatabase.addApplicationFont(str(font_file))
        if font_id == -1:
            log.warning("Failed to load font: %s", font_file.name)
        else:
            log.info("Loaded font %s: %s", font_file.name,
                     QFontDatabase.applicationFontFamilies(font_id))


def warn_content_errors(parent):
    """Tell the user which content files were skipped because they couldn't be read."""
    errors = store().errors
    if not errors:
        return
    lines = "\n".join(f"• {path}: {msg}" for path, msg in errors)
    QMessageBox.warning(
        parent, "Some content couldn't be loaded",
        "These files have errors and were skipped. The rest of the app works normally.\n\n"
        f"{lines}\n\nDetails are in {app_data_dir() / 'app.log'}")


def start_prerender(app):
    """Render every lesson's math into the disk cache in a background process,
    so lessons open instantly. Stopped when the app quits."""
    no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)      # no console flash on Windows
    proc = subprocess.Popen([sys.executable, "-m", "app.prerender"], cwd=ROOT,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=no_window)

    def stop():
        if proc.poll() is not None:
            return
        if sys.platform == "win32":      # /T also ends its worker processes
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, creationflags=no_window)
        else:
            proc.kill()
    app.aboutToQuit.connect(stop)


def main():
    setup_logging()
    set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    app.setApplicationVersion(__version__)
    log.info("%s %s", APP_TITLE, __version__)
    load_icon(app)
    load_fonts()
    app.setStyleSheet(STYLESHEET)

    window = MainWindow()
    window.show()
    QTimer.singleShot(0, window.ask_level_if_unset)       # first run: Calc 1 / Calc 2 / Both
    QTimer.singleShot(0, lambda: warn_content_errors(window))
    if not is_frozen():          # the built app ships its lesson math already rendered
        QTimer.singleShot(0, lambda: start_prerender(app))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
