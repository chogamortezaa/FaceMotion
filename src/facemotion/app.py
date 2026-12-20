from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QMainWindow, QMessageBox,
    QSpinBox, QToolBar, QDockWidget, QWidget, QFormLayout, QPushButton,
    QDoubleSpinBox, QLabel, QColorDialog, QVBoxLayout,
)

from .canvas import FaceCanvas
from .project import load_project, save_project as write_project
from .components import GraphicComponent, PRESETS, PRESET_LABELS
from .render import save_image


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FaceMotion")
        self.resize(1240, 820)
        self.canvas = FaceCanvas()
        self.setCentralWidget(self.canvas)
        self.image: QImage | None = None
        self.image_path: Path | None = None

        toolbar = QToolBar("Project")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        for label, callback in (
            ("باز کردن پس‌زمینه", self.open_image),
            ("باز کردن پروژه", self.open_project),
            ("ذخیره پروژه", self.save_project),
            ("خروجی عکس", self.export_image),
        ):
            action = QAction(label, self)
            action.triggered.connect(lambda checked=False, fn=callback: fn())
            toolbar.addAction(action)

        self.paint_action = QAction("قلم نقاشی", self)
        self.paint_action.setCheckable(True)
        self.paint_action.toggled.connect(lambda enabled: self.canvas.set_paint_options(enabled=enabled))
        toolbar.addAction(self.paint_action)
        self.paint_color = "#e53935"
        color_button = QPushButton("رنگ قلم")
        color_button.clicked.connect(self.choose_paint_color)
        toolbar.addWidget(color_button)
        self.paint_size = QSpinBox()
        self.paint_size.setRange(1, 60)
        self.paint_size.setValue(5)
        self.paint_size.setToolTip("ضخامت قلم")
        self.paint_size.valueChanged.connect(lambda value: self.canvas.set_paint_options(width=value))
        toolbar.addWidget(self.paint_size)
        palette_colors = ["#171717", "#ffffff", "#e53935", "#ff9800", "#fdd835", "#43a047", "#00acc1", "#1e88e5", "#8e24aa", "#ec407a", "#8d6e63"]
        for shade in palette_colors:
            swatch = QPushButton(" ")
            swatch.setFixedSize(22, 22)
            swatch.setToolTip(shade)
            swatch.setStyleSheet(f"background:{shade}; border:1px solid #888; border-radius:11px;")
            swatch.clicked.connect(lambda checked=False, value=shade: self.set_paint_color(value))
            toolbar.addWidget(swatch)

        self._build_library_panel()
        self.canvas.scene().selectionChanged.connect(self.sync_component_controls)
        self.statusBar().showMessage(
            "پس‌زمینه را باز کنید؛ از کتابخانه چشم، ابرو یا دهان اضافه کنید و با کشیدن ماوس جابه‌جا کنید."
        )

    def set_paint_color(self, color):
        self.paint_color = color
        self.canvas.set_paint_options(color=color)
        self.statusBar().showMessage(f"رنگ قلم: {color}")

    def choose_paint_color(self):
        color = QColorDialog.getColor(parent=self, title="انتخاب رنگ قلم")
        if color.isValid():
            self.set_paint_color(color.name())

    def _build_library_panel(self):
        dock = QDockWidget("کتابخانه اجزای چهره", self)
        panel = QWidget()
        layout = QVBoxLayout(panel)
        form = QFormLayout()

        self.component_kind = QComboBox()
        self.component_kind.addItem("چشم (۲۰ مدل)", "eye")
        self.component_kind.addItem("ابرو (۲۰ مدل)", "brow")
        self.component_kind.addItem("دهان (۲۰ مدل)", "mouth")
        self.component_kind.currentIndexChanged.connect(self._refresh_presets)
        form.addRow("نوع جزء", self.component_kind)

        self.component_preset = QComboBox()
        form.addRow("مدل", self.component_preset)
        layout.addLayout(form)
        self._refresh_presets()

        add = QPushButton("افزودن به تصویر")
        add.clicked.connect(self.add_graphic_component)
        layout.addWidget(add)

        hint = QLabel("جابجایی: جزء را با کلیک چپ بگیرید و روی تصویر بکشید. برای انتخاب، روی جزء کلیک کنید.")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addWidget(QLabel("تنظیم جزء انتخاب‌شده"))

        controls = QFormLayout()
        self.component_width = QSpinBox()
        self.component_width.setRange(2, 3000)
        self.component_width.setValue(150)
        controls.addRow("عرض", self.component_width)
        self.component_height = QSpinBox()
        self.component_height.setRange(2, 3000)
        self.component_height.setValue(90)
        controls.addRow("ارتفاع", self.component_height)
        self.component_rotation = QDoubleSpinBox()
        self.component_rotation.setRange(-180, 180)
        self.component_rotation.setSuffix("°")
        controls.addRow("چرخش", self.component_rotation)
        layout.addLayout(controls)

        resize = QPushButton("اعمال اندازه")
        resize.clicked.connect(self.resize_selected_component)
        layout.addWidget(resize)
        self.component_rotation.valueChanged.connect(self.rotate_selected_component)
        color = QPushButton("تغییر رنگ")
        color.clicked.connect(self.recolor_selected_component)
        layout.addWidget(color)

        front = QPushButton("انتقال یک لایه به جلو")
        front.clicked.connect(lambda: self.canvas.move_selected_layer(1))
        layout.addWidget(front)
        back = QPushButton("انتقال یک لایه به عقب")
        back.clicked.connect(lambda: self.canvas.move_selected_layer(-1))
        layout.addWidget(back)
        delete = QPushButton("حذف جزء انتخاب‌شده")
        delete.clicked.connect(self.delete_selected_component)
        layout.addWidget(delete)
        layout.addStretch(1)
        dock.setWidget(panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

    def _refresh_presets(self):
        if not hasattr(self, "component_preset"):
            return
        kind = self.component_kind.currentData()
        self.component_preset.clear()
        for preset in PRESETS[kind]:
            self.component_preset.addItem(PRESET_LABELS[kind][preset], preset)

    def add_graphic_component(self):
        if self.image is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا تصویر پس‌زمینه را باز کنید.")
            return
        kind, preset = self.component_kind.currentData(), self.component_preset.currentData()
        width, height = {"eye": (160, 92), "brow": (155, 42), "mouth": (135, 76)}[kind]
        x = max(0, (self.image.width() - width) / 2)
        y = max(0, (self.image.height() - height) / 2)
        self.canvas.add_component(GraphicComponent(kind, preset, x, y, width, height))
        self.statusBar().showMessage("جزء اضافه شد؛ آن را با ماوس روی محل دلخواه بکشید.")

    def rotate_selected_component(self, angle):
        item = self.canvas.selected_component()
        if item is not None:
            item.setRotation(angle)
            item.component.rotation = angle

    def sync_component_controls(self):
        item = self.canvas.selected_component()
        if item is None:
            return
        component = item.component
        for control in (self.component_width, self.component_height, self.component_rotation):
            control.blockSignals(True)
        self.component_width.setValue(round(component.width))
        self.component_height.setValue(round(component.height))
        self.component_rotation.setValue(item.rotation())
        for control in (self.component_width, self.component_height, self.component_rotation):
            control.blockSignals(False)

    def resize_selected_component(self):
        item = self.canvas.selected_component()
        if item is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک جزء را روی تصویر انتخاب کنید.")
            return
        item.prepareGeometryChange()
        item.component.width = float(self.component_width.value())
        item.component.height = float(self.component_height.value())
        item.setTransformOriginPoint(item.component.width / 2, item.component.height / 2)
        item.update()

    def recolor_selected_component(self):
        item = self.canvas.selected_component()
        if item is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک جزء را روی تصویر انتخاب کنید.")
            return
        color = QColorDialog.getColor(parent=self, title="انتخاب رنگ جزء")
        if color.isValid():
            item.component.color = color.name()
            item.update()

    def delete_selected_component(self):
        if self.canvas.remove_selected_component() is not None:
            self.statusBar().showMessage("جزء انتخاب‌شده حذف شد.")

    @staticmethod
    def _read_image(path: str | Path):
        return QImage(str(path))

    def _set_image(self, path: str | Path) -> bool:
        image = self._read_image(path)
        if image.isNull():
            QMessageBox.warning(self, "FaceMotion", "خواندن تصویر ناموفق بود.")
            return False
        pixmap = QPixmap.fromImage(image)
        if pixmap.isNull():
            QMessageBox.warning(self, "FaceMotion", "قالب تصویر پشتیبانی نمی‌شود.")
            return False
        self.image = image
        self.image_path = Path(path).resolve()
        self.canvas.set_image(pixmap)
        self.statusBar().showMessage(f"پس‌زمینه بارگذاری شد: {self.image_path}")
        return True

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "انتخاب تصویر پس‌زمینه", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if path:
            self._set_image(path)

    def save_project(self):
        if self.image is None or self.image_path is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا یک تصویر پس‌زمینه باز کنید.")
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
            write_project(path, self.image_path, [], None, {}, [], self.canvas.get_components(), self.canvas.get_paint_strokes())
            self.statusBar().showMessage(f"پروژه ذخیره شد: {path}")
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "خطا در ذخیره پروژه", str(exc))


    def export_image(self):
        if self.image is None:
            QMessageBox.information(self, "FaceMotion", "ابتدا تصویر پس‌زمینه را باز کنید.")
            return
        path, selected_filter = QFileDialog.getSaveFileName(
            self, "ذخیره تصویر نهایی", "FaceMotion.png",
            "PNG Image (*.png);;JPEG Image (*.jpg *.jpeg)"
        )
        if not path:
            return
        suffix = Path(path).suffix.lower()
        if suffix not in {".png", ".jpg", ".jpeg"}:
            suffix = ".jpg" if "JPEG" in selected_filter else ".png"
            path += suffix
        try:
            save_image(self.image, self.canvas.get_components(), path, paint_strokes=self.canvas.get_paint_strokes())
            self.statusBar().showMessage(f"تصویر نهایی ذخیره شد: {path}")
            QMessageBox.information(self, "FaceMotion", f"تصویر با موفقیت ذخیره شد:\n{path}")
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.critical(self, "خطا در ذخیره تصویر", str(exc))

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
                raise FileNotFoundError(f"تصویر پس‌زمینه پیدا نشد: {image_path}")
            if not self._set_image(image_path):
                return
            self.canvas.set_components([
                GraphicComponent.from_dict(item) for item in project.get("components", [])
            ])
            self.statusBar().showMessage(f"پروژه باز شد: {path}")
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.critical(self, "خطا در بازکردن پروژه", str(exc))


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
