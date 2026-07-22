function num(value, fallback = 0) {
  const n = Number(value)
  return Number.isFinite(n) ? n : fallback
}

function str(value, fallback = '') {
  return value == null || value === '' ? fallback : String(value)
}

function list(value) {
  return Array.isArray(value) ? value : []
}

function normalizeDimensionRows(rows) {
  return list(rows)
    .filter((row) => row && row.name != null)
    .map((row) => ({
      name: str(row.name, 'نامشخص'),
      historicalTotal: num(row.historical_total),
      sharePercent: num(row.share_percent),
      predictedTotal: num(row.predicted_total),
      trend: str(row.trend),
      reason: str(row.reason),
    }))
}

function normalizeChartRows(rows) {
  return list(rows).map((row) => ({
    period: str(row.period || row.month),
    labelJalali: str(row.label_jalali),
    labelShort: str(row.label_short),
    revenue: num(row.revenue),
    revenueLower: row.revenue_lower == null ? null : num(row.revenue_lower),
    revenueUpper: row.revenue_upper == null ? null : num(row.revenue_upper),
    orders: num(row.orders),
    type: row.type === 'forecast' ? 'forecast' : 'history',
  }))
}

function normalizeModel(model) {
  if (!model || typeof model !== 'object') return null

  const revenue = model.revenue || {}
  return {
    methodRevenue: str(model.method_revenue),
    methodOrders: str(model.method_orders),
    methodLabel: str(model.method_label),
    methodDescription: str(model.method_description),
    libraries: list(model.libraries),
    revenue: {
      method: str(revenue.method),
      confidence: str(revenue.confidence, 'low'),
      r2: revenue.r2 == null ? null : num(revenue.r2),
      mape: revenue.mape == null ? null : num(revenue.mape),
      monthsUsed: list(revenue.months_used),
      reason: str(revenue.reason),
      floor: revenue.floor == null ? null : num(revenue.floor),
      selection: str(revenue.selection),
    },
  }
}

export function normalizeSalesResult(data) {
  if (!data?.success) return null

  const chartSeries = data.chart_series || {}

  return {
    summary: str(data.summary),
    confidence: str(data.confidence, 'low'),
    horizon: str(data.horizon),
    horizonMonths: num(data.horizon_months),

    dataRange: {
      start: str(data.data_range?.start),
      end: str(data.data_range?.end),
      days: num(data.data_range?.days),
      orders: num(data.data_range?.orders),
      revenue: num(data.data_range?.revenue),
    },

    forecastTotal: {
      revenue: num(data.forecast_total?.revenue),
      orders: num(data.forecast_total?.orders),
      avgOrderValue: num(data.forecast_total?.avg_order_value),
    },

    nextMonth: {
      period: str(data.next_month?.period),
      labelJalali: str(data.next_month?.label_jalali),
      revenue: num(data.next_month?.revenue),
      orders: num(data.next_month?.orders),
      basedOnMonths: list(data.next_month?.based_on_months),
    },

    monthly: normalizeChartRows(data.monthly),
    chartSeries: {
      daily: normalizeChartRows(chartSeries.daily),
      weekly: normalizeChartRows(chartSeries.weekly),
      monthly: normalizeChartRows(chartSeries.monthly || data.monthly),
    },

    byBranch: normalizeDimensionRows(data.by_branch),
    byStaff: normalizeDimensionRows(data.by_staff),
    byCustomer: normalizeDimensionRows(data.by_customer),
    byProduct: normalizeDimensionRows(data.by_product),

    reasons: list(data.reasons).map((item) => str(item)).filter(Boolean),
    recommendations: list(data.recommendations).map((item) => str(item)).filter(Boolean),

    model: normalizeModel(data.model),
  }
}
