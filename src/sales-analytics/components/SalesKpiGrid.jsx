import { fmtCurrency, fmtNum } from '../formatters.js'
import KpiCard from './KpiCard.jsx'

export default function SalesKpiGrid({ result }) {
  const { dataRange, forecastTotal, nextMonth } = result

  const nextPeriodLabel = nextMonth.labelJalali || nextMonth.period || 'ماه آینده'

  return (
    <div className="sales-kpi-grid">
      <KpiCard
        highlight
        label="پیش‌بینی دوره بعد"
        value={fmtCurrency(nextMonth.revenue)}
        hint={`${nextPeriodLabel} · ${fmtNum(nextMonth.orders)} سفارش`}
      />
      <KpiCard
        label="فروش محقق‌شده"
        value={fmtCurrency(dataRange.revenue)}
        hint="مجموع سفارش‌های نهایی در بازه داده"
      />
      <KpiCard
        label="پیش‌بینی کل افق"
        value={fmtCurrency(forecastTotal.revenue)}
        hint="جمع پیش‌بینی ماه‌های آینده"
      />
      <KpiCard
        label="سفارش‌های پیش‌بینی‌شده"
        value={fmtNum(forecastTotal.orders)}
        hint="برآورد تعداد سفارش در افق انتخاب‌شده"
      />
      <KpiCard
        label="میانگین هر سفارش"
        value={fmtCurrency(forecastTotal.avgOrderValue)}
        hint="پیش‌بینی فروش ÷ تعداد سفارش"
      />
    </div>
  )
}
