from pathlib import Path

import pytest

from facemotion.project import load_project, save_project
from facemotion.components import GraphicComponent


def test_project_round_trip_uses_relative_image_path_and_components(tmp_path: Path):
    project_dir = tmp_path / "work"
    assets_dir = project_dir / "assets"
    assets_dir.mkdir(parents=True)
    image = assets_dir / "portrait.jpg"
    image.write_bytes(b"placeholder")
    project_file = project_dir / "portrait.fmp"
    components = [
        GraphicComponent("eye", "eye_04", 10, 20, 70, 40).to_dict(),
        GraphicComponent("mouth", "mouth_12", 50, 80, 55, 30).to_dict(),
    ]

    save_project(project_file, image, components=components)
    loaded = load_project(project_file)

    assert loaded["image_path"] == image
    assert loaded["components"] == components
    assert loaded["timeline"] == {}


def test_project_without_components_is_supported(tmp_path: Path):
    image = tmp_path / "face.png"
    image.write_bytes(b"x")
    project_file = tmp_path / "face.fmp"

    save_project(project_file, image)
    loaded = load_project(project_file)

    assert loaded["components"] == []
    assert loaded["image_path"] == image


def test_invalid_project_version_is_rejected(tmp_path: Path):
    project_file = tmp_path / "bad.fmp"
    project_file.write_text(
        '{"format":"FaceMotionProject","version":99,"image":"face.png"}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="نسخه"):
        load_project(project_file)


def test_non_object_project_is_rejected(tmp_path: Path):
    project_file = tmp_path / "bad.fmp"
    project_file.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="ساختار"):
        load_project(project_file)


def test_invalid_component_is_rejected(tmp_path: Path):
    image = tmp_path / "face.png"
    image.write_bytes(b"x")
    project_file = tmp_path / "bad.fmp"
    project_file.write_text(
        '{"format":"FaceMotionProject","version":2,"image":"face.png",'
        '"components":[{"kind":"eye","preset":"unknown","x":0,"y":0,"width":20,"height":10}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="الگوی"):
        load_project(project_file)
