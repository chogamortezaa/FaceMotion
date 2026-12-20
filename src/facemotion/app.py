from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QAction, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QMainWindow, QMessageBox,
    QSpinBox, QToolBar, QDockWidget, QWidget, QFormLayout, QPushButton, QDoubleSpinBox, QSlider, QLabel,
)

from .canvas import FaceCanvas
from .animation import AnimationTimeline
from .project import load_project, save_project as write_project
from .render import export_wmv, render_frame


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FaceMotion")
        self.resize(1180, 780)
        self.canvas = FaceCanvas()
        self.canvas.region_created.connect(self.add_region)
        self.setCentralWidget(self.canvas)

        self.image: np.ndarray | None = None
        self.image_path: Path | None = None
        self.eye_regions: list[tuple[int, int, int, int]] = []
        self.mouth_region: tuple[int, int, int, int] | None = None
        self.brow_regions: list[tuple[int, int, int, int]] = []
        self.timeline = AnimationTimeline()
        self.preview_timer = QTimer(self)
        self.preview_timer.timeout.connect(self.preview_step)
        self.preview_index = 0
        self._build_timeline_panel()

        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        actions = [
            ("باز کردن تصویر", self.open_image),
            ("باز کردن پروژه", self.open_project),
            ("ذخیره پروژه", self.save_project),
            ("پاک‌کردن ناحیه‌ها", self.clear_regions),
            ("پیش‌نمایش", self.toggle_preview),
            ("خروجی WMV", self.export_video),
        ]
        for label, callback in actions:
            action = QAction(label, self)
            action.triggered.connect(lambda checked=False, fn=callback: fn())
            toolbar.addAction(action)

        self.region_mode = QComboBox()
        self.region_mode.addItem("انتخاب چشم", "eye")
        self.region_mode.addItem("انتخاب دهان", "mouth")
        self.region_mode.addItem("انتخاب ابرو", "brow")
        self.region_mode.currentIndexChanged.connect(
            lambda: setattr(self.canvas, "mode", self.region_mode.currentData())
        )
        toolbar.addWidget(self.region_mode)

        toolbar.addSeparator()
        toolbar.addWidget(self._label("مدت (ثانیه)"))
        self.duration = QSpinBox()
        self.duration.setRange(1, 30)
        self.duration.setValue(4)
        toolbar.addWidget(self.duration)
        toolbar.addWidget(self._label("فریم/ثانیه"))
        self.fps = QSpinBox()
        self.fps.setRange(12, 60)
        self.fps.setValue(24)
        toolbar.addWidget(self.fps)

        self.statusBar().showMessage(
            "تصویر را باز کنید؛ سپس با ماوس محدوده چشم و دهان را مشخص کنید."
        )

    def _build_timeline_panel(self):
        dock = QDockWidget("انیمیشن و فریم کلیدی", self)
        panel = QWidget()
        form = QFormLayout(panel)
        self.timeline_frame = QSpinBox()
        self.timeline_frame.setRange(0, 100000)
        form.addRow("شماره فریم", self.timeline_frame)
        self.timeline_property = QComboBox()
        self.timeline_property.addItem("پلک چشم", "blink")
        self.timeline_property.addItem("باز شدن دهان", "mouth_open")
        self.timeline_property.addItem("حرکت عنبیه افقی", "iris_x")
        self.timeline_property.addItem("حرکت عنبیه عمودی", "iris_y")
        self.timeline_property.addItem("حالت ابرو", "brow_expression")
        form.addRow("ویژگی", self.timeline_property)
        self.timeline_value = QDoubleSpinBox()
        self.timeline_value.setRange(-1.0, 1.0)
        self.timeline_value.setSingleStep(0.1)
        self.timeline_value.setDecimals(2)
        form.addRow("مقدار", self.timeline_value)
        self.timeline_interpolation = QComboBox()
        self.timeline_interpolation.addItem("خطی", "linear")
        self.timeline_interpolation.addItem("نرم", "smooth")
        self.timeline_interpolation.addItem("ثابت", "hold")
        form.addRow("میان‌یابی", self.timeline_interpolation)
        button = QPushButton("ثبت فریم کلیدی")
        button.clicked.connect(self.add_timeline_keyframe)
        form.addRow(button)
        self.timeline_scrubber = QSlider(Qt.Orientation.Horizontal)
        self.timeline_scrubber.setRange(0, 120)
        self.timeline_scrubber.valueChanged.connect(self.timeline_frame.setValue)
        form.addRow("تایم‌لاین", self.timeline_scrubber)
        self.timeline_info = QLabel("هنوز فریم کلیدی ثبت نشده است.")
        self.timeline_info.setWordWrap(True)
        form.addRow(self.timeline_info)
        dock.setWidget(panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

    def add_timeline_keyframe(self):
        prop = self.timeline_property.currentData()
        value = self.timeline_value.value()
        if prop == "brow_expression":
            value = "angry" if value > 0.5 else ("sad" if value < -0.5 else "normal")
        self.timeline.set_keyframe("face", prop, self.timeline_frame.value(), value, self.timeline_interpolation.currentData())
        count = sum(len(track.keyframes) for props in self.timeline.tracks.values() for track in props.values())
        self.timeline_info.setText(f"{count} فریم کلیدی ثبت شده است.")
        self.statusBar().showMessage("فریم کلیدی ثبت شد؛ پروژه را ذخیره کنید.")

    @staticmethod
    def _label(text):
        from PySide6.QtWidgets import QLabel
        return QLabel(f"  {text}  ")

    @staticmethod
    def _read_image(path: str | Path):
        data = np.fromfile(str(path), dtype=np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR)

    def _sync_canvas_regions(self):
        regions = [("eye", region) for region in self.eye_regions]
        regions.extend(("brow", region) for region in self.brow_regions)
        if self.mouth_region is not None:
            regions.append(("mouth", self.mouth_region))
        self.canvas.set_regions(regions)

    def _set_image(self, path: str | Path) -> bool:
        image = self._read_image(path)
        if image is None:
            QMessageBox.warning(self, "FaceMotion", "خواندن تصویر ناموفق بود.")
            return False
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            QMessageBox.warning(self, "FaceMotion", "قالب تصویر پشتیبانی نمی‌شود.")
            return False
        self.preview_timer.stop()
        self.image = image
        self.image_path = Path(path).resolve()
        self.eye_regions = []
        self.mouth_region = None
        self.brow_regions = []
        self.timeline = AnimationTimeline()
        self.canvas.set_regions([])
        self.canvas.set_image(pixmap)
        self.statusBar().showMessage(f"تصویر بارگذاری شد: {self.image_path}")
        return True

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "انتخاب تصویر چهره", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if path:
            self._set_image(path)

    def add_region(self, kind, rect):
        if self.image is None:
            return
        x = max(0, int(rect.x()))
        y = max(0, int(rect.y()))
        width = min(int(rect.width()), self.image.shape[1] - x)
        height = min(int(rect.height()), self.image.shape[0] - y)
        if width <= 0 or height <= 0:
            return
        region = (x, y, width, height)
        if kind == "eye":
            self.eye_regions.append(region)
            self.statusBar().showMessage(
                f"محدوده چشم ثبت شد ({len(self.eye_regions)})."
            )
        elif kind == "brow":
            self.brow_regions.append(region)
            self.statusBar().showMessage(f"محدوده ابرو ثبت شد ({len(self.brow_regions)}).")
        else:
            self.mouth_region = region
            self.statusBar().showMessage("محدوده دهان ثبت شد.")
        self._sync_canvas_regions()

    def clear_regions(self):
        if self.image is None:
            return
        self.preview_timer.stop()
        self.eye_regions.clear()
        self.mouth_region = None
        self.brow_regions.clear()
        self.canvas.set_regions([])
        self.canvas.set_image(self._pixmap(self.image))
        self.statusBar().showMessage("همه محدوده‌ها پاک شدند.")

    def save_project(self):
        if self.image is None or self.image_path is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک تصویر باز کنید.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره پروژه FaceMotion", "FaceMotionProject.fmp",
            "FaceMotion Project (*.fmp)"
        )
        if not path:
            return
        if not path.lower().endswith(".fmp"):
            path += ".fmp"
        try:
            write_project(path, self.image_path, self.eye_regions, self.mouth_region, self.timeline.to_dict(), self.brow_regions)
            self.statusBar().showMessage(f"پروژه ذخیره شد: {path}")
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "خطا در ذخیره پروژه", str(exc))

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "بازکردن پروژه FaceMotion", "", "FaceMotion Project (*.fmp *.json)"
        )
        if not path:
            return
        try:
            project = load_project(path)
            image_path = project["image_path"]
            if not image_path.is_file():
                raise FileNotFoundError(f"تصویر اصلی پیدا نشد: {image_path}")
            if not self._set_image(image_path):
                return
            self.eye_regions = project["eye_regions"]
            self.mouth_region = project["mouth_region"]
            self.timeline = AnimationTimeline.from_dict(project.get("timeline", {}))
            self.brow_regions = project.get("brow_regions", [])
            self._sync_canvas_regions()
            self.statusBar().showMessage(f"پروژه باز شد: {path}")
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.critical(self, "خطا در بازکردن پروژه", str(exc))

    def toggle_preview(self):
        if self.image is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک تصویر باز کنید.")
            return
        if self.preview_timer.isActive():
            self.preview_timer.stop()
            self.canvas.set_image(self._pixmap(self.image))
        else:
            self.preview_index = 0
            self.preview_timer.start(max(1, round(1000 / self.fps.value())))

    def preview_step(self):
        if self.image is None:
            self.preview_timer.stop()
            return
        cycle_frames = max(1, self.duration.value() * self.fps.value())
        frame = render_frame(
            self.image, self.eye_regions, self.mouth_region,
            (self.preview_index % cycle_frames) / cycle_frames,
            self.timeline.evaluate(self.preview_index).get("face", {}),
            self.brow_regions,
        )
        self.preview_index += 1
        self.canvas.set_image(self._pixmap(frame))

    @staticmethod
    def _pixmap(frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        return QPixmap.fromImage(
            QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
        )

    def export_video(self):
        if self.image is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک تصویر باز کنید.")
            return
        if not self.eye_regions and self.mouth_region is None and not self.brow_regions:
            QMessageBox.information(
                self, "FaceMotion", "ابتدا محدوده چشم یا دهان را مشخص کنید."
            )
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره ویدئوی WMV", "animation.wmv",
            "Windows Media Video (*.wmv)"
        )
        if not path:
            return
        if not path.lower().endswith(".wmv"):
            path += ".wmv"
        try:
            self.preview_timer.stop()
            self.statusBar().showMessage("در حال ساخت ویدئو...")
            QApplication.processEvents()
            export_wmv(
                self.image, self.eye_regions, self.mouth_region, path,
                duration=float(self.duration.value()), fps=self.fps.value(),
                timeline=self.timeline, brow_regions=self.brow_regions,
            )
            QMessageBox.information(self, "FaceMotion", f"ویدئو ذخیره شد:\n{path}")
            self.statusBar().showMessage("خروجی WMV آماده است.")
        except FileNotFoundError:
            QMessageBox.critical(
                self, "FFmpeg یافت نشد",
                "برای خروجی WMV باید FFmpeg نصب باشد و مسیر آن در PATH قرار گیرد."
            )
        except Exception as exc:
            QMessageBox.critical(self, "خطا در خروجی", str(exc))


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
