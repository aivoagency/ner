import SalesForecastChart from '../../SalesForecastChart.jsx'
import SegmentedControl, { CHART_VIEW_OPTIONS } from './SegmentedControl.jsx'

function toChartPayload(rows) {
  return (rows || []).map((row) => ({
    period: row.period,
    month: row.period,
    label_jalali: row.labelJalali,
    label_short: row.labelShort,
    revenue: row.revenue,
    orders: row.orders,
    type: row.type,
  }))
}

export default function SalesChartSection({ chartSeries, chartView, onChartViewChange }) {
  const series = chartSeries?.[chartView] || chartSeries?.monthly || []

  return (
    <div className="sa-chart-block">
      <div className="sales-chart-head">
        <h3>نمودار فروش (محقق‌شده + پیش‌بینی)</h3>
        <SegmentedControl
          options={CHART_VIEW_OPTIONS}
          value={chartView}
          onChange={onChartViewChange}
          className="sales-chart-toggle"
        />
      </div>

      {series.length > 0 ? (
        <SalesForecastChart series={toChartPayload(series)} granularity={chartView} />
      ) : (
        <p className="sa-muted">داده‌ای برای نمایش نمودار موجود نیست.</p>
      )}
    </div>
  )
}
