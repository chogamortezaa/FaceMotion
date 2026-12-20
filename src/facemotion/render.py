from __future__ import annotations

import subprocess

import cv2
import numpy as np


OUTPUT_SIZE = (1000, 1000)


def render_frame(
    image: np.ndarray,
    eye_regions: list[tuple[int, int, int, int]],
    mouth_region: tuple[int, int, int, int] | None,
    phase: float,
    animation_values: dict | None = None,
    brow_regions: list[tuple[int, int, int, int]] | None = None,
) -> np.ndarray:
    """Render a simple, stylized blink and mouth movement frame."""
    frame = image.copy()
    height, width = frame.shape[:2]

    cycle = phase % 1.0
    blink = max(0.0, 1.0 - abs(cycle - 0.05) / 0.05)
    if animation_values and isinstance(animation_values.get("blink"), (int, float)):
        blink = float(np.clip(animation_values["blink"], 0.0, 1.0))

    for x, y, region_width, region_height in eye_regions:
        x0 = max(0, x)
        x1 = min(width, x + region_width)
        y0 = max(0, y)
        y1 = min(height, y + region_height)
        if x1 <= x0 or y1 <= y0 or blink <= 0.01:
            continue

        sample_top = frame[max(0, y0 - region_height):y0, x0:x1]
        sample_bottom = frame[y1:min(height, y1 + max(1, region_height // 2)), x0:x1]
        samples = [part.reshape(-1, 3) for part in (sample_top, sample_bottom) if part.size]
        if samples:
            skin = tuple(int(value) for value in np.median(np.concatenate(samples), axis=0))
        else:
            skin = tuple(int(value) for value in np.median(frame[y0:y1, x0:x1].reshape(-1, 3), axis=0))

        cover_height = max(1, int((y1 - y0) * blink))
        center_y = (y0 + y1) // 2
        lid_top = max(y0, center_y - cover_height // 2)
        lid_bottom = min(y1 - 1, center_y + cover_height // 2)
        cv2.rectangle(frame, (x0, lid_top), (x1 - 1, lid_bottom), skin, -1, cv2.LINE_AA)
        cv2.line(frame, (x0, center_y), (x1 - 1, center_y),
                 (55, 45, 40), max(1, (y1 - y0) // 12), cv2.LINE_AA)

    if animation_values and eye_regions and ("iris_x" in animation_values or "iris_y" in animation_values):
        iris_x = float(np.clip(animation_values.get("iris_x", 0.0), -1.0, 1.0))
        iris_y = float(np.clip(animation_values.get("iris_y", 0.0), -1.0, 1.0))
        for ex, ey, ew, eh in eye_regions:
            radius = max(2, min(ew, eh) // 5)
            cx = int(ex + ew / 2 + iris_x * max(0, ew / 4))
            cy = int(ey + eh / 2 + iris_y * max(0, eh / 4))
            cv2.circle(frame, (cx, cy), radius, (190, 135, 55), -1, cv2.LINE_AA)
            cv2.circle(frame, (cx, cy), max(1, radius // 2), (25, 20, 18), -1, cv2.LINE_AA)
    if brow_regions:
        expression = (animation_values or {}).get("brow_expression", "normal")
        for bx, by, bw, bh in brow_regions:
            y = by + bh // 2
            if expression == "angry":
                start, end = (bx, y - bh // 3), (bx + bw, y + bh // 3)
            elif expression == "sad":
                start, end = (bx, y + bh // 3), (bx + bw, y - bh // 3)
            else:
                start, end = (bx, y), (bx + bw, y)
            cv2.line(frame, start, end, (45, 35, 30), max(2, bh // 3), cv2.LINE_AA)

    if mouth_region:
        x, y, region_width, region_height = mouth_region
        x0, x1 = max(0, x), min(width, x + region_width)
        y0, y1 = max(0, y), min(height, y + region_height)
        if x1 > x0 and y1 > y0:
            openness = 0.10 + 0.42 * (0.5 - 0.5 * np.cos(phase * 2.0 * np.pi))
            if animation_values and isinstance(animation_values.get("mouth_open"), (int, float)):
                openness = 0.04 + 0.55 * float(np.clip(animation_values["mouth_open"], 0.0, 1.0))
            center = ((x0 + x1) // 2, (y0 + y1) // 2)
            axes = (max(1, (x1 - x0) // 2), max(1, int((y1 - y0) * openness)))
            cv2.ellipse(frame, center, axes, 0, 0, 360, (35, 25, 30), -1, cv2.LINE_AA)

    return frame


def fit_square(frame: np.ndarray, size: int = 1000) -> np.ndarray:
    """Fit a frame inside a square canvas without stretching or cropping."""
    if size < 1:
        raise ValueError("اندازه خروجی باید مثبت باشد.")
    height, width = frame.shape[:2]
    if height < 1 or width < 1:
        raise ValueError("تصویر ورودی خالی است.")
    scale = min(size / width, size / height)
    resized_width = max(1, round(width * scale))
    resized_height = max(1, round(height * scale))
    resized = cv2.resize(frame, (resized_width, resized_height), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    canvas = np.zeros((size, size, 3), dtype=np.uint8)
    left = (size - resized_width) // 2
    top = (size - resized_height) // 2
    canvas[top:top + resized_height, left:left + resized_width] = resized
    return canvas


def export_wmv(
    image: np.ndarray,
    eyes,
    mouth,
    output_path: str,
    duration: float = 4.0,
    fps: int = 24,
    ffmpeg: str = "ffmpeg",
    timeline=None,
    brow_regions=None,
) -> None:
    if duration <= 0:
        raise ValueError("مدت ویدئو باید بیشتر از صفر باشد.")
    if fps < 1:
        raise ValueError("نرخ فریم باید مثبت باشد.")

    width, height = OUTPUT_SIZE
    command = [
        ffmpeg, "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-an", "-c:v", "wmv2", "-b:v", "3M", "-pix_fmt", "yuv420p",
        "-vf", "scale=1000:1000",
        output_path,
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert process.stdin is not None
        frame_count = max(1, int(round(duration * fps)))
        for index in range(frame_count):
            values = timeline.evaluate(index).get("face", {}) if timeline is not None else None
            frame = render_frame(image, eyes, mouth, index / frame_count, values, brow_regions)
            process.stdin.write(fit_square(frame).tobytes())
        process.stdin.close()
        assert process.stderr is not None
        error = process.stderr.read().decode("utf-8", errors="replace")
        code = process.wait()
        if code:
            raise RuntimeError("FFmpeg WMV export failed: " + error[-1800:])
    except Exception:
        if process.poll() is None:
            process.kill()
        process.wait()
        raise
