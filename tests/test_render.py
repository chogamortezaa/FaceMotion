from PySide6.QtGui import QImage, QColor

from facemotion.render import render_frame, fit_square


def image(w=160, h=120, color=QColor(180, 180, 180)):
    result = QImage(w, h, QImage.Format.Format_RGB32)
    result.fill(color)
    return result


def test_render_frame_preserves_dimensions_and_returns_independent_image():
    source = image()
    result = render_frame(source, [(40, 35, 30, 12)], (60, 80, 35, 12), 0.05)
    assert (result.width(), result.height()) == (160, 120)
    assert result is not source
    assert source.pixelColor(50, 40) == QColor(180, 180, 180)


def test_render_without_regions_preserves_pixels():
    source = image(30, 20, QColor(0, 0, 0))
    result = render_frame(source, [], None, 0.1)
    assert result.pixelColor(10, 10) == QColor(0, 0, 0)


def test_blink_is_brief_and_eyes_open_most_of_cycle():
    source = image(50, 40)
    eye = [(15, 12, 20, 8)]
    closed = render_frame(source, eye, None, 0.05)
    open_frame = render_frame(source, eye, None, 0.35)
    assert closed.pixelColor(20, 16) != source.pixelColor(20, 16)
    assert open_frame.pixelColor(20, 16) == source.pixelColor(20, 16)


def test_fit_square_outputs_exact_canvas_without_distortion():
    result = fit_square(image(600, 300, QColor(255, 0, 0)), 1000)
    assert (result.width(), result.height()) == (1000, 1000)
    assert result.pixelColor(500, 10) == QColor(0, 0, 0)
    assert result.pixelColor(500, 300).red() > 200


def test_keyframe_controls_override_mouth_animation():
    source = image(100, 80)
    mouth = (30, 40, 40, 20)
    closed = render_frame(source, [], mouth, 0.3, {"mouth_open": 0.0})
    opened = render_frame(source, [], mouth, 0.3, {"mouth_open": 1.0})
    assert any(closed.pixelColor(x, y) != opened.pixelColor(x, y) for y in range(40, 60) for x in range(30, 70))


def test_iris_keyframes_change_eye_region_pixels():
    source = image(100, 80)
    eye = [(20, 25, 50, 20)]
    centered = render_frame(source, eye, None, 0.3, {"iris_x": 0.0})
    moved = render_frame(source, eye, None, 0.3, {"iris_x": 1.0})
    assert any(centered.pixelColor(x, y) != moved.pixelColor(x, y) for y in range(25, 45) for x in range(20, 70))


def test_brow_expression_renders_differently():
    source = image(100, 80)
    brow = [(20, 15, 50, 10)]
    normal = render_frame(source, [], None, 0.3, {"brow_expression": "normal"}, brow)
    angry = render_frame(source, [], None, 0.3, {"brow_expression": "angry"}, brow)
    assert any(normal.pixelColor(x, y) != angry.pixelColor(x, y) for y in range(15, 25) for x in range(20, 70))


def test_vector_components_are_included_in_rendered_frame():
    source = image(180, 120, QColor(210, 210, 210))
    component = {
        "id": "eye-left", "kind": "eye", "preset": "anime",
        "x": 35, "y": 30, "width": 70, "height": 45,
        "rotation": 0, "color": "#292323",
    }
    result = render_frame(source, [], None, 0.2, {}, [], [component])
    assert any(result.pixelColor(x, y) != source.pixelColor(x, y)
               for y in range(25, 80) for x in range(30, 110))


def test_component_transform_keyframes_affect_rendered_position():
    source = image(180, 120, QColor(210, 210, 210))
    component = {
        "id": "mouth-1", "kind": "mouth", "preset": "open",
        "x": 10, "y": 30, "width": 50, "height": 35,
        "rotation": 0, "color": "#292323",
    }
    timeline = {"mouth-1": {"x": [{"frame": 0, "value": 10, "interpolation": "linear"},
                                    {"frame": 10, "value": 100, "interpolation": "linear"}]}}
    from facemotion.animation import AnimationTimeline
    values = AnimationTimeline.from_dict(timeline).evaluate(10)
    result = render_frame(source, [], None, 0.2, values, [], [component])
    assert result.pixelColor(120, 45) != source.pixelColor(120, 45)


def test_face_keyframes_still_apply_alongside_component_tracks():
    source = image(100, 80)
    eye = [(20, 25, 50, 20)]
    flat = render_frame(source, eye, None, 0.3, {"blink": 1.0})
    nested = render_frame(source, eye, None, 0.3, {"face": {"blink": 1.0}, "eye-1": {"x": 5}})
    assert flat.pixelColor(40, 35) == nested.pixelColor(40, 35)


def _component(kind, preset, ident):
    return {"id": ident, "kind": kind, "preset": preset, "x": 25, "y": 20,
            "width": 70, "height": 45, "rotation": 0, "color": "#292323"}


def test_cartoon_eye_blink_and_iris_tracks_change_pixels():
    source = image(130, 90, QColor(210, 210, 210))
    eye = _component("eye", "anime", "eye-anim")
    opened = render_frame(source, [], None, 0.3, {"eye-anim": {"blink": 0, "iris_x": -0.8}}, [], [eye])
    closed = render_frame(source, [], None, 0.3, {"eye-anim": {"blink": 1, "iris_x": 0.8}}, [], [eye])
    assert any(opened.pixelColor(x, y) != closed.pixelColor(x, y)
               for y in range(15, 75) for x in range(20, 105))


def test_cartoon_mouth_open_track_changes_pixels():
    source = image(130, 90, QColor(210, 210, 210))
    mouth = _component("mouth", "open", "mouth-anim")
    shut = render_frame(source, [], None, 0.3, {"mouth-anim": {"mouth_open": 0}}, [], [mouth])
    wide = render_frame(source, [], None, 0.3, {"mouth-anim": {"mouth_open": 1}}, [], [mouth])
    assert any(shut.pixelColor(x, y) != wide.pixelColor(x, y)
               for y in range(15, 75) for x in range(20, 105))


def test_cartoon_brow_expression_track_changes_pixels():
    source = image(130, 90, QColor(210, 210, 210))
    brow = _component("brow", "soft", "brow-anim")
    calm = render_frame(source, [], None, 0.3, {"brow-anim": {"brow_expression": "normal"}}, [], [brow])
    angry = render_frame(source, [], None, 0.3, {"brow-anim": {"brow_expression": "angry"}}, [], [brow])
    assert any(calm.pixelColor(x, y) != angry.pixelColor(x, y)
               for y in range(15, 75) for x in range(20, 105))
