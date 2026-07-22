import { formatChartPeriodLabel, formatIsoDatesInText } from '../jalali.js'

export function fmtNum(value) {
  const n = Number(value)
  if (!Number.isFinite(n)) return '۰'
  return n.toLocaleString('fa-IR')
}

export function fmtPercent(value) {
  const n = Number(value)
  if (!Number.isFinite(n)) return '۰٪'
  return `${n.toLocaleString('fa-IR', { maximumFractionDigits: 1 })}٪`
}

export function fmtCurrency(value) {
  return `${fmtNum(value)} ریال`
}

export const CONFIDENCE_LABELS = {
  high: 'بالا',
  medium: 'متوسط',
  low: 'پایین',
}

export function confidenceLabel(confidence) {
  return CONFIDENCE_LABELS[confidence] || CONFIDENCE_LABELS.low
}

export function confidenceClass(confidence) {
  if (confidence === 'high') return 'cv-rank-high'
  if (confidence === 'medium') return 'cv-rank-mid'
  return 'cv-rank-low'
}

export function formatPeriodLabel(row, granularity = 'monthly', short = false) {
  if (!row) return '—'
  return (
    row.label_jalali
    || formatChartPeriodLabel(row, granularity, short)
    || row.month_jalali
    || row.month
    || '—'
  )
}

export function formatInsightText(text) {
  return formatIsoDatesInText(text || '')
}

export function methodLabel(model) {
  if (!model) return 'نامشخص'
  if (model.method_label) return model.method_label
  if (model.methodLabel) return model.methodLabel
  const key = model.method_revenue || model.methodRevenue
  if (key === 'weighted_trend') return 'روند وزن‌دار ماه‌های اخیر'
  if (key === 'ets') return 'Holt-Winters / ETS (statsmodels)'
  if (key === 'prophet') return 'Prophet (Meta)'
  if (key === 'linear_regression') return 'رگرسیون خطی (scikit-learn)'
  if (key === 'mean') return 'میانگین ماهانه'
  if (key === 'auto') return 'انتخاب خودکار (Backtest MAPE)'
  return 'پیش‌بینی آماری'
}
