"""Thumbnail analysis: brightness, contrast, saturation, dominant colors, optional face detection.

Pillow + numpy are required. OpenCV (for face detection) is optional -- if it
isn't installed, face_count is left as None and the visual-hook score simply
skips that term rather than failing the whole pipeline.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np
import requests
from PIL import Image

try:
    import cv2

    _HAS_CV2 = True
except ImportError:  # pragma: no cover - exercised only when opencv is absent
    _HAS_CV2 = False

_FACE_CASCADE = None


def _get_face_cascade():
    global _FACE_CASCADE
    if _FACE_CASCADE is None and _HAS_CV2:
        path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _FACE_CASCADE = cv2.CascadeClassifier(path)
    return _FACE_CASCADE


@dataclass
class ThumbnailAnalysis:
    video_id: str
    width: int
    height: int
    brightness: float          # 0-255
    contrast: float            # stdev of luminance, 0-255
    saturation: float          # 0-255 (PIL HSV scale)
    warm_ratio: float          # fraction of pixels warm-toned (red/orange/yellow) vs cool
    dominant_colors: list[str] = field(default_factory=list)  # hex codes, most frequent first
    face_count: int | None = None  # None means face detection was unavailable
    visual_hook_score: int = 0


def synthesize_thumbnail_bytes(
    base_color: tuple[int, int, int], has_face: bool, size: tuple[int, int] = (640, 360)
) -> bytes:
    """Deterministically render a placeholder thumbnail for offline/demo runs.

    Used only by the --offline pipeline and tests, where no real thumbnail can
    be downloaded -- it exercises the exact same analyze_thumbnail() code path
    a live run would, just against a synthetic image instead of a real one.
    """
    image = Image.new("RGB", size, base_color)
    arr = np.array(image)
    # Add a gradient so brightness/contrast aren't perfectly flat.
    gradient = np.linspace(0, 40, size[0], dtype=np.uint8)
    arr = np.clip(arr.astype(int) + gradient[np.newaxis, :, np.newaxis], 0, 255).astype(np.uint8)
    image = Image.fromarray(arr)

    if has_face:
        # A simple skin-toned circle in the lower-third stands in for a face crop.
        from PIL import ImageDraw

        draw = ImageDraw.Draw(image)
        cx, cy, r = size[0] // 2, int(size[1] * 0.65), min(size) // 4
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(224, 172, 130))

    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def download_thumbnail(
    url: str, session: requests.Session | None = None, timeout: int = 20
) -> bytes:
    session = session or requests.Session()
    resp = session.get(url, timeout=timeout)
    resp.raise_for_status()
    return resp.content


def _dominant_colors(image: Image.Image, n: int = 5) -> list[str]:
    small = image.convert("RGB").resize((100, 100))
    quantized = small.quantize(colors=n, method=Image.MEDIANCUT)
    palette = quantized.getpalette()[: n * 3]
    counts = sorted(quantized.getcolors(), reverse=True)  # (count, palette_index)
    hex_colors = []
    for _, idx in counts:
        r, g, b = palette[idx * 3 : idx * 3 + 3]
        hex_colors.append(f"#{r:02x}{g:02x}{b:02x}")
    return hex_colors


def _detect_faces(image: Image.Image) -> int | None:
    if not _HAS_CV2:
        return None
    cascade = _get_face_cascade()
    if cascade is None or cascade.empty():
        return None
    gray = np.array(image.convert("L"))
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40))
    return int(len(faces))


def analyze_thumbnail(video_id: str, image_bytes: bytes) -> ThumbnailAnalysis:
    image = Image.open(io.BytesIO(image_bytes))
    image.load()
    rgb = image.convert("RGB")
    arr = np.asarray(rgb, dtype=np.float32)

    luminance = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    brightness = float(luminance.mean())
    contrast = float(luminance.std())

    hsv = np.asarray(rgb.convert("HSV"), dtype=np.float32)
    saturation = float(hsv[..., 1].mean())

    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    warm_mask = (r + g) > (2 * b)  # red/orange/yellow-leaning pixels
    warm_ratio = float(warm_mask.mean())

    analysis = ThumbnailAnalysis(
        video_id=video_id,
        width=rgb.width,
        height=rgb.height,
        brightness=round(brightness, 1),
        contrast=round(contrast, 1),
        saturation=round(saturation, 1),
        warm_ratio=round(warm_ratio, 3),
        dominant_colors=_dominant_colors(rgb),
        face_count=_detect_faces(rgb),
    )
    analysis.visual_hook_score = _score(analysis)
    return analysis


def aggregate_thumbnail_patterns(analyses: list[ThumbnailAnalysis]) -> dict:
    available = [a for a in analyses if a is not None]
    if not available:
        return {}
    n = len(available)
    with_faces = [a for a in available if a.face_count]
    return {
        "count": n,
        "avg_brightness": round(sum(a.brightness for a in available) / n, 1),
        "avg_contrast": round(sum(a.contrast for a in available) / n, 1),
        "avg_saturation": round(sum(a.saturation for a in available) / n, 1),
        "avg_warm_ratio": round(sum(a.warm_ratio for a in available) / n, 3),
        "pct_with_detected_face": round(100 * len(with_faces) / n, 1),
        "avg_visual_hook_score": round(sum(a.visual_hook_score for a in available) / n, 1),
        "face_detection_available": any(a.face_count is not None for a in available),
    }


def _score(a: ThumbnailAnalysis) -> int:
    score = 0
    # High contrast reads well as a small mobile-feed thumbnail.
    score += min(int(a.contrast / 60 * 30), 30)
    # Strong saturation stands out against a mostly-desaturated feed.
    score += min(int(a.saturation / 200 * 25), 25)
    # Warm palettes (red/orange/yellow) statistically pull more clicks.
    score += int(a.warm_ratio * 20)
    # A clear human face is one of the most reliable CTR drivers.
    if a.face_count:
        score += 20 if a.face_count == 1 else 15  # one clear face beats a crowd shot
    # Extreme darkness or blown-out brightness hurts feed visibility.
    if 40 <= a.brightness <= 220:
        score += 5
    return max(0, min(100, score))
