import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { SAMPLE_SALES } from './salesPredictSample.js'
import SalesForecastChart from './SalesForecastChart.jsx'
import { formatChartPeriodLabel, formatIsoDatesInText, formatJalaliDay } from './jalali.js'

function fmtNum(n) {
  const v = Number(n) || 0
  return v.toLocaleString('fa-IR')
}

function confidenceClass(c) {
  if (c === 'high') return 'cv-rank-high'
  if (c === 'medium') return 'cv-rank-mid'
  return 'cv-rank-low'
}

function countOrdersInJson(text) {
  if (!text?.trim()) {
    return { valid: false, total: 0, finalCount: 0, message: 'خالی' }
  }
  try {
    const parsed = JSON.parse(text)
    let orders = []
    if (Array.isArray(parsed)) {
      orders = parsed
    } else if (Array.isArray(parsed?.data)) {
      orders = parsed.data
    } else if (parsed?.id) {
      orders = [parsed]
    }
    const total = orders.length
    const finalCount = orders.filter(
      (o) => String(o?.order_status || '').trim() === 'نهایی',
    ).length
    const skipped = total - finalCount
    let message
    if (!total) {
      message = 'سفارشی در data یافت نشد'
    } else if (skipped > 0) {
      message = `${fmtNum(total)} سفارش · ${fmtNum(finalCount)} نهایی · ${fmtNum(skipped)} حذف‌شده (غیر نهایی)`
    } else {
      message = `${fmtNum(total)} سفارش · همه نهایی`
    }
    return {
      valid: true,
      total,
      finalCount,
      skipped,
      message,
    }
  } catch {
    return { valid: false, total: 0, finalCount: 0, message: 'JSON نامعتبر' }
  }
}

function confidenceLabel(c) {
  if (c === 'high') return 'بالا'
  if (c === 'medium') return 'متوسط'
  return 'پایین'
}

const NAV = (
  <nav className="page-nav">
    <Link className="nav-link" to="/">گفتگو</Link>
    <Link className="nav-link" to="/voice">صوت به متن</Link>
    <Link className="nav-link" to="/remove-bg">حذف پس‌زمینه</Link>
    <Link className="nav-link" to="/cv-rate">امتیاز CV</Link>
    <span className="nav-link active">پیش‌بینی فروش</span>
  </nav>
)

function DimensionTable({ title, rows, valueLabel }) {
  if (!rows?.length) return null
  return (
    <div className="sales-dim-block">
      <h3>{title}</h3>
      <div className="cv-breakdown-table-wrap">
        <table className="cv-breakdown-table">
          <thead>
            <tr>
              <th>نام</th>
              <th>فروش محقق‌شده</th>
              <th>سهم</th>
              <th>پیش‌بینی</th>
              <th>توضیح</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.name}>
                <td>{row.name}</td>
                <td>{fmtNum(row.historical_total)}</td>
                <td>{row.share_percent}%</td>
                <td>{fmtNum(row.predicted_total)}</td>
                <td>{row.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default function SalesPredictPage() {
  const [salesText, setSalesText] = useState('')
  const [horizon, setHorizon] = useState('3months')
  const [result, setResult] = useState(null)
  const [chartView, setChartView] = useState('monthly')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const orderStats = useMemo(() => countOrdersInJson(salesText), [salesText])

  function onSalesChange(value) {
    setSalesText(value)
    setError('')
  }

  function onFilePick(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    const reader = new FileReader()
    reader.onload = () => {
      try {
        const parsed = JSON.parse(reader.result)
        setSalesText(JSON.stringify(parsed, null, 2))
        setError('')
      } catch {
        setError('فایل JSON نامعتبر است.')
      }
    }
    reader.readAsText(file, 'UTF-8')
  }

  async function predict() {
    setBusy(true)
    setError('')
    setResult(null)

    let sales
    try {
      sales = JSON.parse(salesText)
    } catch {
      setError('JSON نامعتبر است — داده فروش را بررسی کنید.')
      setBusy(false)
      return
    }

    try {
      const res = await fetch('/api/sales/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ sales, horizon }),
      })
      const data = await res.json()
      if (!res.ok || !data?.success) {
        throw new Error(data?.message || 'پیش‌بینی ناموفق بود')
      }
      setResult(data)
      setChartView('monthly')
    } catch (err) {
      setError(err?.message || 'خطای ناشناخته')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="shell voice-shell sales-shell">
      <main className="main voice-main">
        <header className="topbar">
          <h1>پیش‌بینی فروش</h1>
          {NAV}
        </header>

        <div className="voice-body">
          <section className="voice-card">
            <h2>داده فروش (JSON)</h2>
            <p className="voice-lead">
              JSON سفارش‌ها را در کادر زیر paste کنید. فقط سفارش‌های با وضعیت
              «نهایی» تحلیل می‌شوند.
            </p>

            <div className="sales-method-info">
              <h3>کتابخانه و روش پیش‌بینی</h3>
              <ul>
                <li><strong>pandas</strong> — تجمیع فروش ماهانه، شعبه، کارشناس و محصول</li>
                <li><strong>numpy</strong> — محاسبات سری زمانی</li>
                <li><strong>scikit-learn</strong> — رگرسیون خطی (LinearRegression) برای روند فروش</li>
              </ul>
              <p className="sales-method-note">
                ماه‌های بدون فروش (مثل فوریه) نادیده گرفته می‌شوند. پیش‌بینی از چند ماه اخیر موجود
                با وزن بیشتر برای ماه‌های نزدیک‌تر محاسبه می‌شود — وابستگی سال‌به‌سال (هر خرداد = خرداد قبل) فرض نمی‌شود.
              </p>
            </div>

            <div className="voice-quality">
              <span className="voice-quality-label">افق پیش‌بینی:</span>
              <div className="voice-quality-toggle" role="group">
                <button
                  type="button"
                  className={`voice-quality-btn${horizon === '1month' ? ' active' : ''}`}
                  disabled={busy}
                  onClick={() => setHorizon('1month')}
                >
                  ماه آینده
                </button>
                <button
                  type="button"
                  className={`voice-quality-btn${horizon === '3months' ? ' active' : ''}`}
                  disabled={busy}
                  onClick={() => setHorizon('3months')}
                >
                  ۳ ماه
                </button>
                <button
                  type="button"
                  className={`voice-quality-btn${horizon === '1year' ? ' active' : ''}`}
                  disabled={busy}
                  onClick={() => setHorizon('1year')}
                >
                  ۱ سال
                </button>
                <button
                  type="button"
                  className={`voice-quality-btn${horizon === 'auto' ? ' active' : ''}`}
                  disabled={busy}
                  onClick={() => setHorizon('auto')}
                >
                  خودکار
                </button>
              </div>
            </div>

            <input
              type="file"
              accept=".json,application/json"
              hidden
              id="sales-json-file"
              onChange={onFilePick}
            />

            <label className="cv-rate-field sales-json-field">
              <span className="sales-json-label-row">
                <span>JSON سفارش‌ها</span>
                <span
                  className={`sales-order-count${orderStats.valid ? '' : ' invalid'}`}
                  aria-live="polite"
                >
                  {orderStats.message}
                </span>
              </span>
              <textarea
                value={salesText}
                onChange={(e) => onSalesChange(e.target.value)}
                rows={22}
                spellCheck={false}
                disabled={busy}
                className="sales-json-textarea"
                placeholder='{"data":[...]}'
              />
            </label>

            <div className="sales-predict-bar">
              <div className="sales-toolbar">
                <label htmlFor="sales-json-file" className="pdf-btn sales-file-btn">
                  آپلود فایل JSON
                </label>
                <button
                  type="button"
                  className="pdf-btn"
                  onClick={() => setSalesText(JSON.stringify(SAMPLE_SALES, null, 2))}
                  disabled={busy}
                >
                  نمونه
                </button>
              </div>
              <button
                type="button"
                className="faq-add-btn sales-predict-btn"
                onClick={predict}
                disabled={busy || !salesText.trim()}
              >
                {busy ? 'در حال تحلیل…' : 'پیش‌بینی فروش'}
              </button>
            </div>

            {busy && (
              <div className="upload-skeleton voice-progress-box" aria-busy="true">
                <div className="sk-line sk-title" />
                <div className="sk-line" />
                <p className="sk-label">در حال تحلیل روند فروش و ساخت پیش‌بینی…</p>
              </div>
            )}
            {error && <p className="faq-error">{error}</p>}
          </section>

          {result && (
            <section className="voice-card cv-rate-result sales-result-card">
              <div className="cv-rate-head">
                <div>
                  <h2>نتیجه پیش‌بینی</h2>
                  <p className="voice-meta">
                    {result.data_range?.start_jalali || formatJalaliDay(result.data_range?.start)}
                    {' تا '}
                    {result.data_range?.end_jalali || formatJalaliDay(result.data_range?.end)}
                    {' · '}
                    {fmtNum(result.data_range?.orders)} سفارش
                  </p>
                </div>
                <div className={`cv-rank-badge ${confidenceClass(result.confidence)}`}>
                  <span className="cv-rank-value">{confidenceLabel(result.confidence)}</span>
                  <span className="cv-rank-label">اطمینان</span>
                </div>
              </div>

              <p className="cv-rate-summary">{result.summary}</p>

              <div className="sales-kpi-grid">
                <div className="sales-kpi-card highlight">
                  <span>پیش‌بینی ماه آینده</span>
                  <strong>{fmtNum(result.next_month?.revenue)}</strong>
                  <small>
                    {result.next_month?.label_jalali || formatChartPeriodLabel(result.next_month, 'monthly')}
                    {' · '}
                    {fmtNum(result.next_month?.orders)} سفارش
                  </small>
                </div>
                <div className="sales-kpi-card">
                  <span>فروش محقق‌شده</span>
                  <strong>{fmtNum(result.data_range?.revenue)}</strong>
                  <small>مجموع سفارش‌های نهایی در بازه داده</small>
                </div>
                <div className="sales-kpi-card">
                  <span>پیش‌بینی فروش (کل)</span>
                  <strong>{fmtNum(result.forecast_total?.revenue)}</strong>
                  <small>جمع پیش‌بینی ماه‌های آینده</small>
                </div>
                <div className="sales-kpi-card">
                  <span>تعداد سفارش (پیش‌بینی)</span>
                  <strong>{fmtNum(result.forecast_total?.orders)}</strong>
                  <small>برآورد تعداد سفارش در افق انتخاب‌شده</small>
                </div>
                <div className="sales-kpi-card">
                  <span>میانگین هر سفارش</span>
                  <strong>{fmtNum(result.forecast_total?.avg_order_value)}</strong>
                  <small>پیش‌بینی فروش ÷ تعداد سفارش</small>
                </div>
              </div>

              <div className="sales-chart-head">
                <h3>نمودار فروش (محقق‌شده + پیش‌بینی)</h3>
                <div className="voice-quality-toggle sales-chart-toggle" role="group" aria-label="بازه نمودار">
                  <button
                    type="button"
                    className={`voice-quality-btn${chartView === 'daily' ? ' active' : ''}`}
                    onClick={() => setChartView('daily')}
                  >
                    روزانه
                  </button>
                  <button
                    type="button"
                    className={`voice-quality-btn${chartView === 'weekly' ? ' active' : ''}`}
                    onClick={() => setChartView('weekly')}
                  >
                    هفتگی
                  </button>
                  <button
                    type="button"
                    className={`voice-quality-btn${chartView === 'monthly' ? ' active' : ''}`}
                    onClick={() => setChartView('monthly')}
                  >
                    ماهانه
                  </button>
                </div>
              </div>
              <SalesForecastChart
                series={result.chart_series?.[chartView] || result.monthly}
                granularity={chartView}
              />

              {result.model && (
                <div className="sales-model-box">
                  <h3>روش پیش‌بینی این تحلیل</h3>
                  <p className="sales-model-method">
                    <strong>روش:</strong>{' '}
                    {result.model.method_label
                      || (result.model.method_revenue === 'weighted_trend'
                        ? 'روند وزن‌دار ماه‌های اخیر'
                        : result.model.method_revenue === 'linear_regression'
                          ? 'رگرسیون خطی (scikit-learn)'
                          : 'میانگین ماهانه')}
                  </p>
                  <p className="sales-model-desc">
                    {result.model.method_description
                      || 'پیش‌بینی بر اساس روند فروش ماهانه محاسبه شده است.'}
                  </p>
                  {result.model.revenue?.months_used?.length > 0 && (
                    <p className="sales-model-months">
                      <strong>ماه‌های مبنا:</strong>{' '}
                      {result.model.revenue.months_used
                        .map((m) => formatChartPeriodLabel({ period: m }, 'monthly'))
                        .join('، ')}
                      {' '}
                      (ماه‌های بدون فروش در این لیست نیستند)
                    </p>
                  )}
                  <p className="sales-model-libs">
                    <strong>کتابخانه‌ها:</strong> {result.model.libraries?.join(' · ')}
                    {result.model.revenue?.r2 != null && (
                      <>
                        {' · '}
                        <strong>R²</strong>
                        {' '}
                        (میزان برازش مدل، نزدیک ۱ = دقیق‌تر)
                        {' '}
                        = {result.model.revenue.r2}
                      </>
                    )}
                    {result.model.revenue?.confidence && (
                      <>
                        {' · '}
                        <strong>اطمینان:</strong> {confidenceLabel(result.model.revenue.confidence)}
                        {' '}
                        (کیفیت پیش‌بینی با توجه به حجم داده)
                      </>
                    )}
                  </p>
                </div>
              )}

              <div className="cv-rate-columns">
                <div>
                  <h3>دلایل پیش‌بینی</h3>
                  <ul className="cv-rate-list">
                    {(result.reasons || []).map((item) => (
                      <li key={item}>{formatIsoDatesInText(item)}</li>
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

              <h3>جدول ماهانه (شمسی)</h3>
              <div className="cv-breakdown-table-wrap">
                <table className="cv-breakdown-table">
                  <thead>
                    <tr>
                      <th>ماه (شمسی)</th>
                      <th>فروش (ریال)</th>
                      <th>سفارش</th>
                      <th>نوع</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(result.monthly || []).map((row) => (
                      <tr key={`${row.period || row.month}-${row.type}`} className={row.type === 'forecast' ? 'sales-row-forecast' : ''}>
                        <td>{formatChartPeriodLabel(row, 'monthly') || row.label_jalali || row.month_jalali || row.month}</td>
                        <td>{fmtNum(row.revenue)}</td>
                        <td>{fmtNum(row.orders)}</td>
                        <td>{row.type === 'forecast' ? 'پیش‌بینی' : 'محقق‌شده'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <DimensionTable title="بر اساس شعبه" rows={result.by_branch} />
              <DimensionTable title="بر اساس کارشناس فروش" rows={result.by_staff} />
              <DimensionTable title="بر اساس مشتری" rows={result.by_customer} />
              <DimensionTable title="بر اساس محصول" rows={result.by_product} />
            </section>
          )}
        </div>
      </main>
    </div>
  )
}
