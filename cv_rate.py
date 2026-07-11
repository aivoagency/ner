"""
CV vs job KPI matcher — rule-based scoring with Persian date and fuzzy text.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple, Union

try:
    import jdatetime
except ImportError:
    jdatetime = None

try:
    from rapidfuzz import fuzz
except ImportError:
    fuzz = None


def _norm_text(value: Any) -> str:
    if value is None:
        return ''
    text = str(value).strip()
    text = re.sub(r'\s+', ' ', text)
    return text


def _get_field(cv: dict, field: str) -> Union[Any, List[Any]]:
    if not field:
        return None

    if '.' not in field:
        return cv.get(field)

    head, tail = field.split('.', 1)
    value = cv.get(head)
    if not isinstance(value, list):
        if isinstance(value, dict):
            return _get_field(value, tail)
        return None

    collected = []
    for item in value:
        if isinstance(item, dict):
            if '.' in tail:
                sub = _get_field(item, tail)
                if isinstance(sub, list):
                    collected.extend(sub)
                elif sub is not None:
                    collected.append(sub)
            else:
                if tail in item and item[tail] is not None:
                    collected.append(item[tail])
    return collected


def _flatten_values(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        out = []
        for item in value:
            out.extend(_flatten_values(item))
        return out
    return [_norm_text(value)]


def jalali_age(birthday: Any, today: Optional[date] = None) -> Optional[int]:
    if jdatetime is None:
        raise RuntimeError('کتابخانه jdatetime نصب نیست. اجرا کنید: pip install jdatetime')

    text = _norm_text(birthday)
    if not text:
        return None

    parts = re.split(r'[/\-]', text)
    if len(parts) < 3:
        return None

    try:
        year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
        birth = jdatetime.date(year, month, day).togregorian()
    except (ValueError, TypeError):
        return None

    ref = today or date.today()
    age = ref.year - birth.year
    if (ref.month, ref.day) < (birth.month, birth.day):
        age -= 1
    return age


def _contains_any(text: str, needles: List[str], fuzzy: bool, threshold: int) -> bool:
    hay = _norm_text(text)
    if not hay:
        return False

    for needle in needles:
        n = _norm_text(needle)
        if not n:
            continue
        if n in hay:
            return True
        if fuzzy and fuzz is not None:
            if fuzz.partial_ratio(n, hay) >= threshold:
                return True
    return False


def _match_eq(actual: Any, expected: Any) -> bool:
    return _norm_text(actual).casefold() == _norm_text(expected).casefold()


def _match_in(actual_values: List[str], expected: List[Any]) -> bool:
    expected_norm = {_norm_text(v).casefold() for v in expected}
    for actual in actual_values:
        if _norm_text(actual).casefold() in expected_norm:
            return True
    return False


def _condition_met(cv: dict, when: Optional[dict]) -> bool:
    if not when:
        return True
    field = when.get('field', '')
    op = when.get('op') or when.get('operator') or 'eq'
    expected = when.get('value')
    if when.get('eq') is not None:
        expected = when.get('eq')
        op = 'eq'

    actual = _get_field(cv, field)
    values = _flatten_values(actual)
    if op == 'eq':
        return any(_match_eq(v, expected) for v in values) if values else _match_eq(actual, expected)
    if op == 'in':
        return _match_in(values, expected if isinstance(expected, list) else [expected])
    return False


def _evaluate_rule(cv: dict, rule: dict) -> Tuple[str, bool, str, Optional[Any]]:
    """
    Return (status, passed, detail, actual_display).
    status: pass | fail | skip
    """
    op = (rule.get('op') or rule.get('operator') or 'eq').strip().lower()
    field = rule.get('field', '')
    label = rule.get('label') or field or 'معیار'
    expected = rule.get('value')
    fuzzy = bool(rule.get('fuzzy', False))
    threshold = int(rule.get('fuzzy_threshold') or 72)

    if op == 'eq_if':
        if not _condition_met(cv, rule.get('when')):
            return 'skip', True, 'برای این رزومه اعمال نمی‌شود', None
        op = 'eq'

    actual = _get_field(cv, field)
    values = _flatten_values(actual)

    if op in ('eq', 'equals', 'equal'):
        actual_display = values[0] if values else _norm_text(actual)
        passed = _match_eq(actual_display, expected)
        detail = f'مقدار: {actual_display or "—"} · مورد انتظار: {expected}'
        return ('pass' if passed else 'fail'), passed, detail, actual_display

    if op == 'in':
        actual_display = '، '.join(v for v in values if v) or '—'
        expected_list = expected if isinstance(expected, list) else [expected]
        passed = _match_in(values, expected_list)
        detail = f'مقدار: {actual_display} · مورد انتظار: {" یا ".join(map(str, expected_list))}'
        return ('pass' if passed else 'fail'), passed, detail, actual_display

    if op == 'contains_any':
        actual_display = values[0] if values else _norm_text(actual)
        needles = expected if isinstance(expected, list) else [expected]
        passed = _contains_any(actual_display, needles, fuzzy=fuzzy, threshold=threshold)
        detail = f'مقدار: {actual_display or "—"} · باید شامل: {" یا ".join(map(str, needles))}'
        return ('pass' if passed else 'fail'), passed, detail, actual_display

    if op == 'max_age':
        age = jalali_age(values[0] if values else actual)
        max_age = int(expected)
        if age is None:
            return 'fail', False, 'تاریخ تولد نامعتبر یا خالی است', values[0] if values else actual
        passed = age <= max_age
        detail = f'سن: {age} سال · حداکثر مجاز: {max_age} سال'
        return ('pass' if passed else 'fail'), passed, detail, age

    if op == 'min_age':
        age = jalali_age(values[0] if values else actual)
        min_age = int(expected)
        if age is None:
            return 'fail', False, 'تاریخ تولد نامعتبر یا خالی است', values[0] if values else actual
        passed = age >= min_age
        detail = f'سن: {age} سال · حداقل مجاز: {min_age} سال'
        return ('pass' if passed else 'fail'), passed, detail, age

    return 'fail', False, f'عملگر ناشناخته: {op}', None


def _recommendation_for(rule: dict, detail: str) -> str:
    label = rule.get('label') or rule.get('field') or 'معیار'
    op = (rule.get('op') or rule.get('operator') or 'eq').strip().lower()
    expected = rule.get('value')

    if op == 'max_age':
        return f'سن متقاضی بالاتر از حد مجاز است؛ برای {label} متقاضی جوان‌تر بررسی کنید.'
    if op == 'contains_any':
        needles = expected if isinstance(expected, list) else [expected]
        return f'آدرس با مناطق هدف ({", ".join(map(str, needles))}) تطابق ندارد؛ اولویت با متقاضیان همان منطقه است.'
    if op == 'in':
        expected_list = expected if isinstance(expected, list) else [expected]
        return f'مدرک/شرط {label} با نیاز شغلی ({", ".join(map(str, expected_list))}) هم‌خوان نیست.'
    if op == 'eq_if':
        return f'شرط {label} برای این پروفایل رعایت نشده است.'
    return f'معیار {label} برآورده نشده است ({detail}).'


def extract_cv_record(payload: Any) -> dict:
    if isinstance(payload, list):
        if not payload:
            raise ValueError('لیست رزومه خالی است')
        payload = payload[0]
    if not isinstance(payload, dict):
        raise ValueError('فرمت رزومه نامعتبر است')

    if 'data' in payload and isinstance(payload['data'], list):
        if not payload['data']:
            raise ValueError('لیست data در رزومه خالی است')
        return payload['data'][0]
    return payload


def rate_cv(cv_payload: Any, job_kpi: dict) -> dict:
    if fuzz is None:
        raise RuntimeError('کتابخانه rapidfuzz نصب نیست. اجرا کنید: pip install rapidfuzz')
    if jdatetime is None:
        raise RuntimeError('کتابخانه jdatetime نصب نیست. اجرا کنید: pip install jdatetime')

    cv = extract_cv_record(cv_payload)
    criteria = job_kpi.get('criteria') or job_kpi.get('rules') or []
    if not criteria:
        raise ValueError('معیارهای شغلی (criteria) تعریف نشده است')

    position = _norm_text(job_kpi.get('position') or job_kpi.get('job_position') or cv.get('job_position') or 'موقعیت شغلی')

    breakdown = []
    earned = 0.0
    applicable_weight = 0.0
    reasons = []
    recommendations = []

    for idx, rule in enumerate(criteria):
        weight = float(rule.get('weight') or 0)
        if weight <= 0:
            weight = 100 / len(criteria)

        label = rule.get('label') or rule.get('field') or f'معیار {idx + 1}'
        status, passed, detail, actual = _evaluate_rule(cv, rule)

        item = {
            'label': label,
            'field': rule.get('field'),
            'weight': weight,
            'status': status,
            'passed': passed,
            'detail': detail,
            'score': 0.0,
        }

        if status == 'skip':
            item['detail'] = detail
            breakdown.append(item)
            continue

        applicable_weight += weight
        score = weight if passed else 0.0
        item['score'] = round(score, 2)
        earned += score
        breakdown.append(item)

        if passed:
            reasons.append(f'+ {label}: {detail}')
        else:
            reasons.append(f'- {label}: {detail}')
            recommendations.append(_recommendation_for(rule, detail))

    rank = round((earned / applicable_weight) * 100, 1) if applicable_weight else 0.0

    applicant = _norm_text(cv.get('name')) + (' ' + _norm_text(cv.get('last_name')) if cv.get('last_name') else '')
    applicant = applicant.strip() or 'متقاضی'

    summary = (
        f'امتیاز تطابق {applicant} با موقعیت «{position}»: {rank} از ۱۰۰.'
        if rank >= 50
        else f'تطابق ضعیف ({rank}/100) برای «{position}» — بیشتر معیارها برآورده نشده‌اند.'
    )

    if not recommendations and rank >= 85:
        recommendations.append('پروفایل بسیار مناسب است؛ برای مصاحبه اولویت‌دار دعوت کنید.')
    elif not recommendations and rank >= 60:
        recommendations.append('پروفایل قابل قبول است؛ مصاحبه اولیه پیشنهاد می‌شود.')
    elif rank < 50:
        recommendations.append('در صورت کمبود متقاضی، فقط به‌عنوان گزینه ذخیره در نظر بگیرید.')

    return {
        'success': True,
        'rank': rank,
        'position': position,
        'applicant': applicant.strip(),
        'summary': summary,
        'reasons': reasons,
        'recommendations': recommendations,
        'breakdown': breakdown,
        'matched_weight': round(earned, 2),
        'total_weight': round(applicable_weight, 2),
    }
