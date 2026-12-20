import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QImage, QColor
from PySide6.QtWidgets import QApplication

from facemotion.render import compose_image, save_image
from facemotion.components import GraphicComponent


@pytest.fixture(scope="module", autouse=True)
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def image(w=180, h=120, color=QColor(210, 210, 210)):
    result = QImage(w, h, QImage.Format.Format_ARGB32)
    result.fill(color)
    return result


def test_compose_image_preserves_background_size_and_pixels():
    source = image(180, 120, QColor(210, 210, 210))
    result = compose_image(source, [])
    assert (result.width(), result.height()) == (180, 120)
    assert result.pixelColor(5, 5) == QColor(210, 210, 210)
    assert source.pixelColor(5, 5) == QColor(210, 210, 210)


def test_composition_draws_vector_component_over_static_background():
    source = image()
    eye = GraphicComponent("eye", "eye_04", 35, 30, 70, 45)
    result = compose_image(source, [eye])
    assert any(result.pixelColor(x, y) != source.pixelColor(x, y)
               for y in range(25, 85) for x in range(30, 110))


def test_save_image_writes_png(tmp_path):
    source = image(80, 60)
    mouth = GraphicComponent("mouth", "mouth_12", 20, 20, 40, 25)
    path = tmp_path / "final.png"
    save_image(source, [mouth], path)
    saved = QImage(str(path))
    assert not saved.isNull()
    assert (saved.width(), saved.height()) == (80, 60)


def test_library_contains_twenty_presets_per_kind():
    from facemotion.components import PRESETS
    assert len(PRESETS["eye"]) == 20
    assert len(PRESETS["brow"]) == 20
    assert len(PRESETS["mouth"]) == 20


def test_compose_image_renders_freehand_paint_strokes():
    source = image(100, 80, QColor(240, 240, 240))
    strokes = [{"points": [[10, 40], [50, 40], [90, 40]], "color": "#e53935", "width": 8}]
    result = compose_image(source, [], strokes)
    assert result.pixelColor(50, 40) != source.pixelColor(50, 40)
