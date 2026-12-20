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
