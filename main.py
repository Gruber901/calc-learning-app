# main.py
import subprocess
import sys
import warnings
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase

from app.main_window import MainWindow
from app.styles import STYLESHEET

ROOT = Path(__file__).parent


def load_fonts():
    for font_file in (ROOT / "assets" / "fonts").glob("*.ttf"):
        font_id = QFontDatabase.addApplicationFont(str(font_file))
        if font_id == -1:
            warnings.warn(f"Failed to load font: {font_file.name}")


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
    app = QApplication(sys.argv)
    load_fonts()
    app.setStyleSheet(STYLESHEET)

    window = MainWindow()
    window.show()
    QTimer.singleShot(0, lambda: start_prerender(app))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
