from __future__ import annotations

from dataclasses import asdict, dataclass
from uuid import uuid4

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QBrush
from PySide6.QtWidgets import QGraphicsItem

KINDS = {"eye", "brow", "mouth"}
PRESETS = {
    "eye": ("classic", "round", "anime"),
    "brow": ("soft", "thick", "angry", "sad"),
    "mouth": ("smile", "open", "laugh"),
}

@dataclass
class GraphicComponent:
    kind: str
    preset: str
    x: float
    y: float
    width: float
    height: float
    rotation: float = 0.0
    color: str = "#292323"
    id: str = ""

    def __post_init__(self):
        if self.kind not in KINDS or self.preset not in PRESETS[self.kind]:
            raise ValueError("نوع یا الگوی جزء گرافیکی معتبر نیست.")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("ابعاد جزء باید مثبت باشند.")
        QColor(self.color)
        if not QColor(self.color).isValid():
            raise ValueError("رنگ جزء معتبر نیست.")
        if not self.id:
            self.id = uuid4().hex[:12]

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("ساختار جزء گرافیکی معتبر نیست.")
        return cls(kind=str(data["kind"]), preset=str(data["preset"]),
                   x=float(data["x"]), y=float(data["y"]),
                   width=float(data["width"]), height=float(data["height"]),
                   rotation=float(data.get("rotation", 0)),
                   color=str(data.get("color", "#292323")), id=str(data.get("id", "")))


class ComponentItem(QGraphicsItem):
    """Editable vector face part; position and rotation are scene transforms."""
    def __init__(self, component: GraphicComponent):
        super().__init__()
        self.component = component
        self.setPos(component.x, component.y)
        self.setRotation(component.rotation)
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
                      QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
                      QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setTransformOriginPoint(component.width / 2, component.height / 2)

    def boundingRect(self):
        return QRectF(0, 0, self.component.width, self.component.height)

    def paint(self, painter, option, widget=None):
        c = self.component
        w, h = c.width, c.height
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink = QColor(c.color)
        painter.setPen(QPen(ink, max(2, h * .055), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if c.kind == "eye":
            painter.setBrush(QBrush(QColor("#fffdf8")))
            if c.preset == "round":
                painter.drawEllipse(QRectF(w*.08, h*.08, w*.84, h*.84))
            else:
                p = QPainterPath()
                p.moveTo(w*.04, h*.5); p.quadTo(w*.5, -h*.08, w*.96, h*.5)
                p.quadTo(w*.5, h*1.08, w*.04, h*.5)
                painter.drawPath(p)
            iris = QColor("#62a6c8") if c.preset == "anime" else QColor("#79563c")
            painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(iris)
            r = h*(.23 if c.preset == "anime" else .19)
            painter.drawEllipse(QRectF(w*.5-r, h*.5-r, 2*r, 2*r))
            painter.setBrush(QColor("#17191c")); painter.drawEllipse(QRectF(w*.5-r*.48,h*.5-r*.48,r*.96,r*.96))
            painter.setBrush(QColor("white")); painter.drawEllipse(QRectF(w*.5-r*.55,h*.5-r*.7,r*.35,r*.35))
        elif c.kind == "brow":
            p = QPainterPath()
            if c.preset == "angry":
                p.moveTo(w*.05,h*.8); p.quadTo(w*.5,h*.05,w*.96,h*.2)
            elif c.preset == "sad":
                p.moveTo(w*.05,h*.2); p.quadTo(w*.5,h*.95,w*.96,h*.8)
            elif c.preset == "thick":
                p.moveTo(w*.04,h*.65); p.quadTo(w*.5,-h*.15,w*.96,h*.55)
            else:
                p.moveTo(w*.04,h*.65); p.quadTo(w*.5,h*.05,w*.96,h*.65)
            painter.drawPath(p)
        else:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            p = QPainterPath()
            if c.preset == "smile":
                p.moveTo(w*.08,h*.25); p.quadTo(w*.5,h*.95,w*.92,h*.25)
            elif c.preset == "laugh":
                painter.setBrush(QColor("#5a1722"))
                painter.drawEllipse(QRectF(w*.08,h*.08,w*.84,h*.84))
                painter.setBrush(QColor("#fff4e8"))
                painter.drawRoundedRect(QRectF(w*.2,h*.12,w*.6,h*.25),h*.08,h*.08)
            else:
                painter.setBrush(QColor("#5a1722"))
                painter.drawEllipse(QRectF(w*.12,h*.08,w*.76,h*.84))
            if c.preset == "smile":
                painter.drawPath(p)
        if self.isSelected():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#35c9a5"), 1.5, Qt.PenStyle.DashLine))
            painter.drawRect(self.boundingRect())
