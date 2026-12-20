from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter, QPixmap, QPainterPath, QPen, QColor
from PySide6.QtWidgets import QGraphicsPixmapItem, QGraphicsScene, QGraphicsPathItem

from .components import ComponentItem, GraphicComponent


def compose_image(background: QImage, components: list[dict] | list[GraphicComponent], paint_strokes: list[dict] | None = None) -> QImage:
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
    for stroke in paint_strokes or []:
        points = stroke.get("points", [])
        if not points:
            continue
        path = QPainterPath()
        path.moveTo(float(points[0][0]), float(points[0][1]))
        for x, y in points[1:]:
            path.lineTo(float(x), float(y))
        item = QGraphicsPathItem(path)
        item.setPen(QPen(QColor(stroke.get("color", "#e53935")), max(1, int(stroke.get("width", 5))), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        item.setZValue(10000 + len(points))
        scene.addItem(item)
    painter = QPainter(output)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    scene.render(painter, QRectF(0, 0, output.width(), output.height()),
                 QRectF(0, 0, output.width(), output.height()))
    painter.end()
    return output


def save_image(background: QImage, components: list[dict] | list[GraphicComponent],
               path: str | Path, quality: int = 95, paint_strokes: list[dict] | None = None) -> None:
    target = Path(path)
    image = compose_image(background, components, paint_strokes)
    if not image.save(str(target), quality=quality):
        raise OSError(f"ذخیره تصویر ناموفق بود: {target}")
