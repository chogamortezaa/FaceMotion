from facemotion.components import GraphicComponent
from facemotion.project import load_project, save_project

def test_component_round_trip_in_project(tmp_path):
    image = tmp_path / "bg.png"
    image.write_bytes(b"x")
    item = GraphicComponent("eye", "anime", 30, 40, 100, 50, 8, "#336699")
    path = tmp_path / "scene.fmp"
    save_project(path, image, [], None, components=[item.to_dict()])
    loaded = load_project(path)
    restored = GraphicComponent.from_dict(loaded["components"][0])
    assert restored == item

def test_component_rejects_unknown_preset():
    import pytest
    with pytest.raises(ValueError):
        GraphicComponent("eye", "unicorn", 0, 0, 10, 10)
