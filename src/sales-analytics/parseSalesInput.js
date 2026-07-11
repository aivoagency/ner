import { fmtNum } from './formatters.js'

function extractOrders(parsed) {
  if (Array.isArray(parsed)) return parsed
  if (Array.isArray(parsed?.data)) return parsed.data
  if (parsed?.id) return [parsed]
  return []
}

export function countOrdersInJson(text) {
  if (!text?.trim()) {
    return { valid: false, total: 0, finalCount: 0, message: 'خالی' }
  }

  try {
    const orders = extractOrders(JSON.parse(text))
    const total = orders.length
    const finalCount = orders.filter(
      (order) => String(order?.order_status || '').trim() === 'نهایی',
    ).length
    const skipped = total - finalCount

    let message
    if (!total) {
      message = 'سفارشی در data یافت نشد'
    } else if (skipped > 0) {
      message = `${fmtNum(total)} سفارش · ${fmtNum(finalCount)} نهایی · ${fmtNum(skipped)} حذف‌شده`
    } else {
      message = `${fmtNum(total)} سفارش · همه نهایی`
    }

    return { valid: true, total, finalCount, skipped, message }
  } catch {
    return { valid: false, total: 0, finalCount: 0, message: 'JSON نامعتبر' }
  }
}

export function parseSalesPayload(text) {
  const parsed = JSON.parse(text)
  return parsed
}
