from cv_rate import rate_cv

cv = {
    'data': [{
        'name': 'آذین',
        'last_name': 'طریقیان',
        'gender': 'زن',
        'marraige': 'مجرد',
        'birthday': '1379/01/28',
        'address': 'تبریز؛ میرداماد',
        'educations': [{'stage': 'کارشناسی'}],
        'job_position': 'حسابدار',
    }],
}

kpi = {
    'position': 'حسابدار',
    'criteria': [
        {'label': 'جنسیت', 'field': 'gender', 'op': 'eq', 'value': 'زن', 'weight': 15},
        {'label': 'تأهل', 'field': 'marraige', 'op': 'eq', 'value': 'مجرد', 'weight': 10},
        {'label': 'سن', 'field': 'birthday', 'op': 'max_age', 'value': 25, 'weight': 15},
        {'label': 'مدرک', 'field': 'educations.stage', 'op': 'in',
         'value': ['کارشناسی ارشد', 'دکتری'], 'weight': 20},
        {'label': 'آدرس', 'field': 'address', 'op': 'contains_any',
         'value': ['ولیعصر', 'ایل گلی'], 'weight': 25, 'fuzzy': True},
        {'label': 'خدمت', 'field': 'military_service_status', 'op': 'eq_if',
         'when': {'field': 'gender', 'eq': 'مرد'}, 'value': 'پایان خدمت', 'weight': 15},
    ],
}

result = rate_cv(cv, kpi)
print('rank', result['rank'])
print('summary', result['summary'])
print('recommendations', len(result['recommendations']))
