from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def save_project(
    path: str | Path,
    image_path: str | Path,
    eye_regions: list[tuple[int, int, int, int]] | None = None,
    mouth_region: tuple[int, int, int, int] | None = None,
    timeline: dict[str, Any] | None = None,
    brow_regions: list[tuple[int, int, int, int]] | None = None,
    components: list[dict[str, Any]] | None = None,
    paint_strokes: list[dict[str, Any]] | None = None,
) -> None:
    """Save a static face composition; legacy animation data is intentionally omitted."""
    project_path = Path(path).resolve()
    source_path = Path(image_path).resolve()
    try:
        stored_image = str(source_path.relative_to(project_path.parent))
    except ValueError:
        stored_image = str(source_path)
    payload = {
        "format": "FaceMotionProject",
        "version": 2,
        "image": stored_image,
        "components": components or [],
        "paint_strokes": paint_strokes or [],
    }
    project_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = project_path.with_suffix(project_path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(project_path)


def load_project(path: str | Path) -> dict[str, Any]:
    project_path = Path(path).resolve()
    payload = json.loads(project_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("ساختار فایل پروژه معتبر نیست.")
    if payload.get("format") != "FaceMotionProject" or payload.get("version") not in {1, 2}:
        raise ValueError("فرمت یا نسخه فایل پروژه پشتیبانی نمی‌شود.")
    image_value = payload.get("image")
    if not isinstance(image_value, str) or not image_value.strip():
        raise ValueError("مسیر تصویر در فایل پروژه معتبر نیست.")
    image_path = Path(image_value)
    if not image_path.is_absolute():
        image_path = project_path.parent / image_path
    components = payload.get("components", [])
    if not isinstance(components, list):
        raise ValueError("فهرست اجزای گرافیکی معتبر نیست.")
    from .components import GraphicComponent
    normalized = [GraphicComponent.from_dict(item).to_dict() for item in components]
    paint_strokes = payload.get("paint_strokes", [])
    if not isinstance(paint_strokes, list):
        raise ValueError("فهرست خطوط نقاشی معتبر نیست.")
    # Accept version-1 projects for backwards compatibility, but discard old timeline/regions.
    return {"image_path": image_path, "eye_regions": [], "mouth_region": None,
            "timeline": {}, "brow_regions": [], "components": normalized, "paint_strokes": paint_strokes}
