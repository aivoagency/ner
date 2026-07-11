"""
Sales prediction from order JSON — pandas aggregation + sklearn linear trend.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

try:
    import numpy as np
    import pandas as pd
except ImportError:
    np = None
    pd = None

try:
    from sklearn.linear_model import LinearRegression
except ImportError:
    LinearRegression = None

try:
    import jdatetime
except ImportError:
    jdatetime = None


HORIZON_DAYS = {'3months': 92, '1year': 365}
MIN_POINTS_MONTHLY = 2
MIN_POINTS_DAILY = 7

METHOD_LABELS = {
    'weighted_trend': 'روند وزن‌دار ماه‌های اخیر (بدون فصلی سال‌به‌سال)',
    'linear_regression': 'رگرسیون خطی (scikit-learn LinearRegression)',
    'mean': 'میانگین ماهانه (Fallback)',
}

JALALI_MONTHS = (
    'فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
    'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند',
)

WEEK_ORDINALS = ('اول', 'دوم', 'سوم', 'چهارم', 'پنجم', 'ششم')
FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹'


def _to_fa_digits(value) -> str:
    return ''.join(FA_DIGITS[int(c)] if c.isdigit() else c for c in str(value))


def _fmt_jalali_day(ts) -> str:
    ymd = pd.Timestamp(ts).strftime('%Y-%m-%d')
    return _to_fa_digits(_jalali_day_label(ymd))


def _fmt_jalali_month(ym: str) -> str:
    return _to_fa_digits(_jalali_month_label(ym))


def _fmt_jalali_periods(periods: List[str], period_col: str = 'month') -> str:
    if period_col == 'month':
        return '، '.join(_fmt_jalali_month(p) for p in periods)
    return '، '.join(_fmt_jalali_day(p) for p in periods)


def _jalali_month_label(ym: str) -> str:
    """Gregorian YYYY-MM → Persian month label e.g. فروردین ۱۴۰۵"""
    if jdatetime is None:
        return ym
    try:
        y, m = [int(x) for x in str(ym).split('-')[:2]]
        jd = jdatetime.date.fromgregorian(year=y, month=m, day=15)
        return f'{JALALI_MONTHS[jd.month - 1]} {jd.year}'
    except Exception:
        return ym


def _jalali_from_ts(ts) -> Optional[Any]:
    if jdatetime is None:
        return None
    try:
        t = pd.Timestamp(ts)
        return jdatetime.date.fromgregorian(year=t.year, month=t.month, day=t.day)
    except Exception:
        return None


def _jalali_day_label(ymd: str) -> str:
    jd = _jalali_from_ts(ymd)
    if not jd:
        return ymd
    return f'{jd.day} {JALALI_MONTHS[jd.month - 1]} {jd.year}'


def _jalali_day_short(ymd: str) -> str:
    jd = _jalali_from_ts(ymd)
    if not jd:
        return ymd
    return f'{jd.day} {JALALI_MONTHS[jd.month - 1]}'


def _jalali_week_label(week_start: str) -> str:
    jd = _jalali_from_ts(week_start)
    if not jd:
        return week_start
    try:
        from datetime import date, timedelta
        first_g = jdatetime.date(jd.year, jd.month, 1).togregorian()
        sat = date(first_g.year, first_g.month, first_g.day)
        while sat.weekday() != 5:  # Saturday
            sat += timedelta(days=1)
        ws = jd.togregorian()
        target = date(ws.year, ws.month, ws.day)
        week_num = 1
        while sat < target:
            sat += timedelta(days=7)
            week_num += 1
        week_idx = min(max(week_num, 1), len(WEEK_ORDINALS)) - 1
        ordinal = WEEK_ORDINALS[week_idx]
        return f'هفته {ordinal} {JALALI_MONTHS[jd.month - 1]}'
    except Exception:
        return week_start


def _jalali_month_short(ym: str) -> str:
    if jdatetime is None:
        return ym
    try:
        y, m = [int(x) for x in str(ym).split('-')[:2]]
        jd = jdatetime.date.fromgregorian(year=y, month=m, day=1)
        return f'{JALALI_MONTHS[jd.month - 1][:3]} {jd.year}'
    except Exception:
        return ym


def _add_days(ymd: str, n: int) -> str:
    return (pd.Timestamp(ymd) + pd.Timedelta(days=n)).strftime('%Y-%m-%d')


def _add_weeks(week_start: str, n: int) -> str:
    return (pd.Timestamp(week_start) + pd.Timedelta(weeks=n)).strftime('%Y-%m-%d')


def _method_label(method: str) -> str:
    return METHOD_LABELS.get(method, method or 'نامشخص')


def _method_description(method: str, r2: Optional[float], months_used: Optional[int] = None) -> str:
    if method == 'weighted_trend':
        base = (
            'پیش‌بینی از چند ماه اخیر موجود محاسبه می‌شود؛ ماه‌های بدون فروش (مثل فوریه) '
            'نادیده گرفته می‌شوند و وابستگی «هر خرداد = خرداد سال قبل» فرض نمی‌شود. '
            'ماه‌های نزدیک‌تر به امروز وزن بیشتری دارند و روند خطی روی تقویم واقعی برازش داده می‌شود.'
        )
        if months_used:
            base += f' تعداد ماه‌های دارای داده: {months_used}.'
        if r2 is not None:
            base += f' ضریب تعیین (R²) = {r2:.2f}.'
        return base
    if method == 'linear_regression':
        base = 'روند فروش ماهانه با رگرسیون خطی scikit-learn برازش داده می‌شود و ماه‌های آینده از امتداد همان خط تخمین زده می‌شوند.'
        if r2 is not None:
            base += f' ضریب تعیین (R²) = {r2:.2f}.'
        return base
    return 'به‌دلیل کمبود داده ماهانه، میانگین وزن‌دار ماه‌های موجود برای پیش‌بینی استفاده شده است.'


def _require_libs() -> None:
    if pd is None or np is None:
        raise RuntimeError('pandas/numpy نصب نیست. اجرا کنید: pip install pandas numpy scikit-learn')
    if LinearRegression is None:
        raise RuntimeError('scikit-learn نصب نیست. اجرا کنید: pip install scikit-learn')


def _to_float(value: Any) -> float:
    if value is None or value == '':
        return 0.0
    try:
        return float(str(value).replace(',', '').strip())
    except (TypeError, ValueError):
        return 0.0


def _to_int(value: Any) -> int:
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return 1


def _parse_dt(value: Any) -> Optional[pd.Timestamp]:
    if not value:
        return None
    try:
        return pd.to_datetime(value, utc=True).tz_convert(None)
    except Exception:
        return None


def _staff_name(row: dict) -> str:
    staff = row.get('staff') or {}
    first = (staff.get('first_name') or '').strip()
    last = (staff.get('last_name') or '').strip()
    name = f'{first} {last}'.strip()
    return name or 'نامشخص'


def _customer_name(row: dict) -> str:
    first = (row.get('first_name') or '').strip()
    last = (row.get('last_name') or '').strip()
    phone = (row.get('phone_number') or '').strip()
    name = f'{first} {last}'.strip()
    if name and phone:
        return f'{name} ({phone})'
    return name or phone or 'نامشخص'


def _product_label(prod: dict) -> str:
    barcode = (prod.get('barcode') or '').strip()
    attrs = prod.get('attrebutes') or prod.get('attributes') or ''
    if isinstance(attrs, str):
        attrs = attrs.strip()
        try:
            parsed = json.loads(attrs)
            if isinstance(parsed, dict):
                color = parsed.get('color') or ''
                size = parsed.get('size')
                parts = [p for p in (color, f'سایز {size}' if size else '') if p]
                if parts:
                    return f'{barcode} — {" ".join(parts)}' if barcode else ' '.join(parts)
        except json.JSONDecodeError:
            if attrs:
                return f'{barcode} — {attrs}' if barcode else attrs
    return barcode or 'محصول نامشخص'


def extract_orders(payload: Any) -> List[dict]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if isinstance(payload.get('data'), list):
            return payload['data']
        if payload.get('id'):
            return [payload]
    raise ValueError('فرمت JSON فروش نامعتبر است — آرایه data یا لیست سفارش‌ها لازم است')


def _orders_to_frames(orders: List[dict]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    order_rows = []
    product_rows = []

    for order in orders:
        status = (order.get('order_status') or '').strip()
        if status and status != 'نهایی':
            continue

        dt = _parse_dt(order.get('date_created') or order.get('date'))
        if dt is None:
            continue

        final_price = _to_float(order.get('final_price') or order.get('price'))
        price = _to_float(order.get('price'))
        discount = _to_float(order.get('discount'))
        branch = (order.get('branch') or 'نامشخص').strip()
        method = (order.get('method') or '').strip()
        staff = _staff_name(order)
        customer = _customer_name(order)

        order_rows.append({
            'order_id': order.get('id'),
            'date': dt.normalize(),
            'month': dt.to_period('M').strftime('%Y-%m'),
            'final_price': final_price,
            'price': price,
            'discount': discount,
            'branch': branch,
            'method': method,
            'staff': staff,
            'customer': customer,
        })

        products = order.get('products') or []
        if not isinstance(products, list):
            continue
        for prod in products:
            if not isinstance(prod, dict):
                continue
            qty = max(1, _to_int(prod.get('quantity')))
            unit = _to_float(prod.get('price'))
            product_rows.append({
                'order_id': order.get('id'),
                'date': dt.normalize(),
                'month': dt.to_period('M').strftime('%Y-%m'),
                'branch': branch,
                'staff': staff,
                'customer': customer,
                'product': _product_label(prod),
                'barcode': (prod.get('barcode') or '').strip(),
                'quantity': qty,
                'revenue': unit * qty if unit else (final_price / max(len(products), 1)),
            })

    orders_df = pd.DataFrame(order_rows)
    products_df = pd.DataFrame(product_rows)
    return orders_df, products_df


def _add_months(ym: str, n: int) -> str:
    ts = pd.Period(ym, freq='M') + n
    return ts.strftime('%Y-%m')


def _period_to_index(period: str, period_col: str) -> int:
    if period_col == 'month':
        return int(pd.Period(period, freq='M').ordinal)
    return int(pd.Timestamp(period).toordinal())


def _index_to_period(index: int, period_col: str) -> str:
    if period_col == 'month':
        return str(pd.Period(index, freq='M'))
    return pd.Timestamp.fromordinal(index).strftime('%Y-%m-%d')


def _advance_period(period: str, steps: int, period_col: str, add_period_fn) -> str:
    if period_col == 'month':
        return _add_months(period, steps)
    return add_period_fn(period, steps)


def _weighted_recent_mean(values: np.ndarray, weights: np.ndarray, last_n: int = 3) -> float:
    if len(values) == 0:
        return 0.0
    n = min(last_n, len(values))
    v = values[-n:]
    w = weights[-n:]
    w_sum = float(w.sum()) or 1.0
    return float(np.dot(v, w) / w_sum)


def _forecast_bounds(y: np.ndarray, weights: np.ndarray) -> dict:
    """Sensible lower/upper guardrails so forecasts do not collapse to zero."""
    recent_avg = _weighted_recent_mean(y, weights, last_n=min(3, len(y)))
    hist_min = float(np.min(y))
    hist_max = float(np.max(y))
    last_val = float(y[-1])
    floor = max(
        hist_min * 0.4,
        recent_avg * 0.35,
        last_val * 0.55,
    )
    # Never force above recent average when trend is falling hard
    floor = min(floor, recent_avg * 0.95)
    ceiling = max(hist_max * 1.15, recent_avg * 1.25)
    return {
        'floor': floor,
        'ceiling': ceiling,
        'recent_avg': recent_avg,
        'last_val': last_val,
        'hist_min': hist_min,
    }


def _forecast_series(
    monthly: pd.DataFrame,
    value_col: str,
    horizon_months: int,
    period_col: str = 'month',
    add_period_fn=None,
) -> Tuple[List[dict], dict]:
    """
    Forecast using weighted trend on real calendar periods.
    Missing months (e.g. no February) are skipped — only months with sales count.
    No year-over-year seasonality; recent months weigh more.
    """
    if add_period_fn is None:
        add_period_fn = _add_months
    meta = {
        'method': 'mean',
        'confidence': 'low',
        'r2': None,
        'points': 0,
        'months_used': [],
        'gaps_ignored': True,
    }

    if monthly.empty or value_col not in monthly.columns:
        return [], meta

    series = monthly.groupby(period_col, as_index=False)[value_col].sum().sort_values(period_col)
    periods = series[period_col].astype(str).tolist()
    meta['points'] = len(series)
    meta['months_used'] = periods

    y = series[value_col].astype(float).values
    n = len(y)
    if n == 0:
        return [], meta

    weights = np.exp(np.linspace(-1.2, 0.0, n))
    last_period = periods[-1]
    last_index = _period_to_index(last_period, period_col)
    last_val = float(y[-1])
    recent_avg = _weighted_recent_mean(y, weights, last_n=3)

    if n < MIN_POINTS_MONTHLY:
        avg = _weighted_recent_mean(y, weights, last_n=n)
        forecasts = [
            {
                'month': _advance_period(last_period, i, period_col, add_period_fn),
                'value': round(avg, 0),
                'type': 'forecast',
            }
            for i in range(1, horizon_months + 1)
        ]
        meta['reason'] = (
            f'فقط {n} ماه داده موجود است؛ پیش‌بینی از میانگین وزن‌دار همان ماه‌ها '
            f'({_fmt_jalali_periods(periods, period_col)}) بدون نیاز به ماه‌های خالی.'
        )
        meta['floor'] = round(avg * 0.85, 0)
        return forecasts, meta

    X = np.array([_period_to_index(p, period_col) for p in periods], dtype=float).reshape(-1, 1)
    model = LinearRegression()
    model.fit(X, y, sample_weight=weights)
    r2 = float(model.score(X, y, sample_weight=weights)) if n > 1 else 0.0
    meta.update({
        'method': 'weighted_trend',
        'r2': round(r2, 3),
        'confidence': 'high' if r2 >= 0.6 and n >= 4 else ('medium' if r2 >= 0.3 else 'low'),
    })

    decay_used = False
    floor_used = False
    bounds = _forecast_bounds(y, weights)
    forecasts = []
    prev_pred = bounds['last_val']

    for step in range(1, horizon_months + 1):
        future_index = last_index + step
        trend_raw = float(model.predict(np.array([[future_index]], dtype=float))[0])
        # Blend trend with recent weighted average — robust when months are sparse/gappy
        blend = (0.55 * trend_raw + 0.45 * bounds['recent_avg']) if n >= 3 else trend_raw
        if blend < 0:
            pred = max(bounds['last_val'] * (0.94 ** step), bounds['recent_avg'] * 0.65)
            decay_used = True
        else:
            pred = blend

        # Cap month-over-month drop (max ~12% decline per forecast month)
        pred = max(pred, prev_pred * 0.88)
        prev_pred = pred

        if pred < bounds['floor']:
            pred = bounds['floor']
            floor_used = True
        pred = min(pred, bounds['ceiling'])
        pred = max(0.0, pred)

        forecasts.append({
            'month': _advance_period(last_period, step, period_col, add_period_fn),
            'value': round(pred, 0),
            'type': 'forecast',
        })

    trend = 'صعودی' if model.coef_[0] > 0 else ('نزولی' if model.coef_[0] < 0 else 'ثابت')
    meta['reason'] = (
        f'روند {trend} از {n} ماه دارای داده ({_fmt_jalali_periods(periods[-4:], period_col)}) '
        f'با وزن بیشتر برای ماه‌های اخیر؛ ماه‌های بدون فروش در محاسبه لحاظ نشده‌اند (R²={r2:.2f}).'
    )
    meta['floor'] = round(bounds['floor'], 0)
    meta['recent_avg'] = round(bounds['recent_avg'], 0)
    if floor_used:
        meta['reason'] += (
            f' حداقل پیش‌بینی هر ماه حدود {bounds["floor"]:,.0f} ریال است '
            f'(بر اساس کم‌فروش‌ترین ماه‌های موجود و میانگین اخیر).'
        )
    if decay_used:
        meta['reason'] += ' برای مقادیر منفی رگرسیون، افت تدریجی اعمال شد.'
    return forecasts, meta


def _merge_chart_series(
    history_rows: List[dict],
    revenue_forecast: List[dict],
    orders_forecast: List[dict],
    period_col: str,
    label_fn,
    short_label_fn,
) -> List[dict]:
    combined = []
    for row in history_rows:
        p = row[period_col]
        combined.append({
            'period': p,
            'label_jalali': label_fn(p),
            'label_short': short_label_fn(p),
            'revenue': round(float(row['revenue']), 0),
            'orders': int(row['orders']),
            'type': 'history',
        })
    for f in revenue_forecast:
        p = f['month']
        combined.append({
            'period': p,
            'label_jalali': label_fn(p),
            'label_short': short_label_fn(p),
            'revenue': f['value'],
            'orders': int(round(next((o['value'] for o in orders_forecast if o['month'] == p), 0))),
            'type': 'forecast',
        })
    return combined


def _build_chart_for_period(
    orders_df: pd.DataFrame,
    period_col: str,
    label_fn,
    short_label_fn,
    add_period_fn,
    horizon_steps: int,
) -> List[dict]:
    grouped = orders_df.groupby(period_col, as_index=False).agg(
        revenue=('final_price', 'sum'),
        orders=('order_id', 'nunique'),
    ).sort_values(period_col)

    rev_fc, _ = _forecast_series(
        grouped, 'revenue', horizon_steps, period_col=period_col, add_period_fn=add_period_fn,
    )
    ord_fc, _ = _forecast_series(
        grouped, 'orders', horizon_steps, period_col=period_col, add_period_fn=add_period_fn,
    )
    history = grouped.to_dict('records')
    return _merge_chart_series(history, rev_fc, ord_fc, period_col, label_fn, short_label_fn)


def _extend_months(last_month: str, count: int, value: float) -> List[dict]:
    return [
        {'month': _add_months(last_month, i), 'value': round(value, 0), 'type': 'forecast'}
        for i in range(1, count + 1)
    ]


def _horizon_months(horizon: str, data_days: int) -> int:
    if horizon == '1month':
        return 1
    if horizon == '1year':
        return 12
    if horizon == '3months':
        return 3
    # auto: use 3 months if < 180 days data else 6
    return 3 if data_days < 180 else 6


def _top_dimension_forecast(
    df: pd.DataFrame,
    group_col: str,
    value_col: str,
    horizon_months: int,
    top_n: int = 8,
) -> List[dict]:
    if df.empty:
        return []

    totals = df.groupby(group_col)[value_col].sum().sort_values(ascending=False).head(top_n)
    grand = float(df[value_col].sum()) or 1.0
    monthly_all = df.groupby('month')[value_col].sum().sort_index()
    overall_forecast, overall_meta = _forecast_series(
        monthly_all.reset_index().rename(columns={value_col: 'total'}),
        'total',
        horizon_months,
    )
    total_predicted = sum(f['value'] for f in overall_forecast)

    results = []
    for name, historical in totals.items():
        share = float(historical) / grand
        predicted = round(total_predicted * share, 0)
        sub = df[df[group_col] == name]
        sub_monthly = sub.groupby('month')[value_col].sum()
        trend = 'رشد' if len(sub_monthly) >= 2 and sub_monthly.iloc[-1] >= sub_monthly.iloc[0] else 'ثبات/افت'
        results.append({
            'name': str(name),
            'historical_total': round(float(historical), 0),
            'share_percent': round(share * 100, 1),
            'predicted_total': predicted,
            'trend': trend,
            'reason': f'سهم {round(share * 100, 1)}٪ از فروش محقق‌شده + روند کلی ({_method_label(overall_meta.get("method"))}).',
        })
    return results


def predict_sales(payload: Any, horizon: str = '3months') -> dict:
    _require_libs()

    orders = extract_orders(payload)
    if not orders:
        raise ValueError('هیچ سفارشی در JSON یافت نشد')

    orders_df, products_df = _orders_to_frames(orders)
    if orders_df.empty:
        raise ValueError('سفارش نهایی با تاریخ معتبر یافت نشد')

    start = orders_df['date'].min()
    end = orders_df['date'].max()
    data_days = max(1, (end - start).days + 1)
    horizon_months = _horizon_months(horizon, data_days)

    monthly_orders = orders_df.groupby('month', as_index=False).agg(
        revenue=('final_price', 'sum'),
        orders=('order_id', 'nunique'),
        discount=('discount', 'sum'),
    ).sort_values('month')

    revenue_forecast, rev_meta = _forecast_series(monthly_orders, 'revenue', horizon_months)
    orders_forecast, ord_meta = _forecast_series(monthly_orders, 'orders', horizon_months)

    monthly_combined = _merge_chart_series(
        monthly_orders.to_dict('records'),
        revenue_forecast,
        orders_forecast,
        'month',
        _jalali_month_label,
        _jalali_month_short,
    )

    # Day / week / month chart series (Jalali labels)
    orders_df = orders_df.copy()
    orders_df['day'] = orders_df['date'].dt.strftime('%Y-%m-%d')
    orders_df['week'] = (
        orders_df['date'].dt.to_period('W-SAT').apply(lambda p: p.start_time.strftime('%Y-%m-%d'))
    )

    horizon_days = min(horizon_months * 30, 90)
    horizon_weeks = horizon_months * 4

    chart_daily = _build_chart_for_period(
        orders_df, 'day', _jalali_day_label, _jalali_day_short, _add_days, horizon_days,
    )
    chart_weekly = _build_chart_for_period(
        orders_df, 'week', _jalali_week_label, _jalali_week_label, _add_weeks, horizon_weeks,
    )
    chart_monthly = monthly_combined

    total_hist_revenue = float(orders_df['final_price'].sum())
    total_pred_revenue = sum(f['value'] for f in revenue_forecast)
    total_pred_orders = sum(round(f['value']) for f in orders_forecast)
    avg_order = total_hist_revenue / max(len(orders_df), 1)

    by_branch = _top_dimension_forecast(orders_df, 'branch', 'final_price', horizon_months)
    by_staff = _top_dimension_forecast(orders_df, 'staff', 'final_price', horizon_months)
    by_customer = _top_dimension_forecast(orders_df, 'customer', 'final_price', horizon_months, top_n=6)

    if not products_df.empty:
        by_product = _top_dimension_forecast(products_df, 'product', 'revenue', horizon_months)
    else:
        by_product = []

    confidence = rev_meta.get('confidence', 'low')
    start_ymd = start.strftime('%Y-%m-%d')
    end_ymd = end.strftime('%Y-%m-%d')
    reasons = [
        f'بازه داده: {_fmt_jalali_day(start)} تا {_fmt_jalali_day(end)} ({len(orders_df)} سفارش نهایی، {data_days} روز).',
        rev_meta.get('reason', ''),
        f'پیش‌بینی برای {horizon_months} ماه آینده با روش {_method_label(rev_meta.get("method"))}.',
        f'میانگین مبلغ سفارش تاریخی: {round(avg_order, 0):,.0f} ریال.',
    ]
    if rev_meta.get('floor'):
        reasons.append(
            f'هر ماه پیش‌بینی کمتر از حدود {rev_meta["floor"]:,.0f} ریال نمی‌شود '
            f'(بر اساس کم‌فروش‌ترین ماه‌های موجود و میانگین اخیر).'
        )
    reasons = [r for r in reasons if r]

    recommendations = []
    if by_branch:
        top_branch = by_branch[0]
        recommendations.append(
            f'شعبه «{top_branch["name"]}» بیشترین سهم را دارد — برای دوره پیش‌رو موجودی و نیرو را در این شعبه تقویت کنید.'
        )
    if by_staff:
        recommendations.append(
            f'کارشناس پرفروش: «{by_staff[0]["name"]}» — الگوی فروش این فرد را به تیم منتقل کنید.'
        )
    if by_product:
        recommendations.append(
            f'محصول پرفروش: «{by_product[0]["name"]}» — تأمین موجودی این SKU را در اولویت قرار دهید.'
        )
    if rev_meta.get('r2') is not None and rev_meta['r2'] < 0.3:
        recommendations.append(
            'دقت پیش‌بینی محدود است — داده بیشتر (حداقل ۶ ماه) دقت را بهتر می‌کند.'
        )
    if confidence == 'low':
        recommendations.append(
            'با داده فعلی، پیش‌بینی را به‌عنوان تخمین تقریبی در نظر بگیرید نه عدد قطعی.'
        )

    horizon_label = (
        'ماه آینده' if horizon_months == 1
        else '۳ ماه' if horizon_months == 3
        else '۱ سال' if horizon_months == 12
        else f'{horizon_months} ماه'
    )

    next_period = revenue_forecast[0]['month'] if revenue_forecast else None
    next_orders = int(round(orders_forecast[0]['value'])) if orders_forecast else 0
    next_revenue = revenue_forecast[0]['value'] if revenue_forecast else 0

    return {
        'success': True,
        'summary': (
            f'پیش‌بینی فروش {horizon_label} آینده: حدود {total_pred_revenue:,.0f} ریال '
            f'و {total_pred_orders} سفارش (اطمینان: {confidence}).'
        ),
        'horizon': horizon,
        'horizon_months': horizon_months,
        'confidence': confidence,
        'data_range': {
            'start': start_ymd,
            'end': end_ymd,
            'start_jalali': _fmt_jalali_day(start),
            'end_jalali': _fmt_jalali_day(end),
            'days': data_days,
            'orders': int(orders_df['order_id'].nunique()),
            'revenue': round(total_hist_revenue, 0),
        },
        'forecast_total': {
            'revenue': round(total_pred_revenue, 0),
            'orders': int(total_pred_orders),
            'avg_order_value': round(total_pred_revenue / max(total_pred_orders, 1), 0),
        },
        'next_month': {
            'period': next_period,
            'label_jalali': _fmt_jalali_month(next_period) if next_period else '',
            'revenue': round(next_revenue, 0),
            'orders': next_orders,
            'based_on_months': rev_meta.get('months_used', []),
        },
        'monthly': chart_monthly,
        'chart_series': {
            'daily': chart_daily,
            'weekly': chart_weekly,
            'monthly': chart_monthly,
        },
        'by_branch': by_branch,
        'by_staff': by_staff,
        'by_customer': by_customer,
        'by_product': by_product,
        'reasons': reasons,
        'recommendations': recommendations,
        'model': {
            'revenue': rev_meta,
            'orders': ord_meta,
            'libraries': ['pandas', 'numpy', 'scikit-learn'],
            'library_details': {
                'pandas': 'تجمیع و گروه‌بندی فروش ماهانه',
                'numpy': 'محاسبات عددی سری زمانی',
                'scikit-learn': 'رگرسیون خطی برای پیش‌بینی روند',
            },
            'method_revenue': rev_meta.get('method'),
            'method_orders': ord_meta.get('method'),
            'method_label': _method_label(rev_meta.get('method')),
            'method_description': _method_description(
                rev_meta.get('method'),
                rev_meta.get('r2'),
                len(rev_meta.get('months_used') or []),
            ),
        },
    }
