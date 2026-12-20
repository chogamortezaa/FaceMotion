from __future__ import annotations

import subprocess
import math
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QImage, QPainter, QPen, QBrush, QColor

OUTPUT_SIZE = (1000, 1000)


def render_frame(image: QImage, eye_regions, mouth_region, phase: float,
                 animation_values: dict | None = None, brow_regions=None, components=None) -> QImage:
    """Render simple facial animation with Qt; the source background stays untouched."""
    frame = image.convertToFormat(QImage.Format.Format_RGB32).copy()
    painter = QPainter(frame)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    values = animation_values or {}
    face_values = values.get("face", values) if isinstance(values, dict) else {}
    cycle = phase % 1.0
    blink = max(0.0, 1.0 - abs(cycle - 0.05) / 0.05)
    if isinstance(face_values.get("blink"), (int, float)):
        blink = max(0.0, min(1.0, float(face_values["blink"])))

    for x, y, w, h in eye_regions:
        rect = QRectF(x, y, w, h)
        if blink > 0.01 and w > 0 and h > 0:
            skin = frame.pixelColor(max(0, min(frame.width()-1, x+w//2)),
                                    max(0, min(frame.height()-1, y+h//2)))
            lid_h = max(1, int(h * blink))
            lid = QRectF(x, y + (h-lid_h)/2, w, lid_h)
            painter.fillRect(lid, skin)
            painter.setPen(QPen(QColor(55,45,40), max(1, h//12)))
            painter.drawLine(QPointF(x, y+h/2), QPointF(x+w, y+h/2))
        if "iris_x" in face_values or "iris_y" in face_values:
            ix = max(-1.0, min(1.0, float(face_values.get("iris_x", 0))))
            iy = max(-1.0, min(1.0, float(face_values.get("iris_y", 0))))
            radius = max(2, min(w,h)//5)
            cx, cy = x+w/2+ix*w/4, y+h/2+iy*h/4
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(190,135,55))
            painter.drawEllipse(QPointF(cx,cy), radius, radius)
            painter.setBrush(QColor(25,20,18))
            painter.drawEllipse(QPointF(cx,cy), max(1,radius/2), max(1,radius/2))

    expression = face_values.get("brow_expression", "normal")
    for x,y,w,h in brow_regions or []:
        mid=y+h/2
        if expression == "angry":
            start,end=QPointF(x,mid-h/3),QPointF(x+w,mid+h/3)
        elif expression == "sad":
            start,end=QPointF(x,mid+h/3),QPointF(x+w,mid-h/3)
        else:
            start,end=QPointF(x,mid),QPointF(x+w,mid)
        painter.setPen(QPen(QColor(45,35,30),max(2,h//3),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        painter.drawLine(start,end)

    if mouth_region:
        x,y,w,h=mouth_region
        openness=0.10+0.42*(0.5-0.5*math.cos(phase*2.0*math.pi))
        if isinstance(face_values.get("mouth_open"),(int,float)):
            openness=0.04+0.55*max(0.0,min(1.0,float(face_values["mouth_open"])))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(35,25,30))
        painter.drawEllipse(QRectF(x,y+h*(1-openness)/2,w,h*openness))
    # Draw editable vector parts into the actual rendered frame, including per-part keyframes.
    if components:
        from .components import GraphicComponent, ComponentItem
        for raw in components:
            component = GraphicComponent.from_dict(raw) if isinstance(raw, dict) else raw
            props = values.get(component.id, {}) if isinstance(values, dict) else {}
            x = float(props.get("x", component.x))
            y = float(props.get("y", component.y))
            width = max(2.0, float(props.get("width", component.width)))
            height = max(2.0, float(props.get("height", component.height)))
            rotation = float(props.get("rotation", component.rotation))
            if "color" in props:
                component.color = str(props["color"])
            component.width, component.height = width, height
            item = ComponentItem(component)
            item.animation = props
            painter.save()
            painter.translate(x + width / 2, y + height / 2)
            painter.rotate(rotation)
            painter.translate(-width / 2, -height / 2)
            item.paint(painter, None)
            painter.restore()
    painter.end()
    return frame


def fit_square(frame: QImage, size: int = 1000) -> QImage:
    if size < 1 or frame.isNull():
        raise ValueError("تصویر ورودی یا اندازه خروجی معتبر نیست.")
    scaled=frame.scaled(size,size,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
    canvas=QImage(size,size,QImage.Format.Format_RGB888)
    canvas.fill(QColor(0,0,0))
    painter=QPainter(canvas)
    painter.drawImage((size-scaled.width())//2,(size-scaled.height())//2,scaled)
    painter.end()
    return canvas


def export_wmv(image: QImage, eyes, mouth, output_path: str, duration: float=4.0,
               fps: int=24, ffmpeg: str="ffmpeg", timeline=None, brow_regions=None, components=None) -> None:
    if duration <= 0 or fps < 1:
        raise ValueError("مدت ویدئو و نرخ فریم باید مثبت باشند.")
    width,height=OUTPUT_SIZE
    command=[ffmpeg,"-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}",
             "-r",str(fps),"-i","-","-an","-c:v","wmv2","-b:v","3M",
             "-pix_fmt","yuv420p",output_path]
    process=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        assert process.stdin is not None
        count=max(1,int(round(duration*fps)))
        for index in range(count):
            values=timeline.evaluate(index) if timeline is not None else None
            frame=fit_square(render_frame(image,eyes,mouth,index/count,values,brow_regions,components))
            process.stdin.write(frame.bits().tobytes())
        process.stdin.close()
        assert process.stderr is not None
        error=process.stderr.read().decode("utf-8",errors="replace")
        code=process.wait()
        if code:
            raise RuntimeError("FFmpeg WMV export failed: "+error[-1800:])
    except Exception:
        if process.poll() is None: process.kill()
        process.wait()
        raise
