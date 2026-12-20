# FaceMotion

A lightweight Windows desktop tool for creating simple facial animations from a single portrait.

## First milestone
- Load a portrait image.
- Define eye and mouth regions manually.
- Preview a simple blink and mouth-open animation.
- Export a video as **WMV** through FFmpeg.

## Requirements
- Windows 10/11 x64
- Python 3.11+
- FFmpeg available on PATH (WMV export)

## Development
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[dev]
python -m facemotion
```

WMV export requires an FFmpeg build with WMV2 and WMAv2 encoders. The application checks encoder availability before exporting.

## Status
Early MVP scaffold. Facial region editing and preview are the first implementation milestone; automatic face tracking, refined inpainting, audio-driven lip sync and installer packaging are planned.
