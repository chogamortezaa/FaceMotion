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
