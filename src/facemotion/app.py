from __future__ import annotations
import sys
import cv2
from PySide6.QtWidgets import QApplication, QMainWindow, QFileDialog, QToolBar, QComboBox, QMessageBox
from PySide6.QtGui import QAction, QPixmap, QImage
from PySide6.QtCore import QTimer
from .canvas import FaceCanvas
from .render import render_frame, export_wmv

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FaceMotion")
        self.resize(1180, 780)
        self.canvas = FaceCanvas()
        self.canvas.region_created.connect(self.add_region)
        self.setCentralWidget(self.canvas)
        self.image = None
        self.eye_regions = []
        self.mouth_region = None
        self.preview_timer = QTimer(self)
        self.preview_timer.timeout.connect(self.preview_step)
        self.preview_index = 0
        toolbar = QToolBar("Main")
        self.addToolBar(toolbar)
        for label, callback in [("باز کردن تصویر", self.open_image), ("پیش‌نمایش", self.toggle_preview), ("خروجی WMV", self.export_video)]:
            action = QAction(label, self)
            action.triggered.connect(callback)
            toolbar.addAction(action)
        self.region_mode = QComboBox()
        self.region_mode.addItem("انتخاب چشم", "eye")
        self.region_mode.addItem("انتخاب دهان", "mouth")
        self.region_mode.currentIndexChanged.connect(lambda: setattr(self.canvas, "mode", self.region_mode.currentData()))
        toolbar.addWidget(self.region_mode)
        self.statusBar().showMessage("تصویر را باز کنید و محدوده چشم و دهان را با ماوس مشخص کنید.")

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "انتخاب تصویر چهره", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if not path: return
        image = cv2.imread(path)
        if image is None:
            QMessageBox.warning(self, "FaceMotion", "خواندن تصویر ناموفق بود.")
            return
        self.preview_timer.stop()
        self.image = image
        self.eye_regions, self.mouth_region = [], None
        self.canvas.set_image(QPixmap(path))
        self.statusBar().showMessage(f"تصویر بارگذاری شد: {path}")

    def add_region(self, kind, rect):
        if self.image is None: return
        sx = self.image.shape[1] / max(1, self.canvas.pixmap_item.pixmap().width())
        sy = self.image.shape[0] / max(1, self.canvas.pixmap_item.pixmap().height())
        region = (int(rect.x()*sx), int(rect.y()*sy), int(rect.width()*sx), int(rect.height()*sy))
        if kind == "eye":
            self.eye_regions.append(region)
            self.statusBar().showMessage(f"محدوده چشم ثبت شد ({len(self.eye_regions)}).")
        else:
            self.mouth_region = region
            self.statusBar().showMessage("محدوده دهان ثبت شد.")

    def toggle_preview(self):
        if self.image is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک تصویر باز کنید.")
            return
        if self.preview_timer.isActive():
            self.preview_timer.stop()
            self.canvas.set_image(self._pixmap(self.image))
        else:
            self.preview_index = 0
            self.preview_timer.start(80)

    def preview_step(self):
        frame = render_frame(self.image, self.eye_regions, self.mouth_region, self.preview_index/50.0)
        self.preview_index += 1
        self.canvas.set_image(self._pixmap(frame))

    @staticmethod
    def _pixmap(frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        return QPixmap.fromImage(QImage(rgb.data, w, h, 3*w, QImage.Format.Format_RGB888).copy())

    def export_video(self):
        if self.image is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک تصویر باز کنید.")
            return
        if not self.eye_regions and self.mouth_region is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا محدوده چشم یا دهان را مشخص کنید.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره ویدئوی WMV", "animation.wmv", "Windows Media Video (*.wmv)")
        if not path: return
        if not path.lower().endswith(".wmv"): path += ".wmv"
        try:
            self.preview_timer.stop()
            self.statusBar().showMessage("در حال ساخت ویدئو...")
            QApplication.processEvents()
            export_wmv(self.image, self.eye_regions, self.mouth_region, path)
            QMessageBox.information(self, "FaceMotion", f"ویدئو ذخیره شد:\n{path}")
            self.statusBar().showMessage("خروجی WMV آماده است.")
        except FileNotFoundError:
            QMessageBox.critical(self, "FFmpeg یافت نشد", "برای خروجی WMV باید FFmpeg نصب باشد و مسیر آن در PATH قرار گیرد.")
        except Exception as exc:
            QMessageBox.critical(self, "خطا در خروجی", str(exc))

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
