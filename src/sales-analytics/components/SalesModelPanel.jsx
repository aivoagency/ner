import {
  confidenceLabel,
  formatInsightText,
  formatPeriodLabel,
  fmtCurrency,
  fmtNum,
  fmtPercent,
  methodLabel,
} from '../formatters.js'

export default function SalesModelPanel({ model }) {
  if (!model) return null

  const revenue = model.revenue || {}
  const monthsUsed = (revenue.monthsUsed || [])
    .map((month) => formatPeriodLabel({ period: month }, 'monthly'))
    .filter(Boolean)

  return (
    <div className="sales-model-box">
      <h3>روش پیش‌بینی این تحلیل</h3>
      <p className="sales-model-method">
        <strong>روش:</strong> {methodLabel(model)}
      </p>
      {model.methodDescription && (
        <p className="sales-model-desc">{formatInsightText(model.methodDescription)}</p>
      )}
      {monthsUsed.length > 0 && (
        <p className="sales-model-months">
          <strong>ماه‌های مبنا:</strong> {monthsUsed.join('، ')}
          {' '}(ماه‌های بدون فروش در این لیست نیستند)
        </p>
      )}
      <p className="sales-model-libs">
        {model.libraries?.length > 0 && (
          <>
            <strong>کتابخانه‌ها:</strong> {model.libraries.join(' · ')}
          </>
        )}
        {revenue.r2 != null && (
          <>
            {model.libraries?.length > 0 && ' · '}
            <strong>R²</strong> = {revenue.r2}
          </>
        )}
        {revenue.mape != null && (
          <>
            {' · '}
            <strong>MAPE (backtest):</strong> {fmtPercent(revenue.mape)}
          </>
        )}
        {revenue.confidence && (
          <>
            {' · '}
            <strong>اطمینان:</strong> {confidenceLabel(revenue.confidence)}
          </>
        )}
        {revenue.floor != null && (
          <>
            {' · '}
            <strong>حداقل ماهانه:</strong> {fmtNum(revenue.floor)} ریال
          </>
        )}
      </p>
    </div>
  )
}
