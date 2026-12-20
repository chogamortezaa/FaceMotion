import numpy as np

from facemotion.render import render_frame


def test_render_frame_preserves_dimensions():
    image = np.full((120, 160, 3), 180, dtype=np.uint8)
    result = render_frame(image, [(40, 35, 30, 12)], (60, 80, 35, 12), 0.25)
    assert result.shape == image.shape
    assert result.dtype == np.uint8
    assert not np.array_equal(result, image)


def test_render_without_regions_is_copy():
    image = np.zeros((20, 30, 3), dtype=np.uint8)
    result = render_frame(image, [], None, 0.1)
    assert np.array_equal(result, image)
    assert result is not image


def test_blink_is_brief_and_eyes_are_open_most_of_the_cycle():
    image = np.full((40, 50, 3), 180, dtype=np.uint8)
    eye = [(15, 12, 20, 8)]
    closed = render_frame(image, eye, None, 0.05)
    open_frame = render_frame(image, eye, None, 0.35)
    assert not np.array_equal(closed, image)
    assert np.array_equal(open_frame, image)



def test_fit_square_outputs_exact_canvas_without_distortion():
    from facemotion.render import fit_square
    image = np.zeros((300, 600, 3), dtype=np.uint8)
    result = fit_square(image, 1000)
    assert result.shape == (1000, 1000, 3)
    assert np.count_nonzero(result[:250]) == 0


def test_keyframe_controls_override_mouth_animation():
    image = np.full((80, 100, 3), 180, dtype=np.uint8)
    mouth = (30, 40, 40, 20)
    closed = render_frame(image, [], mouth, 0.3, {"mouth_open": 0.0})
    opened = render_frame(image, [], mouth, 0.3, {"mouth_open": 1.0})
    assert not np.array_equal(closed, opened)


def test_iris_keyframes_change_eye_region_pixels():
    image = np.full((80, 100, 3), 180, dtype=np.uint8)
    eye = [(20, 25, 50, 20)]
    centered = render_frame(image, eye, None, 0.3, {"iris_x": 0.0})
    moved = render_frame(image, eye, None, 0.3, {"iris_x": 1.0})
    assert not np.array_equal(centered, moved)


def test_brow_expression_renders_in_selected_region():
    image = np.full((80, 100, 3), 180, dtype=np.uint8)
    brow = [(20, 15, 50, 10)]
    normal = render_frame(image, [], None, 0.3, {"brow_expression": "normal"}, brow)
    angry = render_frame(image, [], None, 0.3, {"brow_expression": "angry"}, brow)
    assert not np.array_equal(normal, angry)
