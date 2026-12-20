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
    """Softly dimensional, semi-realistic facial assets drawn as lightweight vectors."""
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

    def _linear(self, rect, stops):
        g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        for at, color in stops:
            g.setColorAt(at, QColor(color))
        return QBrush(g)

    def _radial(self, rect, stops):
        g = QRadialGradient(rect.center(), max(rect.width(), rect.height()) * .58)
        for at, color in stops:
            g.setColorAt(at, QColor(color))
        return QBrush(g)

    def _eye(self, p, w, h, n, ink):
        # Anatomical eye: soft surrounding skin, moist sclera, iris fibres and layered lids.
        v = (n - 1) / 19
        left, right = w*.035, w*.965
        almond = QPainterPath()
        almond.moveTo(left, h*.53)
        almond.cubicTo(w*.22, h*(.02 + (n%4)*.025), w*.72, h*(-.015 + (n%5)*.025), right, h*.49)
        almond.cubicTo(w*.75, h*(.99 - (n%3)*.025), w*.24, h*(1.02 - (n%4)*.02), left, h*.53)

        # Subtle warm eyelid/skin halo instead of a hard sticker outline.
        skin = QPainterPath()
        skin.moveTo(w*.015,h*.54)
        skin.cubicTo(w*.20,-h*.13,w*.78,-h*.12,w*.985,h*.49)
        skin.cubicTo(w*.78,h*1.14,w*.20,h*1.12,w*.015,h*.54)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._linear(QRectF(0,0,w,h),[(0,"#b77f70"),(.42,"#e8b9a5"),(1,"#9f655c")]))
        p.drawPath(skin)

        p.setBrush(self._linear(QRectF(0,0,w,h),[(0,"#fffefa"),(.48,"#f1e9e2"),(1,"#cfc4bd")]))
        p.setPen(QPen(QColor("#79534c"),max(1.0,h*.025)))
        p.drawPath(almond)
        p.save()
        p.setClipPath(almond)

        iris_colors = ["#64877e","#806044","#526d4d","#55799a","#98704f",
                       "#526b78","#8b6954","#667c54","#4b637d","#a17b55"]
        iris = QColor(iris_colors[(n-1)%len(iris_colors)])
        cx = w*(.48 + ((n%5)-2)*.018)
        cy = h*(.52 + ((n%3)-1)*.018)
        r = h*(.285 + (n%4)*.012)
        iris_rect = QRectF(cx-r,cy-r,2*r,2*r)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._radial(iris_rect,[(0,"#d6b58c"),(.24,iris.lighter(145).name()),
                                           (.58,iris.name()),(.88,iris.darker(155).name()),(1,"#211d1a")]))
        p.drawEllipse(iris_rect)
        # Radial iris striations create a textured, less synthetic appearance.
        for k in range(44):
            a = (k/44)*6.28318
            inner = r*(.40 + (k%4)*.035)
            outer = r*(.88 - (k%5)*.018)
            x1,y1 = cx+inner*__import__("math").cos(a), cy+inner*__import__("math").sin(a)
            x2,y2 = cx+outer*__import__("math").cos(a), cy+outer*__import__("math").sin(a)
            col = QColor("#e6c79c" if k%3 else "#292b27"); col.setAlpha(70 if k%3 else 95)
            p.setPen(QPen(col,max(.45,h*.006)))
            p.drawLine(int(x1),int(y1),int(x2),int(y2))
        p.setPen(QPen(QColor("#292321"),max(1,h*.012)))
        p.setBrush(self._radial(QRectF(cx-r*.48,cy-r*.48,r*.96,r*.96),
                                [(0,"#090b0d"),(.72,"#151719"),(1,"#30241e")]))
        p.drawEllipse(QRectF(cx-r*.48,cy-r*.48,r*.96,r*.96))
        # Two soft catchlights.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255,255,255,238))
        p.drawEllipse(QRectF(cx-r*.39,cy-r*.55,r*.25,r*.25))
        p.setBrush(QColor(255,255,255,135))
        p.drawEllipse(QRectF(cx+r*.22,cy+r*.17,r*.12,r*.12))
        p.restore()

        # Upper lid fold, soft lower waterline and tapered eyelashes.
        crease=QPainterPath(); crease.moveTo(w*.13,h*.29)
        crease.cubicTo(w*.32,h*(-.02),w*.68,h*(-.015),w*.88,h*.27)
        p.setPen(QPen(QColor("#865d55"),max(.8,h*.012))); p.drawPath(crease)
        upper=QPainterPath(); upper.moveTo(left,h*.53)
        upper.cubicTo(w*.24,h*.015,w*.73,h*.015,right,h*.49)
        p.setPen(QPen(QColor(ink),max(1.4,h*.033),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(upper)
        lower=QPainterPath(); lower.moveTo(w*.10,h*.58)
        lower.cubicTo(w*.32,h*.91,w*.68,h*.91,w*.90,h*.56)
        p.setPen(QPen(QColor("#9a7067"),max(.7,h*.012))); p.drawPath(lower)
        for k in range(9 if n%3 else 13):
            t=k/(8 if n%3 else 12)
            x=w*(.12+t*.75); y=h*(.34-.18*__import__("math").sin(t*3.14159))
            lash=QPainterPath(); lash.moveTo(x,y)
            lash.quadTo(x+w*.015,y-h*.035,x+w*(.025 if t<.5 else .035),y-h*(.10+(n%4)*.012))
            p.setPen(QPen(QColor(ink),max(.65,h*.012),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(lash)

    def _brow(self, p, w, h, n, color):
        # Layered brow body with individual hair strokes, tapered ends and soft depth.
        peak = .20 + (n%6)*.035
        brow=QPainterPath(); brow.moveTo(w*.025,h*.77)
        brow.cubicTo(w*.20,h*peak,w*.57,h*(peak-.025),w*.975,h*.63)
        brow.cubicTo(w*.72,h*.52,w*.32,h*.57,w*.025,h*.77)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._linear(QRectF(0,0,w,h),[(0,QColor(color).lighter(155).name()),
                                                  (.38,QColor(color).name()),(1,QColor(color).darker(170).name())]))
        p.drawPath(brow)
        # Hair fibres follow the arch; variable length/angle avoids a repeated stamped look.
        for k in range(38):
            t=(k+.5)/38
            x=w*(.055+t*.88)
            base=.70-(.43*__import__("math").sin(t*3.14159)) + (n%5)*.012
            y=h*base
            length=h*(.10 + ((k*7+n)%6)*.018)
            strand=QPainterPath(); strand.moveTo(x,y)
            strand.quadTo(x+w*.012,y-length*.52,x+w*(.025 if k%2 else .012),y-length)
            c=QColor(color).lighter(135 if k%4==0 else 112)
            c.setAlpha(145 if k%3 else 205)
            p.setPen(QPen(c,max(.45,h*.012),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(strand)
        # A restrained soft highlight along the arch.
        hi=QPainterPath(); hi.moveTo(w*.12,h*.61); hi.quadTo(w*.49,h*(.18+(n%4)*.025),w*.86,h*.54)
        p.setPen(QPen(QColor(255,255,255,42),max(.7,h*.018),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(hi)

    def _mouth(self, p, w, h, n, ink):
        # Softly volumetric lips, natural asymmetry, dark inner mouth and subtle texture.
        asym = ((n%5)-2)*.012
        opening=.46 + (n%4)*.035
        outer=QPainterPath(); outer.moveTo(w*.035,h*opening)
        outer.cubicTo(w*.20,h*(.30+asym),w*.31,h*(.10+(n%3)*.025),w*.49,h*.32)
        outer.cubicTo(w*.67,h*(.10-(n%3)*.018),w*.81,h*(.30-asym),w*.965,h*opening)
        outer.cubicTo(w*.77,h*.83,w*.27,h*.87,w*.035,h*opening)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._linear(QRectF(0,h*.12,w,h*.78),[(0,QColor(ink).lighter(155).name()),
                                                           (.32,QColor(ink).lighter(118).name()),
                                                           (.72,QColor(ink).name()),(1,QColor(ink).darker(145).name())]))
        p.drawPath(outer)
        inner=QPainterPath(); inner.moveTo(w*.105,h*opening)
        inner.cubicTo(w*.30,h*.39,w*.70,h*.39,w*.895,h*opening)
        inner.cubicTo(w*.73,h*.70,w*.28,h*.71,w*.105,h*opening)
        p.setBrush(QColor("#3a171b")); p.drawPath(inner)
        if n%5 != 0:
            teeth=QPainterPath(); teeth.moveTo(w*.19,h*(opening-.015))
            teeth.cubicTo(w*.38,h*(opening-.075),w*.64,h*(opening-.075),w*.81,h*(opening-.015))
            teeth.cubicTo(w*.72,h*.57,w*.31,h*.58,w*.19,h*(opening-.015))
            p.setBrush(self._linear(QRectF(0,h*.40,w,h*.20),[(0,"#fffaf1"),(1,"#d9c9b9")]))
            p.drawPath(teeth)
        # Lower lip central sheen and fine natural creases.
        sheen=QPainterPath(); sheen.moveTo(w*.30,h*.70)
        sheen.quadTo(w*.50,h*.80,w*.70,h*.69)
        p.setPen(QPen(QColor(255,211,205,115),max(.8,h*.022),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap)); p.drawPath(sheen)
        for k in range(5):
            x=w*(.36+k*.07)
            crease=QPainterPath(); crease.moveTo(x,h*.73); crease.quadTo(x+w*.015,h*.77,x+w*.025,h*.74)
            p.setPen(QPen(QColor(105,43,48,55),max(.4,h*.008))); p.drawPath(crease)
        # Soft cupid-bow highlight.
        p.setPen(QPen(QColor(255,225,217,90),max(.6,h*.012),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(w*.35,h*.20,w*.30,h*.22),205*16,130*16)

    def paint(self, painter, option, widget=None):
        c=self.component
        tail=c.preset.rsplit("_",1)[-1]
        n=int(tail) if tail.isdigit() else LEGACY_PRESETS[c.kind][c.preset]
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.save()
        if c.kind=="eye": self._eye(painter,c.width,c.height,n,c.color)
        elif c.kind=="brow": self._brow(painter,c.width,c.height,n,c.color)
        else: self._mouth(painter,c.width,c.height,n,c.color)
        painter.restore()
        if self.isSelected():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#35c9a5"),1.2,Qt.PenStyle.DashLine))
            painter.drawRect(self.boundingRect())
