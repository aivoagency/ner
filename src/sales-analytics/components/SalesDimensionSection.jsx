import { fmtCurrency, fmtNum, fmtPercent } from '../formatters.js'

function DimensionRow({ row, maxShare }) {
  const width = maxShare > 0 ? Math.max(4, (row.sharePercent / maxShare) * 100) : 0

  return (
    <li className="sa-dimension-item">
      <div className="sa-dimension-top">
        <strong>{row.name}</strong>
        <span>{fmtPercent(row.sharePercent)}</span>
      </div>
      <div className="sa-dimension-bar" aria-hidden="true">
        <span style={{ width: `${width}%` }} />
      </div>
      <div className="sa-dimension-meta">
        <span>محقق‌شده: {fmtCurrency(row.historicalTotal)}</span>
        <span>پیش‌بینی: {fmtCurrency(row.predictedTotal)}</span>
      </div>
      {row.reason && <p className="sa-dimension-reason">{row.reason}</p>}
    </li>
  )
}

export default function SalesDimensionSection({ title, rows }) {
  if (!rows?.length) return null

  const maxShare = Math.max(...rows.map((row) => row.sharePercent), 1)

  return (
    <section className="sa-dimension-section">
      <h3>{title}</h3>
      <ul className="sa-dimension-list">
        {rows.map((row) => (
          <DimensionRow key={row.name} row={row} maxShare={maxShare} />
        ))}
      </ul>
    </section>
  )
}
