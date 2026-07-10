"""
Extract text from PDF with Persian / UTF-8 support.
"""

from __future__ import annotations

from typing import Tuple


def extract_text_from_pdf(data: bytes) -> Tuple[str, int]:
    """
    Return (text, page_count).
    Uses PyMuPDF for reliable Unicode (including Persian).
    """
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise RuntimeError(
            'کتابخانه PyMuPDF نصب نیست. اجرا کنید: pip3 install pymupdf'
        ) from exc

    doc = fitz.open(stream=data, filetype='pdf')
    try:
        parts = []
        for page in doc:
            page_text = page.get_text('text') or ''
            if page_text.strip():
                parts.append(page_text.strip())
        text = '\n\n'.join(parts).strip()
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        return text, doc.page_count
    finally:
        doc.close()
