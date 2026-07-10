import { toJalaali } from 'jalaali-js'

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
