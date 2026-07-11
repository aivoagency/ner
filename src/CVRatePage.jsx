import { useState } from 'react'
import { Link } from 'react-router-dom'
import { SAMPLE_CV, SAMPLE_JOB_KPI } from './cvRateSamples.js'

function rankClass(rank) {
  if (rank >= 80) return 'cv-rank-high'
  if (rank >= 50) return 'cv-rank-mid'
  return 'cv-rank-low'
}

export default function CVRatePage() {
  const [cvText, setCvText] = useState(() => JSON.stringify(SAMPLE_CV, null, 2))
  const [kpiText, setKpiText] = useState(() => JSON.stringify(SAMPLE_JOB_KPI, null, 2))
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function rate() {
    setBusy(true)
    setError('')
    setResult(null)

    let cv
    let jobKpi
    try {
      cv = JSON.parse(cvText)
      jobKpi = JSON.parse(kpiText)
    } catch {
      setError('JSON نامعتبر است — رزومه یا معیارهای شغلی را بررسی کنید.')
      setBusy(false)
      return
    }

    try {
      const res = await fetch('/api/cv/rate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cv, job_kpi: jobKpi }),
      })
      const data = await res.json()
      if (!res.ok || !data?.success) {
        throw new Error(data?.message || 'ارزیابی ناموفق بود')
      }
      setResult(data)
    } catch (err) {
      setError(err?.message || 'خطای ناشناخته')
    } finally {
      setBusy(false)
    }
  }

  function loadSamples() {
    setCvText(JSON.stringify(SAMPLE_CV, null, 2))
    setKpiText(JSON.stringify(SAMPLE_JOB_KPI, null, 2))
    setResult(null)
    setError('')
  }

  return (
    <div className="shell voice-shell">
      <main className="main voice-main">
        <header className="topbar">
          <h1>امتیازدهی رزومه (CV Rate)</h1>
          <nav className="page-nav">
            <Link className="nav-link" to="/">
              گفتگو
            </Link>
            <Link className="nav-link" to="/voice">
              صوت به متن
            </Link>
            <Link className="nav-link" to="/remove-bg">
              حذف پس‌زمینه
            </Link>
            <Link className="nav-link" to="/cv-rate">
              امتیاز CV
            </Link>
            <Link className="nav-link" to="/sales-predict">
              پیش‌بینی فروش
            </Link>
            <span className="nav-link active">امتیاز CV</span>
          </nav>
        </header>

        <div className="voice-body">
          <section className="voice-card">
            <h2>رزومه و معیارهای شغلی</h2>
            <p className="voice-lead">
              JSON رزومه را در کنار KPI موقعیت شغلی قرار دهید. سیستم با قوانین مشخص و
              تطبیق متن فارسی (rapidfuzz) و محاسبه سن شمسی (jdatetime) امتیاز ۰ تا ۱۰۰ می‌دهد.
            </p>

            <div className="cv-rate-grid">
              <label className="cv-rate-field">
                <span>رزومه (JSON)</span>
                <textarea
                  value={cvText}
                  onChange={(e) => setCvText(e.target.value)}
                  rows={16}
                  spellCheck={false}
                  disabled={busy}
                />
              </label>
              <label className="cv-rate-field">
                <span>معیارهای شغلی / KPI (JSON)</span>
                <textarea
                  value={kpiText}
                  onChange={(e) => setKpiText(e.target.value)}
                  rows={16}
                  spellCheck={false}
                  disabled={busy}
                />
              </label>
            </div>

            <div className="voice-actions">
              <button type="button" className="pdf-btn" onClick={loadSamples} disabled={busy}>
                نمونه آذین
              </button>
              <button type="button" className="faq-add-btn" onClick={rate} disabled={busy}>
                {busy ? 'در حال ارزیابی…' : 'محاسبه امتیاز'}
              </button>
            </div>

            {busy && (
              <div className="upload-skeleton voice-progress-box" aria-busy="true">
                <div className="sk-line sk-title" />
                <div className="sk-line" />
                <p className="sk-label">در حال مقایسه رزومه با KPI…</p>
              </div>
            )}

            {error && <p className="faq-error">{error}</p>}
          </section>

          {result && (
            <section className="voice-card cv-rate-result">
              <div className="cv-rate-head">
                <div>
                  <h2>نتیجه تطابق</h2>
                  <p className="voice-meta">
                    {result.applicant}
                    {' · '}
                    {result.position}
                  </p>
                </div>
                <div className={`cv-rank-badge ${rankClass(result.rank)}`}>
                  <span className="cv-rank-value">{result.rank}</span>
                  <span className="cv-rank-label">از ۱۰۰</span>
                </div>
              </div>

              <p className="cv-rate-summary">{result.summary}</p>

              <div className="cv-rate-columns">
                <div>
                  <h3>دلایل امتیاز</h3>
                  <ul className="cv-rate-list">
                    {(result.reasons || []).map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3>پیشنهادها</h3>
                  <ul className="cv-rate-list recommendations">
                    {(result.recommendations || []).map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>

              <h3>جزئیات معیارها</h3>
              <div className="cv-breakdown-table-wrap">
                <table className="cv-breakdown-table">
                  <thead>
                    <tr>
                      <th>معیار</th>
                      <th>وزن</th>
                      <th>وضعیت</th>
                      <th>امتیاز</th>
                      <th>جزئیات</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(result.breakdown || []).map((row) => (
                      <tr key={`${row.label}-${row.field}`} className={`cv-row-${row.status}`}>
                        <td>{row.label}</td>
                        <td>{row.weight}</td>
                        <td>
                          {row.status === 'pass' && 'مثبت'}
                          {row.status === 'fail' && 'منفی'}
                          {row.status === 'skip' && 'غیرفعال'}
                        </td>
                        <td>{row.score}</td>
                        <td>{row.detail}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </div>
      </main>
    </div>
  )
}
