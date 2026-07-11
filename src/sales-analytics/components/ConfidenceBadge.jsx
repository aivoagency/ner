import { confidenceClass, confidenceLabel } from '../formatters.js'

export default function ConfidenceBadge({ confidence }) {
  return (
    <div className={`cv-rank-badge ${confidenceClass(confidence)}`}>
      <span className="cv-rank-value">{confidenceLabel(confidence)}</span>
      <span className="cv-rank-label">اطمینان</span>
    </div>
  )
}
