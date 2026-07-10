"""
Extract text from Word (.docx) with Persian / UTF-8 support.
"""

from __future__ import annotations

from io import BytesIO
from typing import Tuple


def extract_text_from_docx(data: bytes) -> Tuple[str, int]:
    """
    Return (text, block_count).
    Uses python-docx; text is Unicode (Persian-safe).
    """
    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError(
            'کتابخانه python-docx نصب نیست. اجرا کنید: pip3 install python-docx'
        ) from exc

    doc = Document(BytesIO(data))
    parts = []

    for p in doc.paragraphs:
        t = (p.text or '').strip()
        if t:
            parts.append(t)

    # Tables
    for table in doc.tables:
        for row in table.rows:
            cells = []
            for cell in row.cells:
                ct = (cell.text or '').strip()
                if ct:
                    cells.append(ct)
            if cells:
                parts.append(' | '.join(cells))

    text = '\n\n'.join(parts).strip()
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    return text, len(parts)
