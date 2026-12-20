from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QGraphicsRectItem
from PySide6.QtGui import QPixmap, QPen, QBrush, QColor
from PySide6.QtCore import Qt, QRectF, Signal
from .components import GraphicComponent, ComponentItem


class FaceCanvas(QGraphicsView):
    region_created = Signal(str, object)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.pixmap_item = QGraphicsPixmapItem()
        self.scene().addItem(self.pixmap_item)
        self.mode = "eye"
        self.origin = None
        self.rubber = None
        self.regions = []
        self.overlay_items = []
        self.component_items = []
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setStyleSheet("background:#20242b;border:0;")

    def set_image(self, pixmap: QPixmap):
        self.scene().clear()
        self.overlay_items = []
        self.component_items = []
        self.pixmap_item = QGraphicsPixmapItem(pixmap)
        self.scene().addItem(self.pixmap_item)
        self.setSceneRect(QRectF(pixmap.rect()))
        self._draw_regions()
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def set_preview_image(self, pixmap: QPixmap, preview: bool):
        self.pixmap_item.setPixmap(pixmap)
        for item in self.component_items:
            item.setVisible(not preview)
        self.viewport().update()

    def set_regions(self, regions):
        for item in self.overlay_items:
            if item.scene() is self.scene(): self.scene().removeItem(item)
        self.overlay_items = []
        self.regions = list(regions)
        self._draw_regions()

    def _draw_regions(self):
        for kind, (x, y, width, height) in self.regions:
            color = QColor("#35c9a5" if kind == "eye" else ("#b58cff" if kind == "brow" else "#ffb454"))
            item = QGraphicsRectItem(QRectF(x, y, width, height))
            item.setPen(QPen(color, 2))
            item.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 35)))
            item.setZValue(1); self.scene().addItem(item); self.overlay_items.append(item)

    def add_component(self, component):
        item = ComponentItem(component)
        item.setZValue(5 + len(self.component_items))
        self.scene().addItem(item)
        self.component_items.append(item)
        item.setSelected(True)
        return item

    def set_components(self, components):
        for item in self.component_items:
            if item.scene() is self.scene(): self.scene().removeItem(item)
        self.component_items = []
        for component in components: self.add_component(component)

    def get_components(self):
        result = []
        for item in sorted(self.component_items, key=lambda part: part.zValue()):
            c = item.component
            c.x, c.y = item.pos().x(), item.pos().y()
            c.rotation = item.rotation()
            result.append(c.to_dict())
        return result

    def selected_component(self):
        return next((i for i in self.component_items if i.isSelected()), None)

    def remove_selected_component(self):
        item = self.selected_component()
        if item is None:
            return None
        component_id = item.component.id
        self.scene().removeItem(item)
        self.component_items.remove(item)
        return component_id

    def move_selected_layer(self, direction: int):
        item = self.selected_component()
        if item is None or direction not in {-1, 1}:
            return
        ordered = sorted(self.component_items, key=lambda part: part.zValue())
        index = ordered.index(item)
        target = max(0, min(len(ordered) - 1, index + direction))
        if target == index:
            return
        ordered.pop(index)
        ordered.insert(target, item)
        for depth, part in enumerate(ordered, start=5):
            part.setZValue(depth)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self.sceneRect().isEmpty(): self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self.pixmap_item.pixmap().isNull():
            scene_pos = self.mapToScene(event.position().toPoint())
            if self.itemAt(event.position().toPoint()) is not None and self.itemAt(event.position().toPoint()) is not self.pixmap_item:
                super().mousePressEvent(event); return
            self.origin = scene_pos
            self.rubber = QGraphicsRectItem()
            color = QColor("#35c9a5" if self.mode == "eye" else ("#b58cff" if self.mode == "brow" else "#ffb454"))
            self.rubber.setPen(QPen(color, 2, Qt.PenStyle.DashLine))
            self.rubber.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 35)))
            self.rubber.setZValue(2); self.scene().addItem(self.rubber)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.origin is not None and self.rubber is not None:
            self.rubber.setRect(QRectF(self.origin, self.mapToScene(event.position().toPoint())).normalized())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.origin is not None and self.rubber is not None:
            rect = self.rubber.rect().intersected(self.pixmap_item.boundingRect())
            if rect.width() >= 4 and rect.height() >= 4: self.region_created.emit(self.mode, rect)
            self.scene().removeItem(self.rubber)
        self.origin = None; self.rubber = None
        super().mouseReleaseEvent(event)
