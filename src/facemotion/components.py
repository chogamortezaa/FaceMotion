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
        self.animation = {}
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
        anim = self.animation
        if c.kind == "eye":
            blink = max(0.0, min(1.0, float(anim.get("blink", 0.0))))
            h = max(2.0, h * (1.0 - 0.88 * blink))
        if c.kind == "mouth":
            openness = max(0.0, min(1.0, float(anim.get("mouth_open", 1.0))))
            h = max(2.0, h * (0.18 + 0.82 * openness))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink = QColor(c.color)
        painter.setPen(QPen(ink, max(2, h * .055), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.save()
        painter.translate(0, (c.height - h) / 2)
        if c.kind == "eye":
            painter.setBrush(QBrush(QColor("#fffdf8")))
            if c.preset == "round":
                painter.drawEllipse(QRectF(w*.08, h*.08, w*.84, h*.84))
            else:
                p = QPainterPath()
                p.moveTo(w*.04, h*.5); p.quadTo(w*.5, -h*.08, w*.96, h*.5)
                p.quadTo(w*.5, h*1.08, w*.04, h*.5)
                painter.drawPath(p)
            if blink < 0.78:
                iris = QColor("#62a6c8") if c.preset == "anime" else QColor("#79563c")
                painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(iris)
                r = h*(.23 if c.preset == "anime" else .19)
                iris_x = max(-1.0, min(1.0, float(anim.get("iris_x", 0.0))))
                iris_y = max(-1.0, min(1.0, float(anim.get("iris_y", 0.0))))
                cx, cy = w*.5 + iris_x*w*.22, h*.5 + iris_y*h*.18
                painter.drawEllipse(QRectF(cx-r, cy-r, 2*r, 2*r))
                painter.setBrush(QColor("#17191c")); painter.drawEllipse(QRectF(cx-r*.48,cy-r*.48,r*.96,r*.96))
                painter.setBrush(QColor("white")); painter.drawEllipse(QRectF(cx-r*.55,cy-r*.7,r*.35,r*.35))
        elif c.kind == "brow":
            p = QPainterPath()
            expression = anim.get("brow_expression", c.preset)
            if expression == "angry":
                p.moveTo(w*.05,h*.8); p.quadTo(w*.5,h*.05,w*.96,h*.2)
            elif expression == "sad":
                p.moveTo(w*.05,h*.2); p.quadTo(w*.5,h*.95,w*.96,h*.8)
            elif c.preset == "thick":
                p.moveTo(w*.04,h*.65); p.quadTo(w*.5,-h*.15,w*.96,h*.55)
            else:
                p.moveTo(w*.04,h*.65); p.quadTo(w*.5,h*.05,w*.96,h*.65)
            painter.drawPath(p)
        else:
            if "mouth_open" in anim or c.preset in {"open", "laugh"}:
                painter.setPen(QPen(ink, max(1.5, h * .035)))
                painter.setBrush(QColor("#5a1722"))
                painter.drawEllipse(QRectF(w*.10, h*.08, w*.80, h*.84))
                if h > 12:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QColor("#fff4e8"))
                    painter.drawRoundedRect(QRectF(w*.22, h*.10, w*.56, h*.22), h*.07, h*.07)
                if h > 28:
                    painter.setBrush(QColor("#d95d78"))
                    painter.drawEllipse(QRectF(w*.34, h*.60, w*.32, h*.23))
            else:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                p = QPainterPath()
                p.moveTo(w*.08,h*.25); p.quadTo(w*.5,h*.95,w*.92,h*.25)
                painter.drawPath(p)
        painter.restore()
        if self.isSelected():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#35c9a5"), 1.5, Qt.PenStyle.DashLine))
            painter.drawRect(self.boundingRect())
