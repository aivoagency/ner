export default function KpiCard({ label, value, hint, highlight = false }) {
  return (
    <article className={`sales-kpi-card${highlight ? ' highlight' : ''}`}>
      <span>{label}</span>
      <strong>{value}</strong>
      {hint && <small>{hint}</small>}
    </article>
  )
}
