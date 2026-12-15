import ctypes
import sys
from PySide6.QtGui import QIcon, QImageReader
from PySide6.QtWidgets import QApplication
from src.constants import QT_ALLOCATION_LIMIT_MB
from src.ui.main_window import ICONS_DIR, MainWindow


def main() -> int:
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "projekt.imagerescaler.benchmark.1"
        )

    QImageReader.setAllocationLimit(QT_ALLOCATION_LIMIT_MB)

    app = QApplication(sys.argv)
    app.setApplicationName("ImageRescalerBenchmark")
    app.setWindowIcon(QIcon(str(ICONS_DIR / "app_icon.ico")))

    window = MainWindow()
    window.showMaximized()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
