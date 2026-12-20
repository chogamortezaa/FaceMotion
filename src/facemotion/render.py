from __future__ import annotations

import cv2
import numpy as np


def render_frame(image: np.ndarray, eye_regions: list[tuple[int, int, int, int]],
                 mouth_region: tuple[int, int, int, int] | None, phase: float) -> np.ndarray:
    """Render a deliberately simple stylized blink/mouth-open frame."""
    frame = image.copy()
    h, w = frame.shape[:2]
    blink = max(0.0, min(1.0, (np.cos(phase * 2.0 * np.pi) + 0.75) / 1.75))
    for x, y, rw, rh in eye_regions:
        if blink > 0.15:
            y0, y1 = max(0, y - max(2, rh // 2)), max(0, y)
            sample = frame[y0:y1, max(0, x):min(w, x + rw)]
            skin = tuple(int(v) for v in np.median(sample.reshape(-1, 3), axis=0)) if sample.size else (170, 170, 170)
            cover_h = max(1, int(rh * blink))
            cv2.rectangle(frame, (x, y + rh // 2 - cover_h // 2),
                          (min(w - 1, x + rw), min(h - 1, y + rh // 2 + cover_h // 2)),
                          skin, -1, cv2.LINE_AA)
            cv2.line(frame, (x, y + rh // 2), (min(w - 1, x + rw), y + rh // 2),
                     (55, 45, 40), max(1, rh // 12), cv2.LINE_AA)
    if mouth_region:
        x, y, rw, rh = mouth_region
        openness = 0.12 + 0.38 * (0.5 + 0.5 * np.sin(phase * 2.0 * np.pi))
        mh = max(2, int(rh * openness))
        center = (x + rw // 2, y + rh // 2)
        cv2.ellipse(frame, center, (max(2, rw // 2), mh), 0, 0, 360, (35, 25, 30), -1, cv2.LINE_AA)
    return frame


def export_wmv(image: np.ndarray, eyes, mouth, output_path: str, duration: float = 4.0,
               fps: int = 24, ffmpeg: str = "ffmpeg") -> None:
    import subprocess
    h, w = image.shape[:2]
    command = [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
               "-r", str(fps), "-i", "-", "-an", "-c:v", "wmv2", "-b:v", "3M",
               "-pix_fmt", "yuv420p", output_path]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for index in range(max(1, int(duration * fps))):
            frame = render_frame(image, eyes, mouth, index / max(1, int(duration * fps)))
            process.stdin.write(frame.tobytes())
        process.stdin.close()
        error = process.stderr.read().decode("utf-8", errors="replace")
        code = process.wait()
        if code:
            raise RuntimeError("FFmpeg WMV export failed: " + error[-1800:])
    except Exception:
        if process.poll() is None:
            process.kill()
        raise
