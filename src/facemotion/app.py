from __future__ import annotations

import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel, QFileDialog, QToolBar
from PySide6.QtGui import QAction, QPixmap
from PySide6.QtCore import Qt


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("FaceMotion")
        self.resize(1100, 720)
        self.image_label = QLabel("از منوی «File» یک تصویر چهره باز کنید")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("background:#20242b;color:#e8e8e8;font-size:18px;")
        self.setCentralWidget(self.image_label)
        toolbar = QToolBar("Main")
        self.addToolBar(toolbar)
        open_action = QAction("باز کردن تصویر", self)
        open_action.triggered.connect(self.open_image)
        toolbar.addAction(open_action)
        self.statusBar().showMessage("FaceMotion — نسخه اولیه")

    def open_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "انتخاب تصویر چهره", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if not path:
            return
        pixmap = QPixmap(path)
        if pixmap.isNull():
            self.statusBar().showMessage("خواندن تصویر ناموفق بود")
            return
        self.image_label.setPixmap(
            pixmap.scaled(self.image_label.size(), Qt.AspectRatioMode.KeepAspectRatio,
                          Qt.TransformationMode.SmoothTransformation)
        )
        self.statusBar().showMessage(path)


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
