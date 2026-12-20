from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def save_project(
    path: str | Path,
    image_path: str | Path,
    eye_regions: list[tuple[int, int, int, int]],
    mouth_region: tuple[int, int, int, int] | None,
    timeline: dict[str, Any] | None = None,
    brow_regions: list[tuple[int, int, int, int]] | None = None,
    components: list[dict[str, Any]] | None = None,
) -> None:
    project_path = Path(path).resolve()
    source_path = Path(image_path).resolve()
    try:
        stored_image = str(source_path.relative_to(project_path.parent))
    except ValueError:
        stored_image = str(source_path)
    payload: dict[str, Any] = {
        "format": "FaceMotionProject",
        "version": 1,
        "image": stored_image,
        "eyes": [list(map(int, region)) for region in eye_regions],
        "mouth": list(map(int, mouth_region)) if mouth_region else None,
        "timeline": timeline or {},
        "brows": [list(map(int, region)) for region in (brow_regions or [])],
        "components": components or [],
    }
    project_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = project_path.with_suffix(project_path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    temporary.replace(project_path)


def load_project(path: str | Path) -> dict[str, Any]:
    project_path = Path(path).resolve()
    payload = json.loads(project_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("ساختار فایل پروژه معتبر نیست.")
    if payload.get("format") != "FaceMotionProject" or payload.get("version") != 1:
        raise ValueError("فرمت یا نسخه فایل پروژه پشتیبانی نمی‌شود.")

    image_value = payload.get("image")
    if not isinstance(image_value, str) or not image_value.strip():
        raise ValueError("مسیر تصویر در فایل پروژه معتبر نیست.")
    image_path = Path(image_value)
    if not image_path.is_absolute():
        image_path = project_path.parent / image_path

    def region(value: Any, label: str) -> tuple[int, int, int, int]:
        if not isinstance(value, list) or len(value) != 4:
            raise ValueError(f"ناحیه {label} معتبر نیست.")
        result = tuple(int(item) for item in value)
        if result[0] < 0 or result[1] < 0:
            raise ValueError(f"مختصات ناحیه {label} نمی‌تواند منفی باشد.")
        if result[2] <= 0 or result[3] <= 0:
            raise ValueError(f"ابعاد ناحیه {label} باید مثبت باشد.")
        return result

    eyes_data = payload.get("eyes", [])
    if not isinstance(eyes_data, list):
        raise ValueError("فهرست ناحیه‌های چشم معتبر نیست.")
    eyes = [region(item, "چشم") for item in eyes_data]
    mouth_data = payload.get("mouth")
    mouth = region(mouth_data, "دهان") if mouth_data is not None else None
    brows_data = payload.get("brows", [])
    if not isinstance(brows_data, list):
        raise ValueError("فهرست ناحیه‌های ابرو معتبر نیست.")
    brows = [region(item, "ابرو") for item in brows_data]
    components = payload.get("components", [])
    if not isinstance(components, list):
        raise ValueError("فهرست اجزای گرافیکی معتبر نیست.")
    from .components import GraphicComponent
    components = [GraphicComponent.from_dict(item).to_dict() for item in components]
    timeline = payload.get("timeline", {})
    if not isinstance(timeline, dict):
        raise ValueError("ساختار تایم‌لاین پروژه معتبر نیست.")
    return {"image_path": image_path, "eye_regions": eyes, "mouth_region": mouth, "timeline": timeline, "brow_regions": brows, "components": components}
