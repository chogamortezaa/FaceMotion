from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QGraphicsRectItem
from PySide6.QtGui import QPixmap, QPen, QBrush, QColor
from PySide6.QtCore import Qt, QRectF, Signal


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
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setStyleSheet("background:#20242b;border:0;")

    def set_image(self, pixmap: QPixmap):
        self.scene().clear()
        self.pixmap_item = QGraphicsPixmapItem(pixmap)
        self.scene().addItem(self.pixmap_item)
        self.setSceneRect(QRectF(pixmap.rect()))
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self.sceneRect().isEmpty():
            self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self.pixmap_item.pixmap().isNull():
            self.origin = self.mapToScene(event.position().toPoint())
            self.rubber = QGraphicsRectItem()
            color = QColor("#35c9a5" if self.mode == "eye" else "#ffb454")
            self.rubber.setPen(QPen(color, 2, Qt.PenStyle.DashLine))
            self.rubber.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 35)))
            self.scene().addItem(self.rubber)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.origin is not None and self.rubber is not None:
            current = self.mapToScene(event.position().toPoint())
            self.rubber.setRect(QRectF(self.origin, current).normalized())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.origin is not None and self.rubber is not None:
            rect = self.rubber.rect().intersected(self.pixmap_item.boundingRect())
            if rect.width() >= 4 and rect.height() >= 4:
                self.region_created.emit(self.mode, rect)
            self.scene().removeItem(self.rubber)
        self.origin = None
        self.rubber = None
        super().mouseReleaseEvent(event)
