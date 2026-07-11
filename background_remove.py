"""
Remove image backgrounds, compress, and export PNG / WebP (rembg / U2-Net).
"""

from __future__ import annotations

from io import BytesIO
from typing import Tuple

from PIL import Image

MAX_OUTPUT_SIDE = 2048
DEFAULT_WEBP_QUALITY = 82


def _load_rgba(image_bytes: bytes) -> Image.Image:
    if not image_bytes:
        raise ValueError('فایل خالی است')

    try:
        from rembg import remove
    except ImportError as e:
        raise RuntimeError(
            'کتابخانه rembg نصب نیست. اجرا کنید: pip install rembg onnxruntime'
        ) from e

    try:
        Image.open(BytesIO(image_bytes)).verify()
    except Exception as e:
        raise ValueError('فایل تصویر معتبر نیست') from e

    try:
        result = remove(image_bytes)
    except Exception as e:
        raise RuntimeError(f'خطا در حذف پس‌زمینه: {e}') from e

    return Image.open(BytesIO(result)).convert('RGBA')


def _fit_max_side(img: Image.Image, max_side: int) -> Image.Image:
    width, height = img.size
    longest = max(width, height)
    if longest <= max_side:
        return img
    scale = max_side / longest
    new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
    return img.resize(new_size, Image.Resampling.LANCZOS)


def to_png_bytes(img: Image.Image) -> bytes:
    out = BytesIO()
    img.save(out, format='PNG', optimize=True)
    return out.getvalue()


def to_webp_bytes(img: Image.Image, quality: int = DEFAULT_WEBP_QUALITY) -> bytes:
    q = max(1, min(100, int(quality)))
    fitted = _fit_max_side(img, MAX_OUTPUT_SIDE)
    out = BytesIO()
    fitted.save(out, format='WEBP', quality=q, method=6)
    return out.getvalue()


def remove_background(image_bytes: bytes) -> bytes:
    """Return PNG bytes with transparent background."""
    return to_png_bytes(_load_rgba(image_bytes))


def process_image(
    image_bytes: bytes,
    *,
    quality: int = DEFAULT_WEBP_QUALITY,
) -> Tuple[bytes, bytes]:
    """
    Remove background, then return (png_bytes, webp_bytes).
    WebP output is resized (max 2048px) and compressed.
    """
    rgba = _load_rgba(image_bytes)
    png_bytes = to_png_bytes(rgba)
    webp_bytes = to_webp_bytes(rgba, quality=quality)
    return png_bytes, webp_bytes
