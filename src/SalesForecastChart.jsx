import { useEffect, useRef, useState } from 'react'
import {
  formatChartPeriodLabel,
  shouldShowChartBarLabel,
} from './jalali.js'

const GRANULARITY_HINT = {
  daily: 'محور افقی: روز شمسی — روی هر میله کلیک کنید',
  weekly: 'محور افقی: هفته شمسی (شنبه تا جمعه) — روی هر میله کلیک کنید',
  monthly: 'محور افقی: ماه شمسی — روی هر میله کلیک کنید',
}

function fmtShort(n) {
  const v = Number(n) || 0
  if (v >= 1_000_000_000) return `${(v / 1_000_000_000).toFixed(1)} میلیارد`
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(0)} میلیون`
  if (v >= 1_000) return `${(v / 1_000).toFixed(0)} هزار`
  return String(Math.round(v))
}

function fmtNum(n) {
  return (Number(n) || 0).toLocaleString('fa-IR')
}

export default function SalesForecastChart({ series, granularity = 'monthly' }) {
  const data = series || []
  const wrapRef = useRef(null)
  const [containerW, setContainerW] = useState(640)
  const [selectedKey, setSelectedKey] = useState(null)

  useEffect(() => {
    const el = wrapRef.current
    if (!el) return undefined

    const sync = () => setContainerW(Math.max(320, Math.floor(el.clientWidth)))
    sync()

    const ro = new ResizeObserver(sync)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  useEffect(() => {
    setSelectedKey(null)
  }, [granularity, series])

  if (!data.length) return null

  const maxVal = Math.max(...data.map((d) => Number(d.revenue) || 0), 1)
  const height = 300
  const padL = 64
  const padR = 12
  const padT = 20
  const padB = granularity === 'daily' ? 72 : granularity === 'weekly' ? 60 : 52
  const chartW = containerW
  const innerW = chartW - padL - padR
  const chartH = height - padT - padB
  const n = data.length
  const gap = granularity === 'daily' && n > 40 ? 2 : n > 20 ? 4 : n > 10 ? 6 : 10
  const barW = Math.max(4, (innerW - (n - 1) * gap) / n)

  const points = data.map((row, i) => {
    const val = Number(row.revenue) || 0
    const h = (val / maxVal) * chartH
    const x = padL + i * (barW + gap)
    const y = padT + chartH - h
    const isForecast = row.type === 'forecast'
    const period = row.period || row.month
    const key = `${period}-${row.type}`
    return {
      ...row,
      key,
      val,
      h,
      x,
      y,
      cx: x + barW / 2,
      isForecast,
      showLabel: shouldShowChartBarLabel(i, period, granularity, n),
      label: formatChartPeriodLabel(row, granularity, true),
      fullLabel: formatChartPeriodLabel(row, granularity, false),
    }
  })

  const selected = points.find((p) => p.key === selectedKey) || null

  const linePath = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.cx} ${p.y}`)
    .join(' ')

  return (
    <div className="sales-chart-wrap">
      <div className="sales-chart-legend">
        <span className="sales-legend-item history">فروش محقق‌شده</span>
        <span className="sales-legend-item forecast">پیش‌بینی</span>
      </div>

      {selected && (
        <div className="sales-chart-hero">
          <div className="sales-chart-hero-main">
            <span className="sales-chart-hero-kicker">
              {granularity === 'daily' ? 'روز' : granularity === 'weekly' ? 'هفته' : 'ماه'}
            </span>
            <strong className="sales-chart-hero-title">{selected.fullLabel}</strong>
            <p className="sales-chart-hero-meta">
              فروش: {fmtNum(selected.val)} ریال
              {' · '}
              سفارش: {fmtNum(selected.orders || 0)}
            </p>
          </div>
          <div
            className={`sales-chart-badge${selected.isForecast ? ' forecast' : ' history'}`}
          >
            <span className="sales-chart-badge-value">
              {selected.isForecast ? 'پیش‌بینی' : 'محقق‌شده'}
            </span>
            <span className="sales-chart-badge-label">وضعیت</span>
          </div>
        </div>
      )}

      <div className="sales-chart-scroll" ref={wrapRef}>
        <svg
          className="sales-chart"
          viewBox={`0 0 ${chartW} ${height}`}
          role="img"
          aria-label="نمودار فروش محقق‌شده و پیش‌بینی"
        >
          {[0, 0.25, 0.5, 0.75, 1].map((t) => {
            const y = padT + chartH * (1 - t)
            const label = fmtShort(maxVal * t)
            return (
              <g key={t}>
                <line
                  x1={padL}
                  y1={y}
                  x2={chartW - padR}
                  y2={y}
                  className="sales-chart-grid"
                />
                <text x={padL - 8} y={y + 4} className="sales-chart-axis" textAnchor="end">
                  {label}
                </text>
              </g>
            )
          })}

          <path d={linePath} className="sales-chart-line" fill="none" />

          {points.map((p) => {
            const isActive = selectedKey === p.key
            return (
              <g
                key={p.key}
                className={`sales-chart-bar${isActive ? ' active' : ''}`}
                onClick={() => setSelectedKey(p.key)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    setSelectedKey(p.key)
                  }
                }}
                role="button"
                tabIndex={0}
                aria-label={`${p.fullLabel} · ${fmtNum(p.val)} ریال`}
                style={{ cursor: 'pointer' }}
              >
                <rect
                  x={p.x}
                  y={p.y}
                  width={barW}
                  height={Math.max(p.h, 2)}
                  rx={3}
                  className={p.isForecast ? 'sales-bar-forecast' : 'sales-bar-history'}
                />
                {isActive && (
                  <rect
                    x={p.x - 1}
                    y={p.y - 1}
                    width={barW + 2}
                    height={Math.max(p.h, 2) + 2}
                    rx={4}
                    className="sales-bar-active-ring"
                    fill="none"
                  />
                )}
                {p.showLabel && (
                  <text
                    x={p.cx}
                    y={height - (granularity === 'daily' ? 14 : 18)}
                    className={`sales-chart-label${granularity === 'daily' ? ' daily' : ''}`}
                    textAnchor="middle"
                    transform={
                      granularity === 'daily'
                        ? `rotate(-42, ${p.cx}, ${height - 14})`
                        : undefined
                    }
                  >
                    {p.label}
                  </text>
                )}
              </g>
            )
          })}
        </svg>
      </div>
      <p className="sales-chart-hint">
        {GRANULARITY_HINT[granularity] || GRANULARITY_HINT.monthly}
        {!selected && ' · برای جزئیات روی میله کلیک کنید'}
      </p>
    </div>
  )
}
