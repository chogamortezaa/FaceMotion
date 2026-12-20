from __future__ import annotations

from dataclasses import asdict, dataclass
from uuid import uuid4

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
        if not self.id:
            self.id = uuid4().hex[:12]

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("ساختار جزء گرافیکی معتبر نیست.")
        return cls(
            kind=str(data["kind"]), preset=str(data["preset"]),
            x=float(data["x"]), y=float(data["y"]),
            width=float(data["width"]), height=float(data["height"]),
            rotation=float(data.get("rotation", 0)),
            color=str(data.get("color", "#292323")),
            id=str(data.get("id", "")),
        )
