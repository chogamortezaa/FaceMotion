from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF
from PySide6.QtGui import QImage, QPainter, QPixmap
from PySide6.QtWidgets import QGraphicsPixmapItem, QGraphicsScene

from .components import ComponentItem, GraphicComponent


def compose_image(background: QImage, components: list[dict] | list[GraphicComponent]) -> QImage:
    """Compose vector face parts over an unchanged copy of the static background."""
    if background.isNull():
        raise ValueError("تصویر پس‌زمینه خالی است.")
    output = background.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied).copy()
    scene = QGraphicsScene()
    scene.setSceneRect(QRectF(0, 0, output.width(), output.height()))
    backdrop = QGraphicsPixmapItem(QPixmap.fromImage(output))
    backdrop.setZValue(-100)
    scene.addItem(backdrop)
    for entry in components:
        component = entry if isinstance(entry, GraphicComponent) else GraphicComponent.from_dict(entry)
        scene.addItem(ComponentItem(component))
    painter = QPainter(output)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    scene.render(painter, QRectF(0, 0, output.width(), output.height()),
                 QRectF(0, 0, output.width(), output.height()))
    painter.end()
    return output


def save_image(background: QImage, components: list[dict] | list[GraphicComponent],
               path: str | Path, quality: int = 95) -> None:
    target = Path(path)
    image = compose_image(background, components)
    if not image.save(str(target), quality=quality):
        raise OSError(f"ذخیره تصویر ناموفق بود: {target}")
