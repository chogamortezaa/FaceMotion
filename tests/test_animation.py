import pytest

from facemotion.animation import AnimationTimeline, AnimationTrack, Keyframe


def test_linear_interpolation_between_keyframes():
    track = AnimationTrack([Keyframe(0, 0), Keyframe(10, 100)])
    assert track.evaluate(5) == 50
    assert track.evaluate(2.5) == 25


def test_smooth_interpolation_eases_at_midpoint():
    track = AnimationTrack([Keyframe(0, 0, "smooth"), Keyframe(10, 100)])
    assert track.evaluate(5) == 50


def test_hold_interpolation_keeps_previous_value():
    track = AnimationTrack([Keyframe(0, "open", "hold"), Keyframe(10, "closed")])
    assert track.evaluate(8) == "open"


def test_keyframe_at_same_frame_replaces_previous():
    track = AnimationTrack([Keyframe(4, 10)])
    track.set_keyframe(Keyframe(4, 30))
    assert len(track.keyframes) == 1
    assert track.evaluate(4) == 30


def test_timeline_evaluates_multiple_face_properties():
    timeline = AnimationTimeline()
    timeline.set_keyframe("left-eye", "rotation", 0, 0)
    timeline.set_keyframe("left-eye", "rotation", 10, 20)
    timeline.set_keyframe("mouth", "open", 0, 0)
    timeline.set_keyframe("mouth", "open", 10, 1)
    result = timeline.evaluate(5)
    assert result["left-eye"]["rotation"] == 10
    assert result["mouth"]["open"] == 0.5


def test_timeline_round_trip():
    timeline = AnimationTimeline()
    timeline.set_keyframe("brow-left", "expression", 12, "angry", "hold")
    restored = AnimationTimeline.from_dict(timeline.to_dict())
    assert restored.evaluate(12) == {"brow-left": {"expression": "angry"}}


def test_invalid_frame_and_interpolation_are_rejected():
    with pytest.raises(ValueError):
        Keyframe(-1, 0)
    with pytest.raises(ValueError):
        Keyframe(0, 0, "bezier")


def test_invalid_timeline_data_is_rejected():
    with pytest.raises(ValueError):
        AnimationTimeline.from_dict([])

def test_project_round_trip_persists_timeline(tmp_path):
    from facemotion.project import load_project, save_project
    image = tmp_path / "face.png"
    image.write_bytes(b"image")
    timeline = AnimationTimeline()
    timeline.set_keyframe("face", "blink", 0, 0.0)
    timeline.set_keyframe("face", "blink", 12, 1.0, "smooth")
    path = tmp_path / "scene.fmp"
    save_project(path, image, [], None, timeline.to_dict())
    loaded = load_project(path)
    restored = AnimationTimeline.from_dict(loaded["timeline"])
    assert restored.evaluate(6)["face"]["blink"] == 0.5

def test_legacy_project_without_timeline_loads(tmp_path):
    from facemotion.project import load_project
    image = tmp_path / "portrait.png"
    image.write_bytes(b"x")
    path = tmp_path / "legacy.fmp"
    path.write_text('{"format":"FaceMotionProject","version":1,"image":"portrait.png","eyes":[],"mouth":null}', encoding="utf-8")
    assert load_project(path)["timeline"] == {}
