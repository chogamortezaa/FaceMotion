from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QAction, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QMainWindow, QMessageBox,
    QSpinBox, QToolBar, QDockWidget, QWidget, QFormLayout, QPushButton, QDoubleSpinBox, QSlider, QLabel, QColorDialog,
)

from .canvas import FaceCanvas
from .animation import AnimationTimeline
from .project import load_project, save_project as write_project
from .render import export_wmv, render_frame
from .components import GraphicComponent, PRESETS


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FaceMotion")
        self.resize(1180, 780)
        self.canvas = FaceCanvas()
        self.canvas.region_created.connect(self.add_region)
        self.setCentralWidget(self.canvas)

        self.image: QImage | None = None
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
        self.component_kind = QComboBox()
        self.component_kind.addItem("چشم کارتونی", "eye")
        self.component_kind.addItem("ابروی کارتونی", "brow")
        self.component_kind.addItem("دهان کارتونی", "mouth")
        self.component_kind.currentIndexChanged.connect(self._refresh_presets)
        toolbar.addWidget(self.component_kind)
        self.component_preset = QComboBox()
        toolbar.addWidget(self.component_preset)
        self._refresh_presets()
        add_component = QPushButton("افزودن جزء")
        add_component.clicked.connect(self.add_graphic_component)
        toolbar.addWidget(add_component)
        toolbar.addWidget(self._label("چرخش"))
        self.component_rotation = QDoubleSpinBox()
        self.component_rotation.setRange(-180, 180)
        self.component_rotation.setSuffix("°")
        self.component_rotation.valueChanged.connect(self.rotate_selected_component)
        toolbar.addWidget(self.component_rotation)
        recolor = QPushButton("رنگ جزء")
        recolor.clicked.connect(self.recolor_selected_component)
        toolbar.addWidget(recolor)
        toolbar.addWidget(self._label("عرض"))
        self.component_width = QSpinBox()
        self.component_width.setRange(2, 2000)
        self.component_width.setValue(150)
        toolbar.addWidget(self.component_width)
        toolbar.addWidget(self._label("ارتفاع"))
        self.component_height = QSpinBox()
        self.component_height.setRange(2, 2000)
        self.component_height.setValue(90)
        toolbar.addWidget(self.component_height)
        resize_component = QPushButton("اعمال اندازه")
        resize_component.clicked.connect(self.resize_selected_component)
        toolbar.addWidget(resize_component)
        remove_component = QPushButton("حذف جزء")
        remove_component.clicked.connect(self.delete_selected_component)
        toolbar.addWidget(remove_component)
        front_component = QPushButton("یک لایه جلو")
        front_component.clicked.connect(lambda: self.canvas.move_selected_layer(1))
        toolbar.addWidget(front_component)
        back_component = QPushButton("یک لایه عقب")
        back_component.clicked.connect(lambda: self.canvas.move_selected_layer(-1))
        toolbar.addWidget(back_component)
        self.canvas.scene().selectionChanged.connect(self.sync_component_controls)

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
        self.duration.valueChanged.connect(self.update_timeline_range)
        self.fps.valueChanged.connect(self.update_timeline_range)
        self.update_timeline_range()

        self.statusBar().showMessage(
            "تصویر را باز کنید؛ سپس با ماوس محدوده چشم و دهان را مشخص کنید."
        )

    def _refresh_presets(self):
        if not hasattr(self, "component_preset"):
            return
        labels = {"classic":"کلاسیک","round":"گرد","anime":"انیمه","soft":"ملایم",
                  "thick":"پهن","angry":"عصبانی","sad":"غمگین","smile":"لبخند",
                  "open":"باز","laugh":"خنده"}
        self.component_preset.clear()
        for preset in PRESETS[self.component_kind.currentData()]:
            self.component_preset.addItem(labels[preset], preset)

    def add_graphic_component(self):
        if self.image is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا تصویر پس‌زمینه را باز کنید.")
            return
        kind, preset = self.component_kind.currentData(), self.component_preset.currentData()
        w, h = {"eye":(150,90),"brow":(150,38),"mouth":(120,75)}[kind]
        x, y = max(0,(self.image.width()-w)/2), max(0,(self.image.height()-h)/2)
        self.canvas.add_component(GraphicComponent(kind,preset,x,y,w,h))
        self.statusBar().showMessage("جزء اضافه شد؛ با ماوس آن را جابه‌جا کنید.")

    def rotate_selected_component(self, angle):
        item = self.canvas.selected_component()
        if item is not None:
            item.setRotation(angle)
            item.component.rotation = angle

    def sync_component_controls(self):
        item = self.canvas.selected_component()
        if item is None:
            return
        c = item.component
        self.component_width.blockSignals(True)
        self.component_height.blockSignals(True)
        self.component_rotation.blockSignals(True)
        self.component_width.setValue(round(c.width))
        self.component_height.setValue(round(c.height))
        self.component_rotation.setValue(item.rotation())
        self.component_width.blockSignals(False)
        self.component_height.blockSignals(False)
        self.component_rotation.blockSignals(False)

    def delete_selected_component(self):
        component_id = self.canvas.remove_selected_component()
        if component_id is None:
            return
        self.timeline.tracks.pop(component_id, None)
        self.statusBar().showMessage("جزء انتخاب‌شده و فریم‌های کلیدی آن حذف شدند.")

    def resize_selected_component(self):
        item = self.canvas.selected_component()
        if item is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک جزء گرافیکی را انتخاب کنید.")
            return
        from PySide6.QtCore import QRectF
        item.prepareGeometryChange()
        item.component.width = float(self.component_width.value())
        item.component.height = float(self.component_height.value())
        item.setTransformOriginPoint(item.component.width / 2, item.component.height / 2)
        item.update()

    def recolor_selected_component(self):
        item = self.canvas.selected_component()
        if item is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک جزء گرافیکی را انتخاب کنید.")
            return
        color = QColorDialog.getColor(parent=self, title="انتخاب رنگ جزء")
        if color.isValid():
            item.component.color = color.name()
            item.update()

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
        self.timeline_property.addItem("موقعیت افقی جزء انتخاب‌شده", "component_x")
        self.timeline_property.addItem("موقعیت عمودی جزء انتخاب‌شده", "component_y")
        self.timeline_property.addItem("عرض جزء انتخاب‌شده", "component_width")
        self.timeline_property.addItem("ارتفاع جزء انتخاب‌شده", "component_height")
        self.timeline_property.addItem("چرخش جزء انتخاب‌شده", "component_rotation")
        self.timeline_property.addItem("پلک‌زدن چشم کارتونی", "component_blink")
        self.timeline_property.addItem("حرکت افقی مردمک کارتونی", "component_iris_x")
        self.timeline_property.addItem("حرکت عمودی مردمک کارتونی", "component_iris_y")
        self.timeline_property.addItem("بازشدن دهان کارتونی", "component_mouth_open")
        self.timeline_property.addItem("حالت ابروی کارتونی", "component_brow_expression")
        form.addRow("ویژگی", self.timeline_property)
        self.timeline_value = QDoubleSpinBox()
        self.timeline_value.setRange(-2000.0, 2000.0)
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
        self.timeline_frame.valueChanged.connect(self.timeline_scrubber.setValue)
        form.addRow("تایم‌لاین", self.timeline_scrubber)
        preview_frame = QPushButton("نمایش فریم انتخاب‌شده")
        preview_frame.clicked.connect(self.show_timeline_frame)
        form.addRow(preview_frame)
        restore_canvas = QPushButton("بازگشت به ویرایش")
        restore_canvas.clicked.connect(self.restore_editing_canvas)
        form.addRow(restore_canvas)
        self.timeline_info = QLabel("هنوز فریم کلیدی ثبت نشده است.")
        self.timeline_info.setWordWrap(True)
        form.addRow(self.timeline_info)
        dock.setWidget(panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

    def update_timeline_range(self):
        if not hasattr(self, "timeline_scrubber"):
            return
        maximum = max(0, self.duration.value() * self.fps.value() - 1)
        self.timeline_frame.setRange(0, maximum)
        self.timeline_scrubber.setRange(0, maximum)

    def show_timeline_frame(self):
        if self.image is None:
            return
        self.preview_timer.stop()
        frame_number = self.timeline_frame.value()
        cycle_frames = max(1, self.duration.value() * self.fps.value())
        frame = render_frame(
            self.image, self.eye_regions, self.mouth_region,
            (frame_number % cycle_frames) / cycle_frames,
            self.timeline.evaluate(frame_number), self.brow_regions,
            self.canvas.get_components(),
        )
        self.canvas.set_preview_image(self._pixmap(frame), True)
        self.statusBar().showMessage(f"پیش‌نمایش فریم {frame_number}")

    def restore_editing_canvas(self):
        self.preview_timer.stop()
        if self.image is not None:
            self.canvas.set_preview_image(self._pixmap(self.image), False)
            self.statusBar().showMessage("حالت ویرایش آماده است.")

    def add_timeline_keyframe(self):
        prop = self.timeline_property.currentData()
        value = self.timeline_value.value()
        frame_number = self.timeline_frame.value()
        transform_props = {
            "component_x": "x", "component_y": "y",
            "component_width": "width", "component_height": "height",
            "component_rotation": "rotation",
        }
        if prop.startswith("component_"):
            item = self.canvas.selected_component()
            if item is None:
                QMessageBox.information(self, "FaceMotion", "برای ثبت فریم جزء، ابتدا چشم، ابرو یا دهان کارتونی را انتخاب کنید.")
                return
            component_prop = prop.removeprefix("component_")
            # For transforms, record the actual on-canvas state. Move with the mouse
            # or use the size/rotation controls, then press the keyframe button.
            if prop in transform_props:
                component = item.component
                current = {
                    "x": item.pos().x(), "y": item.pos().y(),
                    "width": component.width, "height": component.height,
                    "rotation": item.rotation(),
                }
                value = current[transform_props[prop]]
                self.timeline_value.setValue(float(value))
            elif prop == "component_brow_expression":
                value = "angry" if value > 0.5 else ("sad" if value < -0.5 else "normal")
            self.timeline.set_keyframe(item.component.id, component_prop, frame_number, value, self.timeline_interpolation.currentData())
        else:
            if prop == "brow_expression":
                value = "angry" if value > 0.5 else ("sad" if value < -0.5 else "normal")
            self.timeline.set_keyframe("face", prop, frame_number, value, self.timeline_interpolation.currentData())
        count = sum(len(track.keyframes) for props in self.timeline.tracks.values() for track in props.values())
        details = []
        for component_id, properties in self.timeline.tracks.items():
            for property_name, track in properties.items():
                details.append(f"{component_id[:6]} / {property_name}: {len(track.keyframes)}")
        self.timeline_info.setText(
            f"{count} فریم کلیدی ثبت شده است.\n" + "\n".join(details[-8:])
        )
        self.show_timeline_frame()
        self.statusBar().showMessage(f"فریم {frame_number} برای {prop} ثبت شد؛ برای حرکت، جزء را در فریم دیگری تغییر دهید و دوباره ثبت کنید.")

    @staticmethod
    def _label(text):
        from PySide6.QtWidgets import QLabel
        return QLabel(f"  {text}  ")

    @staticmethod
    def _read_image(path: str | Path):
        return QImage(str(path))

    def _sync_canvas_regions(self):
        regions = [("eye", region) for region in self.eye_regions]
        regions.extend(("brow", region) for region in self.brow_regions)
        if self.mouth_region is not None:
            regions.append(("mouth", self.mouth_region))
        self.canvas.set_regions(regions)

    def _set_image(self, path: str | Path) -> bool:
        image = self._read_image(path)
        if image.isNull():
            QMessageBox.warning(self, "FaceMotion", "خواندن تصویر ناموفق بود.")
            return False
        pixmap = QPixmap.fromImage(image)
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
        width = min(int(rect.width()), self.image.width() - x)
        height = min(int(rect.height()), self.image.height() - y)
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
        self.statusBar().showMessage("همه محدوده‌های دستی پاک شدند؛ اجزای کارتونی حفظ شدند.")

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
            write_project(path, self.image_path, self.eye_regions, self.mouth_region, self.timeline.to_dict(), self.brow_regions, self.canvas.get_components())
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
            self.canvas.set_components([GraphicComponent.from_dict(item) for item in project.get("components", [])])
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
            self.canvas.set_preview_image(self._pixmap(self.image), False)
        else:
            self.preview_index = 0
            self.preview_timer.start(max(1, round(1000 / self.fps.value())))

    def preview_step(self):
        if self.image is None:
            self.preview_timer.stop()
            return
        cycle_frames = max(1, self.duration.value() * self.fps.value())
        values = self.timeline.evaluate(self.preview_index)
        frame = render_frame(
            self.image, self.eye_regions, self.mouth_region,
            (self.preview_index % cycle_frames) / cycle_frames,
            values, self.brow_regions, self.canvas.get_components(),
        )
        self.preview_index += 1
        self.canvas.set_preview_image(self._pixmap(frame), True)

    @staticmethod
    def _pixmap(frame):
        return QPixmap.fromImage(frame)

    def export_video(self):
        if self.image is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک تصویر باز کنید.")
            return
        if not self.eye_regions and self.mouth_region is None and not self.brow_regions and not self.canvas.get_components():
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
            self.canvas.set_preview_image(self._pixmap(self.image), False)
            self.statusBar().showMessage("در حال ساخت ویدئو...")
            QApplication.processEvents()
            export_wmv(
                self.image, self.eye_regions, self.mouth_region, path,
                duration=float(self.duration.value()), fps=self.fps.value(),
                timeline=self.timeline, brow_regions=self.brow_regions,
                components=self.canvas.get_components(),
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
