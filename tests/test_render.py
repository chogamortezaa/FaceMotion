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
