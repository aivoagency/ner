import { fmtNum } from '../formatters.js'
import ConfidenceBadge from './ConfidenceBadge.jsx'

export default function SalesResultHeader({ result }) {
  const { dataRange, summary, confidence } = result

  const meta = [
    dataRange.start && dataRange.end ? `${dataRange.start} تا ${dataRange.end}` : null,
    dataRange.orders ? `${fmtNum(dataRange.orders)} سفارش` : null,
    dataRange.days ? `${fmtNum(dataRange.days)} روز داده` : null,
  ].filter(Boolean).join(' · ')

  return (
    <>
      <header className="cv-rate-head">
        <div>
          <h2>نتیجه تحلیل</h2>
          {meta && <p className="voice-meta">{meta}</p>}
        </div>
        <ConfidenceBadge confidence={confidence} />
      </header>
      {summary && <p className="cv-rate-summary">{summary}</p>}
    </>
  )
}
