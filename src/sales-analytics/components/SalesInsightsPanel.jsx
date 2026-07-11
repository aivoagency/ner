import { formatInsightText } from '../formatters.js'

function InsightList({ title, items, variant = '' }) {
  if (!items?.length) return null

  return (
    <div>
      <h3>{title}</h3>
      <ul className={`cv-rate-list${variant ? ` ${variant}` : ''}`}>
        {items.map((item) => (
          <li key={item}>{formatInsightText(item)}</li>
        ))}
      </ul>
    </div>
  )
}

export default function SalesInsightsPanel({ reasons, recommendations }) {
  if (!reasons?.length && !recommendations?.length) return null

  return (
    <div className="cv-rate-columns sa-insights">
      <InsightList title="دلایل پیش‌بینی" items={reasons} />
      <InsightList title="پیشنهادها" items={recommendations} variant="recommendations" />
    </div>
  )
}
