import { toJalaali, toGregorian } from 'jalaali-js'

const FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹'

function toFaDigits(value) {
  return String(value).replace(/\d/g, (d) => FA_DIGITS[Number(d)])
}

function pad(n) {
  return String(n).padStart(2, '0')
}

/**
 * Format ISO / SQLite datetime as Jalali: ۱۴۰۴/۰۴/۲۰ · ۱۴:۳۰
 */
export function formatJalali(dateInput) {
  if (!dateInput) return ''
  const raw = String(dateInput).trim()
  const normalized = raw.includes('T') ? raw : raw.replace(' ', 'T')
  let d = new Date(normalized)
  if (Number.isNaN(d.getTime())) {
    d = new Date(`${normalized}Z`)
    if (Number.isNaN(d.getTime())) return raw
  }
  return formatDateObj(d)
}

function formatDateObj(d) {
  const { jy, jm, jd } = toJalaali(
    d.getFullYear(),
    d.getMonth() + 1,
    d.getDate(),
  )
  const time = `${pad(d.getHours())}:${pad(d.getMinutes())}`
  const date = `${jy}/${pad(jm)}/${pad(jd)}`
  return toFaDigits(`${date} · ${time}`)
}

const JALALI_MONTHS = [
  'فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
  'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند',
]

const WEEK_ORDINALS = ['اول', 'دوم', 'سوم', 'چهارم', 'پنجم', 'ششم']

function parseYmd(ymd) {
  if (!ymd) return null
  const parts = String(ymd).trim().split('-').map(Number)
  if (parts.length < 3 || parts.some((n) => Number.isNaN(n))) return null
  const [y, m, d] = parts
  if (!y || !m || !d) return null
  return { y, m, d }
}

export function jalaliFromYmd(ymd) {
  const p = parseYmd(ymd)
  if (!p) return null
  return toJalaali(p.y, p.m, p.d)
}

function gregorianDate(y, m, d) {
  return new Date(y, m - 1, d, 12, 0, 0, 0)
}

/** Nth Saturday-based week inside a Jalali month (week start = شنبه) */
function jalaliWeekOrdinal(jy, jm, saturdayJd) {
  const monthStart = toGregorian(jy, jm, 1)
  let sat = gregorianDate(monthStart.gy, monthStart.gm, monthStart.gd)
  while (sat.getDay() !== 6) {
    sat.setDate(sat.getDate() + 1)
  }

  const weekStart = toGregorian(jy, jm, saturdayJd)
  const target = gregorianDate(weekStart.gy, weekStart.gm, weekStart.gd)

  let weekNum = 1
  while (sat < target) {
    sat.setDate(sat.getDate() + 7)
    weekNum += 1
  }
  return Math.min(Math.max(weekNum, 1), WEEK_ORDINALS.length)
}

function weekOrdinalLabel(weekNum) {
  return WEEK_ORDINALS[weekNum - 1] || toFaDigits(String(weekNum))
}

/** Gregorian YYYY-MM-DD → ۱ اردیبهشت ۱۴۰۵ */
export function formatJalaliDay(ymd) {
  const j = jalaliFromYmd(ymd)
  if (!j) return String(ymd || '')
  return toFaDigits(`${j.jd} ${JALALI_MONTHS[j.jm - 1]} ${j.jy}`)
}

/** Gregorian YYYY-MM-DD → ۱ اردیبهشت */
export function formatJalaliDayShort(ymd) {
  return formatJalaliDay(ymd)
}

/** Week start (شنبه) YYYY-MM-DD → هفته اول اردیبهشت */
export function formatJalaliWeek(weekStart) {
  const j = jalaliFromYmd(weekStart)
  if (!j) return String(weekStart || '')
  const weekNum = jalaliWeekOrdinal(j.jy, j.jm, j.jd)
  return toFaDigits(`هفته ${weekOrdinalLabel(weekNum)} ${JALALI_MONTHS[j.jm - 1]}`)
}

/** Full week range for tooltip */
export function formatJalaliWeekFull(weekStart) {
  const j = jalaliFromYmd(weekStart)
  if (!j) return formatJalaliWeek(weekStart)
  const p = parseYmd(weekStart)
  const end = gregorianDate(p.y, p.m, p.d + 6)
  const endYmd = `${end.getFullYear()}-${pad(end.getMonth() + 1)}-${pad(end.getDate())}`
  const je = jalaliFromYmd(endYmd)
  const base = formatJalaliWeek(weekStart)
  if (!je) return base
  if (je.jm === j.jm && je.jy === j.jy) {
    return toFaDigits(`${base} · ${j.jd} تا ${je.jd}`)
  }
  return toFaDigits(`${base} · ${formatJalaliDayShort(weekStart)} تا ${formatJalaliDayShort(endYmd)}`)
}

/** Gregorian YYYY-MM → e.g. فروردین ۱۴۰۵ */
export function formatJalaliMonth(ym) {
  if (!ym) return ''
  const parts = String(ym).split('-')
  if (parts.length < 2) return ym
  const y = Number(parts[0])
  const m = Number(parts[1])
  if (!y || !m) return ym
  const d = new Date(y, m - 1, 15, 12, 0, 0, 0)
  const { jy, jm } = toJalaali(d.getFullYear(), d.getMonth() + 1, d.getDate())
  return toFaDigits(`${JALALI_MONTHS[jm - 1]} ${jy}`)
}

/** Gregorian YYYY-MM → e.g. فر ۱۴۰۵ */
export function formatJalaliMonthShort(ym) {
  if (!ym) return ''
  const parts = String(ym).split('-')
  if (parts.length < 2) return ym
  const y = Number(parts[0])
  const m = Number(parts[1])
  if (!y || !m) return ym
  const d = new Date(y, m - 1, 15, 12, 0, 0, 0)
  const { jy, jm } = toJalaali(d.getFullYear(), d.getMonth() + 1, d.getDate())
  return toFaDigits(`${JALALI_MONTHS[jm - 1].slice(0, 3)} ${jy}`)
}

/** Replace ISO dates in API text with Jalali labels (YYYY-MM-DD and YYYY-MM). */
export function formatIsoDatesInText(text) {
  if (!text) return text
  return String(text)
    .replace(/\b(\d{4}-\d{2}-\d{2})\b/g, (_, ymd) => formatJalaliDay(ymd))
    .replace(/\b(\d{4}-\d{2})\b/g, (_, ym) => formatJalaliMonth(ym))
}

/** Should this bar show an x-axis label? */
export function shouldShowChartBarLabel(index, period, granularity, total) {
  if (!period) return false
  if (granularity === 'monthly') return true
  if (granularity === 'weekly') {
    if (total <= 12) return true
    return index % 2 === 0 || index === total - 1
  }
  if (total <= 14) return true
  const j = jalaliFromYmd(period)
  if (!j) return index % Math.max(1, Math.floor(total / 14)) === 0
  return j.jd === 1 || j.jd % 7 === 0 || index === total - 1
}

/** Chart axis / hero label from API row */
export function formatChartPeriodLabel(row, granularity, short = false) {
  const period = row?.period || row?.month
  if (!period) {
    const fallback = row?.label_jalali || row?.month_jalali || ''
    if (fallback && /^\d{4}-\d{2}/.test(fallback)) {
      if (granularity === 'daily') return formatJalaliDay(fallback)
      if (granularity === 'weekly') return formatJalaliWeek(fallback)
      return formatJalaliMonth(fallback)
    }
    return fallback
  }
  if (granularity === 'daily') {
    return short ? formatJalaliDayShort(period) : formatJalaliDay(period)
  }
  if (granularity === 'weekly') {
    return short ? formatJalaliWeek(period) : formatJalaliWeekFull(period)
  }
  return short ? formatJalaliMonthShort(period) : formatJalaliMonth(period)
}
