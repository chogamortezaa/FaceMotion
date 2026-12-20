from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QGraphicsPathItem
from PySide6.QtGui import QPixmap, QPainterPath, QPen, QColor
from PySide6.QtCore import Qt, QRectF, QPointF
from .components import GraphicComponent, ComponentItem


class FaceCanvas(QGraphicsView):
    """Static background, draggable parts, and optional freehand paint layer."""
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.pixmap_item = QGraphicsPixmapItem()
        self.scene().addItem(self.pixmap_item)
        self.component_items = []
        self.paint_strokes = []
        self.paint_mode = False
        self.paint_color = "#e53935"
        self.paint_width = 5
        self._active_path = None
        self._active_item = None
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setRenderHints(self.renderHints())
        self.setStyleSheet("background:#20242b;border:0;")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_image(self, pixmap: QPixmap):
        self.scene().clear()
        self.component_items = []
        self.paint_strokes = []
        self._active_path = self._active_item = None
        self.pixmap_item = QGraphicsPixmapItem(pixmap)
        self.pixmap_item.setZValue(-100)
        self.scene().addItem(self.pixmap_item)
        self.setSceneRect(QRectF(pixmap.rect()))
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def set_paint_options(self, enabled=None, color=None, width=None):
        if enabled is not None:
            self.paint_mode = bool(enabled)
        if color is not None:
            self.paint_color = QColor(color).name()
        if width is not None:
            self.paint_width = max(1, int(width))
        self.setCursor(Qt.CursorShape.CrossCursor if self.paint_mode else Qt.CursorShape.ArrowCursor)

    def mousePressEvent(self, event):
        if self.paint_mode and event.button() == Qt.MouseButton.LeftButton and not self.sceneRect().isEmpty():
            point = self.mapToScene(event.position().toPoint())
            if not self.sceneRect().contains(point):
                return
            self._active_path = QPainterPath(point)
            self._active_item = QGraphicsPathItem(self._active_path)
            self._active_item.setPen(QPen(QColor(self.paint_color), self.paint_width,
                                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                          Qt.PenJoinStyle.RoundJoin))
            self._active_item.setZValue(10000 + len(self.paint_strokes))
            self.scene().addItem(self._active_item)
            self.paint_strokes.append({"points":[[point.x(),point.y()]],
                                       "color":self.paint_color,"width":self.paint_width})
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.paint_mode and self._active_path is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            point = self.mapToScene(event.position().toPoint())
            self._active_path.lineTo(point)
            self._active_item.setPath(self._active_path)
            self.paint_strokes[-1]["points"].append([point.x(),point.y()])
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.paint_mode and event.button() == Qt.MouseButton.LeftButton and self._active_path is not None:
            self._active_path = self._active_item = None
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def set_paint_strokes(self, strokes):
        for item in self.scene().items():
            if isinstance(item, QGraphicsPathItem) and item.zValue() >= 10000:
                self.scene().removeItem(item)
        self.paint_strokes = []
        for stroke in strokes or []:
            points = stroke.get("points", [])
            if not points:
                continue
            path = QPainterPath(QPointF(float(points[0][0]), float(points[0][1])))
            for x, y in points[1:]:
                path.lineTo(float(x), float(y))
            color, width = QColor(stroke.get("color", "#e53935")), max(1, int(stroke.get("width", 5)))
            item = QGraphicsPathItem(path)
            item.setPen(QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            item.setZValue(10000 + len(self.paint_strokes))
            self.scene().addItem(item)
            self.paint_strokes.append({"points":[[float(x),float(y)] for x,y in points],
                                       "color":color.name(),"width":width})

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

    def get_paint_strokes(self):
        return list(self.paint_strokes)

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
