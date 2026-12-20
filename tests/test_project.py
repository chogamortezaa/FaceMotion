from pathlib import Path

import pytest

from facemotion.project import load_project, save_project


def test_project_round_trip_uses_relative_image_path(tmp_path: Path):
    project_dir = tmp_path / "work"
    assets_dir = project_dir / "assets"
    assets_dir.mkdir(parents=True)
    image = assets_dir / "portrait.jpg"
    image.write_bytes(b"placeholder")
    project_file = project_dir / "portrait.fmp"

    save_project(project_file, image, [(10, 20, 30, 12), (50, 20, 28, 11)], (40, 70, 35, 14))
    loaded = load_project(project_file)

    assert loaded["image_path"] == image
    assert loaded["eye_regions"] == [(10, 20, 30, 12), (50, 20, 28, 11)]
    assert loaded["mouth_region"] == (40, 70, 35, 14)


def test_project_without_mouth_is_supported(tmp_path: Path):
    image = tmp_path / "face.png"
    image.write_bytes(b"x")
    project_file = tmp_path / "face.fmp"

    save_project(project_file, image, [], None)
    loaded = load_project(project_file)

    assert loaded["eye_regions"] == []
    assert loaded["mouth_region"] is None


def test_invalid_project_version_is_rejected(tmp_path: Path):
    project_file = tmp_path / "bad.fmp"
    project_file.write_text(
        '{"format":"FaceMotionProject","version":99,"image":"face.png"}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="نسخه"):
        load_project(project_file)


def test_invalid_region_dimensions_are_rejected(tmp_path: Path):
    project_file = tmp_path / "bad.fmp"
    project_file.write_text(
        '{"format":"FaceMotionProject","version":1,"image":"face.png",'
        '"eyes":[[0,0,0,10]],"mouth":null}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="مثبت"):
        load_project(project_file)


def test_non_object_project_is_rejected(tmp_path: Path):
    project_file = tmp_path / "bad.fmp"
    project_file.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="ساختار"):
        load_project(project_file)


def test_project_round_trip_persists_brow_regions(tmp_path):
    image = tmp_path / "face.png"
    image.write_bytes(b"x")
    path = tmp_path / "brow.fmp"
    save_project(path, image, [], None, {}, [(10, 12, 30, 8)])
    loaded = load_project(path)
    assert loaded["brow_regions"] == [(10, 12, 30, 8)]
