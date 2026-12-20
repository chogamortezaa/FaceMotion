import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from facemotion.canvas import FaceCanvas
from facemotion.components import GraphicComponent


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def test_component_layer_order_is_preserved_and_can_be_changed(app):
    canvas = FaceCanvas()
    first = canvas.add_component(GraphicComponent("eye", "classic", 0, 0, 50, 30))
    second = canvas.add_component(GraphicComponent("mouth", "smile", 0, 40, 50, 30))
    assert [item.component.id for item in canvas.get_components()] == [
        first.component.id, second.component.id
    ]
    first.setSelected(True)
    canvas.move_selected_layer(1)
    assert [item["id"] for item in canvas.get_components()] == [
        second.component.id, first.component.id
    ]


def test_selected_component_can_be_removed(app):
    canvas = FaceCanvas()
    item = canvas.add_component(GraphicComponent("brow", "angry", 0, 0, 50, 15))
    item.setSelected(True)
    assert canvas.remove_selected_component() == item.component.id
    assert canvas.get_components() == []
