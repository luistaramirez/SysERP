from __future__ import annotations

import sys

try:
    from PySide6.QtWidgets import QApplication, QLabel, QMainWindow
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("Install with: pip install -e .[desktop]") from exc


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SYSERP Desktop")
        self.setCentralWidget(QLabel("Modulo corporativo listo para contabilidad y administracion"))


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.resize(800, 400)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
