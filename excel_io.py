"""
Excel backup / restore helpers (UTF-8 / Persian-safe via openpyxl).
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font


FAQ_HEADERS = ['title', 'value', 'category', 'faq_key', 'id']
CONV_HEADERS = ['id', 'title', 'created_at', 'updated_at']
MSG_HEADERS = ['id', 'conversation_id', 'role', 'content', 'faq_key', 'created_at']
Q_HEADERS = ['id', 'question', 'answer', 'faq_key', 'success', 'asked_at']


def _write_sheet(wb: Workbook, name: str, headers: List[str], rows: List[Dict[str, Any]]):
    ws = wb.create_sheet(title=name)
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in rows:
        ws.append([row.get(h) for h in headers])


def export_all_to_excel(db) -> bytes:
    """Export faqs, conversations, messages, questions to .xlsx bytes."""
    wb = Workbook()
    # remove default sheet
    default = wb.active
    wb.remove(default)

    faqs = db.get_all_faqs()
    _write_sheet(
        wb,
        'faqs',
        FAQ_HEADERS,
        [
            {
                'id': f.get('id'),
                'faq_key': f.get('faq_key'),
                'title': f.get('title'),
                'value': f.get('value'),
                'category': f.get('category') or 'عمومی',
            }
            for f in faqs
        ],
    )

    conversations = db.list_conversations()
    _write_sheet(wb, 'conversations', CONV_HEADERS, conversations)

    messages: List[Dict[str, Any]] = []
    for conv in conversations:
        messages.extend(db.get_messages(conv['id']))
    _write_sheet(wb, 'messages', MSG_HEADERS, messages)

    questions = db.get_question_history(limit=100000)
    # normalize keys
    q_rows = []
    for q in questions:
        q_rows.append({
            'id': q.get('id'),
            'question': q.get('question'),
            'answer': q.get('answer'),
            'faq_key': q.get('faq_key') or q.get('job_key'),
            'success': q.get('success'),
            'asked_at': q.get('asked_at'),
        })
    _write_sheet(wb, 'questions', Q_HEADERS, q_rows)

    # README sheet
    info = wb.create_sheet(title='_info', index=0)
    info['A1'] = 'NER FAQ backup'
    info['A2'] = f'exported_at: {datetime.utcnow().isoformat()}Z'
    info['A3'] = 'Import FAQ: use sheet "faqs" with columns title, value, category'
    info['A4'] = 'title = label only; value = NER text + answer; category = filter'

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _sheet_to_dicts(ws) -> List[Dict[str, Any]]:
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h).strip().lower() if h is not None else '' for h in rows[0]]
    # Persian header aliases
    aliases = {
        'عنوان': 'title',
        'مقدار': 'value',
        'دسته': 'category',
        'کتگوری': 'category',
        'category': 'category',
        'title': 'title',
        'value': 'value',
        'faq_key': 'faq_key',
        'id': 'id',
    }
    mapped = [aliases.get(h, h) for h in headers]
    out = []
    for row in rows[1:]:
        if row is None or all(c is None or str(c).strip() == '' for c in row):
            continue
        item = {}
        for i, key in enumerate(mapped):
            if not key or i >= len(row):
                continue
            val = row[i]
            item[key] = '' if val is None else str(val).strip()
        out.append(item)
    return out


def import_faqs_from_excel(data: bytes, db, mode: str = 'append') -> Dict[str, Any]:
    """
    Import FAQs from Excel.
    mode:
      - append: add new rows (skip duplicate faq_key)
      - replace: delete all faqs then import
    Expected sheet name "faqs" or first sheet.
    Required columns: title, value. Optional: category, faq_key
    """
    wb = load_workbook(BytesIO(data), read_only=True, data_only=True)
    if 'faqs' in wb.sheetnames:
        ws = wb['faqs']
    else:
        ws = wb[wb.sheetnames[0]]

    rows = _sheet_to_dicts(ws)
    wb.close()

    if not rows:
        return {'success': False, 'message': 'ردیفی برای ایمپورت پیدا نشد', 'imported': 0, 'skipped': 0}

    if mode == 'replace':
        # wipe faqs
        conn = db.get_connection()
        cur = conn.cursor()
        cur.execute('DELETE FROM faqs')
        conn.commit()
        conn.close()

    imported = 0
    skipped = 0
    errors: List[str] = []

    for i, row in enumerate(rows, start=2):
        title = (row.get('title') or '').strip()
        value = (row.get('value') or '').strip()
        category = (row.get('category') or 'عمومی').strip() or 'عمومی'
        faq_key = (row.get('faq_key') or '').strip() or None

        if not title or not value:
            skipped += 1
            errors.append(f'ردیف {i}: عنوان یا مقدار خالی')
            continue

        result = db.add_faq(title=title, value=value, category=category, faq_key=faq_key)
        if result.get('success'):
            imported += 1
        else:
            skipped += 1
            errors.append(f'ردیف {i}: {result.get("message", "رد شد")}')

    return {
        'success': True,
        'imported': imported,
        'skipped': skipped,
        'errors': errors[:20],
        'mode': mode,
    }


def make_faq_template() -> bytes:
    """Empty FAQ import template."""
    wb = Workbook()
    ws = wb.active
    ws.title = 'faqs'
    ws.append(['title', 'value', 'category'])
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.append(['نمونه عنوان', 'متن مقدار برای NER و پاسخ', 'عمومی'])
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
