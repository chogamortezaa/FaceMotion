from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QRectF
from .components import GraphicComponent, ComponentItem


class FaceCanvas(QGraphicsView):
    """Static background with directly draggable graphic facial parts."""
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.pixmap_item = QGraphicsPixmapItem()
        self.scene().addItem(self.pixmap_item)
        self.component_items = []
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setRenderHints(self.renderHints())
        self.setStyleSheet("background:#20242b;border:0;")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_image(self, pixmap: QPixmap):
        self.scene().clear()
        self.component_items = []
        self.pixmap_item = QGraphicsPixmapItem(pixmap)
        self.pixmap_item.setZValue(-100)
        self.scene().addItem(self.pixmap_item)
        self.setSceneRect(QRectF(pixmap.rect()))
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def add_component(self, component):
        item = ComponentItem(component)
        item.setZValue(5 + len(self.component_items))
        self.scene().addItem(item)
        self.component_items.append(item)
        item.setSelected(True)
        return item

    def set_components(self, components):
        for item in self.component_items:
            if item.scene() is self.scene():
                self.scene().removeItem(item)
        self.component_items = []
        for component in components:
            self.add_component(component)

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
        if not self.sceneRect().isEmpty():
            self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
