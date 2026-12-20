from __future__ import annotations

from dataclasses import asdict, dataclass
from uuid import uuid4

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QBrush, QLinearGradient, QRadialGradient
from PySide6.QtWidgets import QGraphicsItem

KINDS = {"eye", "brow", "mouth"}
PRESETS = {
    "eye": tuple(f"eye_{i:02d}" for i in range(1, 21)),
    "brow": tuple(f"brow_{i:02d}" for i in range(1, 21)),
    "mouth": tuple(f"mouth_{i:02d}" for i in range(1, 21)),
}
LEGACY_PRESETS = {"eye": {"classic": 1, "round": 2, "anime": 3}, "brow": {"soft": 1, "thick": 2, "angry": 3, "sad": 4}, "mouth": {"smile": 1, "open": 2, "laugh": 3}}
PRESET_LABELS = {
    kind: {f"{kind}_{i:02d}": f"{label} {i:02d}" for i in range(1, 21)}
    for kind, label in (("eye", "چشم"), ("brow", "ابرو"), ("mouth", "دهان"))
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
        if self.kind not in KINDS or (self.preset not in PRESETS[self.kind] and self.preset not in LEGACY_PRESETS[self.kind]):
            raise ValueError("نوع یا الگوی جزء گرافیکی معتبر نیست.")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("ابعاد جزء باید مثبت باشند.")
        if self.kind == "mouth" and self.color == "#292323":
            self.color = "#c96e78"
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
    """Detailed, editable semi-realistic vector facial asset."""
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

    def _gradient(self, rect, top, bottom):
        g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        g.setColorAt(0, QColor(top)); g.setColorAt(1, QColor(bottom))
        return QBrush(g)

    def _eye(self, p, w, h, n, ink):
        # Almond shape with layered sclera, iris, pupil, reflections and lash detail.
        left, right = w*.035, w*.965
        shape = QPainterPath()
        shape.moveTo(left, h*.52)
        shape.cubicTo(w*.22, h*(-.10 if n%4==0 else .04), w*.76, h*(-.10 if n%4==0 else .04), right, h*.48)
        shape.cubicTo(w*.77, h*1.08, w*.23, h*1.08, left, h*.52)
        p.setPen(QPen(QColor(ink), max(1.2,h*.045), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(self._gradient(QRectF(0,0,w,h), "#ffffff", "#d9d2cc")); p.drawPath(shape)
        p.save(); p.setClipPath(shape)
        iris_colors = ["#6e9a9b","#806044","#527c55","#557da8","#9a704c"]
        iris = QColor(iris_colors[(n-1)%len(iris_colors)])
        cx = w*(.48 + ((n%5)-2)*.025); cy=h*(.52 + ((n%3)-1)*.025)
        radius=h*(.30 if n%4 else .34)
        rg=QRadialGradient(QRectF(cx-radius,cy-radius,2*radius,2*radius).center(),radius)
        rg.setColorAt(0,QColor("#d4b28b")); rg.setColorAt(.32,iris.lighter(130)); rg.setColorAt(.72,iris); rg.setColorAt(1,iris.darker(190))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(rg)); p.drawEllipse(QRectF(cx-radius,cy-radius,2*radius,2*radius))
        p.setBrush(QColor("#17191c")); p.drawEllipse(QRectF(cx-radius*.49,cy-radius*.49,radius*.98,radius*.98))
        p.setBrush(QColor(255,255,255,235)); p.drawEllipse(QRectF(cx-radius*.42,cy-radius*.63,radius*.30,radius*.30))
        p.setBrush(QColor(255,255,255,150)); p.drawEllipse(QRectF(cx+radius*.22,cy+radius*.18,radius*.14,radius*.14))
        p.setPen(QPen(QColor("#6b5149"),max(1,h*.018))); p.setBrush(Qt.BrushStyle.NoBrush)
        for k in range(7):
            xx=w*(.16+k*.115)
            p.drawLine(QRectF(xx,h*.12,0,h*.10).topLeft(),QRectF(xx,h*.12,0,h*.10).bottomLeft())
        p.restore()
        # Upper lid and fine crease.
        lid=QPainterPath(); lid.moveTo(left,h*.51); lid.cubicTo(w*.25,h*.02,w*.75,h*.02,right,h*.48)
        p.setPen(QPen(QColor(ink),max(1.4,h*.05),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(lid)
        crease=QPainterPath(); crease.moveTo(w*.15,h*.25); crease.quadTo(w*.5,-h*.13,w*.85,h*.24)
        p.setPen(QPen(QColor(125,83,75,105),max(1,h*.018))); p.drawPath(crease)
        if n%3==0:
            for k in range(3):
                x=w*(.72+k*.07); lash=QPainterPath(); lash.moveTo(x,h*.18); lash.lineTo(x+w*.025,h*.02)
                p.setPen(QPen(QColor(ink),max(1,h*.025))); p.drawPath(lash)

    def _brow(self, p, w, h, n, color):
        path=QPainterPath()
        path.moveTo(w*.035,h*.78)
        peak = .10 + (n%5)*.045
        path.cubicTo(w*.28,h*peak,w*.66,h*(peak+.03),w*.965,h*.68)
        path.cubicTo(w*.72,h*.52,w*.28,h*.58,w*.035,h*.78)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._gradient(QRectF(0,0,w,h),QColor(color).lighter(145),QColor(color).darker(145)))
        p.drawPath(path)
        # Fine hair strokes give a feathered, non-monoline finish.
        for k in range(9):
            x=w*(.10+k*.095); y=h*(.69-(.45-abs(k-4)*.08)*(0.35+(n%4)*.08))
            hair=QPainterPath(); hair.moveTo(x,y); hair.quadTo(x+w*.025,y-h*.20,x+w*.055,y-h*.30)
            p.setPen(QPen(QColor(color).darker(125),max(.55,h*.018),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(hair)

    def _mouth(self, p, w, h, n, ink):
        # Distinct lip silhouettes, shaded lip body, dark oral cavity and teeth.
        top = .30 + (n%5)*.025
        path=QPainterPath(); path.moveTo(w*.04,h*.48)
        path.cubicTo(w*.22,h*top,w*.34,h*(.12+(n%3)*.035),w*.50,h*.35)
        path.cubicTo(w*.66,h*(.12+(n%3)*.035),w*.78,h*top,w*.96,h*.48)
        path.cubicTo(w*.74,h*.84,w*.27,h*.88,w*.04,h*.48)
        p.setPen(QPen(QColor(ink).darker(155),max(1.2,h*.025)))
        p.setBrush(self._gradient(QRectF(0,h*.15,w,h*.75),QColor(ink).lighter(145),QColor(ink).darker(145))); p.drawPath(path)
        inner=QPainterPath(); inner.moveTo(w*.10,h*.49)
        inner.cubicTo(w*.30,h*.40,w*.70,h*.40,w*.90,h*.49)
        inner.cubicTo(w*.72,h*.70,w*.28,h*.72,w*.10,h*.49)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#451923")); p.drawPath(inner)
        if n%4 != 0:
            teeth=QPainterPath(); teeth.moveTo(w*.20,h*.48)
            teeth.quadTo(w*.50,h*.40,w*.80,h*.48); teeth.lineTo(w*.76,h*.56)
            teeth.quadTo(w*.50,h*.60,w*.24,h*.56); teeth.closeSubpath()
            p.setBrush(QColor("#fff4e8")); p.drawPath(teeth)
        # Lower-lip highlight
        p.setPen(QPen(QColor(255,205,202,165),max(1,h*.025),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(w*.28,h*.57,w*.44,h*.19),205*16,130*16)

    def paint(self, painter, option, widget=None):
        c=self.component; w,h=c.width,c.height; n = int(c.preset.rsplit("_", 1)[1]) if c.preset.rsplit("_", 1)[-1].isdigit() else LEGACY_PRESETS[c.kind][c.preset]
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.save()
        if c.kind=="eye": self._eye(painter,w,h,n,c.color)
        elif c.kind=="brow": self._brow(painter,w,h,n,c.color)
        else: self._mouth(painter,w,h,n,c.color)
        painter.restore()
        if self.isSelected():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#35c9a5"),1.2,Qt.PenStyle.DashLine))
            painter.drawRect(self.boundingRect())
