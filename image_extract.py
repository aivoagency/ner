"""
Extract text from images via OCR with Persian / UTF-8 support (Tesseract CLI).
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Tuple

TESSDATA_DIR = Path(__file__).resolve().parent / 'tessdata'


def _available_langs() -> set:
    langs = set()
    if TESSDATA_DIR.is_dir():
        for p in TESSDATA_DIR.glob('*.traineddata'):
            langs.add(p.stem)
    return langs


def _pick_lang() -> str:
    langs = _available_langs()
    if 'fas' in langs and 'eng' in langs:
        return 'fas+eng'
    if 'fas' in langs:
        return 'fas'
    return 'eng'


def extract_text_from_image(data: bytes) -> Tuple[str, str]:
    """
    Return (text, lang_used).
    Uses system `tesseract` with project tessdata (fas+eng) for Persian UTF-8.
    """
    if not shutil.which('tesseract'):
        raise RuntimeError(
            'Tesseract نصب نیست. روی macOS: brew install tesseract'
        )

    try:
        from PIL import Image, ImageOps, ImageFilter
    except ImportError as exc:
        raise RuntimeError(
            'کتابخانه Pillow نصب نیست. اجرا کنید: pip3 install Pillow'
        ) from exc

    try:
        img = Image.open(BytesIO(data))
    except Exception as exc:
        raise ValueError(f'فایل تصویر نامعتبر است: {exc}') from exc

    if img.mode not in ('RGB', 'L'):
        img = img.convert('RGB')

    gray = ImageOps.autocontrast(img.convert('L'))
    gray = gray.filter(ImageFilter.SHARPEN)

    lang = _pick_lang()
    work_dir = Path(__file__).resolve().parent / 'ocr_tmp'
    work_dir.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory(dir=str(work_dir)) as tmp:
        tmp_path = Path(tmp)
        img_path = tmp_path / 'input.png'
        out_base = tmp_path / 'out'
        gray.save(img_path, format='PNG')

        cmd = [
            'tesseract',
            str(img_path),
            str(out_base),
            '-l',
            lang,
            '--psm',
            '6',
        ]
        if TESSDATA_DIR.is_dir() and any(TESSDATA_DIR.glob('*.traineddata')):
            cmd.extend(['--tessdata-dir', str(TESSDATA_DIR)])

        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        out_file = Path(str(out_base) + '.txt')
        if proc.returncode != 0 or not out_file.exists():
            err = (proc.stderr or proc.stdout or '').strip()
            raise RuntimeError(f'خطا در OCR: {err or proc.returncode}')

        text = out_file.read_text(encoding='utf-8', errors='replace')

    text = text.replace('\r\n', '\n').replace('\r', '\n').strip()
    return text, lang
