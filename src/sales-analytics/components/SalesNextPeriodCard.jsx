import { fmtCurrency, fmtNum } from '../formatters.js'

export default function SalesNextPeriodCard({ nextMonth, horizonMonths }) {
  if (!nextMonth?.period && !nextMonth?.revenue) return null

  const horizonText = horizonMonths
    ? `افق ${fmtNum(horizonMonths)} ماهه`
    : 'افق انتخاب‌شده'

  return (
    <article className="sa-next-period">
      <div className="sa-next-period-copy">
        <span className="sa-next-period-kicker">تمرکز دوره بعد</span>
        <h3>{nextMonth.labelJalali || nextMonth.period}</h3>
        <p>
          پیش‌بینی فروش این دوره بر اساس روند ماه‌های اخیر و {horizonText} محاسبه شده است.
        </p>
      </div>
      <div className="sa-next-period-stats">
        <div>
          <span>فروش</span>
          <strong>{fmtCurrency(nextMonth.revenue)}</strong>
        </div>
        <div>
          <span>سفارش</span>
          <strong>{fmtNum(nextMonth.orders)}</strong>
        </div>
      </div>
    </article>
  )
}
