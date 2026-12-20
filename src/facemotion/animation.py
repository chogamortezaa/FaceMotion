from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True, order=True)
class Keyframe:
    """A property value at a frame number, with an interpolation mode."""

    frame: int
    value: float | int | str | bool
    interpolation: str = "linear"

    def __post_init__(self) -> None:
        if self.frame < 0:
            raise ValueError("شماره فریم نمی‌تواند منفی باشد.")
        if self.interpolation not in {"linear", "smooth", "hold"}:
            raise ValueError("نوع میان‌یابی پشتیبانی نمی‌شود.")


class AnimationTrack:
    """Sorted keyframes for one animatable property."""

    def __init__(self, keyframes: Iterable[Keyframe] = ()):
        self.keyframes: list[Keyframe] = []
        for key in keyframes:
            self.set_keyframe(key)

    def set_keyframe(self, keyframe: Keyframe) -> None:
        self.keyframes = [item for item in self.keyframes if item.frame != keyframe.frame]
        self.keyframes.append(keyframe)
        self.keyframes.sort(key=lambda item: item.frame)

    def evaluate(self, frame: float, default: Any = 0) -> Any:
        if not self.keyframes:
            return default
        if frame <= self.keyframes[0].frame:
            return self.keyframes[0].value
        if frame >= self.keyframes[-1].frame:
            return self.keyframes[-1].value

        for left, right in zip(self.keyframes, self.keyframes[1:]):
            if left.frame <= frame <= right.frame:
                if left.interpolation == "hold":
                    return left.value
                span = right.frame - left.frame
                amount = (frame - left.frame) / span
                if left.interpolation == "smooth":
                    amount = amount * amount * (3.0 - 2.0 * amount)
                if isinstance(left.value, (int, float)) and not isinstance(left.value, bool) and isinstance(right.value, (int, float)) and not isinstance(right.value, bool):
                    return left.value + (right.value - left.value) * amount
                return left.value if amount < 0.5 else right.value
        return self.keyframes[-1].value

    def to_dict(self) -> list[dict[str, Any]]:
        return [
            {"frame": item.frame, "value": item.value, "interpolation": item.interpolation}
            for item in self.keyframes
        ]

    @classmethod
    def from_dict(cls, payload: Any) -> "AnimationTrack":
        if not isinstance(payload, list):
            raise ValueError("ساختار فریم‌های کلیدی معتبر نیست.")
        keys = []
        for item in payload:
            if not isinstance(item, dict) or "frame" not in item or "value" not in item:
                raise ValueError("اطلاعات یکی از فریم‌های کلیدی ناقص است.")
            keys.append(Keyframe(
                frame=int(item["frame"]),
                value=item["value"],
                interpolation=str(item.get("interpolation", "linear")),
            ))
        return cls(keys)


class AnimationTimeline:
    """Timeline keyed by component ID and property name."""

    def __init__(self, tracks: dict[str, dict[str, AnimationTrack]] | None = None):
        self.tracks = tracks or {}

    def set_keyframe(
        self, component_id: str, property_name: str, frame: int,
        value: float | int | str | bool, interpolation: str = "linear",
    ) -> None:
        if not component_id or not property_name:
            raise ValueError("شناسه جزء و نام ویژگی نباید خالی باشند.")
        component = self.tracks.setdefault(component_id, {})
        track = component.setdefault(property_name, AnimationTrack())
        track.set_keyframe(Keyframe(frame, value, interpolation))

    def evaluate(self, frame: float) -> dict[str, dict[str, Any]]:
        return {
            component_id: {
                name: track.evaluate(frame)
                for name, track in properties.items()
            }
            for component_id, properties in self.tracks.items()
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            component_id: {
                name: track.to_dict()
                for name, track in properties.items()
            }
            for component_id, properties in self.tracks.items()
        }

    @classmethod
    def from_dict(cls, payload: Any) -> "AnimationTimeline":
        if not isinstance(payload, dict):
            raise ValueError("ساختار تایم‌لاین معتبر نیست.")
        tracks: dict[str, dict[str, AnimationTrack]] = {}
        for component_id, properties in payload.items():
            if not isinstance(component_id, str) or not isinstance(properties, dict):
                raise ValueError("ساختار یکی از اجزای تایم‌لاین معتبر نیست.")
            tracks[component_id] = {
                str(name): AnimationTrack.from_dict(keys)
                for name, keys in properties.items()
            }
        return cls(tracks)
