import PageNav from './components/PageNav.jsx'
import SalesInputForm from './sales-analytics/components/SalesInputForm.jsx'
import SalesResultsView from './sales-analytics/components/SalesResultsView.jsx'
import EmptyState from './sales-analytics/components/EmptyState.jsx'
import { useSalesPredict } from './sales-analytics/useSalesPredict.js'

export default function SalesAnalyticsPage() {
  const {
    salesText,
    horizon,
    result,
    chartView,
    orderStats,
    isLoading,
    error,
    status,
    setHorizon,
    setChartView,
    updateSalesText,
    loadSample,
    loadFromFile,
    predict,
  } = useSalesPredict()

  async function onFilePick(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    try {
      await loadFromFile(file)
    } catch {
      // loadFromFile sets error state
    }
  }

  const showEmpty = !result && !isLoading && status !== 'error'

  return (
    <div className="shell voice-shell sales-shell sales-analytics-shell">
      <main className="main voice-main">
        <header className="topbar">
          <h1>تحلیل فروش</h1>
          <PageNav active="sales-analytics" />
        </header>

        <div className="voice-body">
          <SalesInputForm
            salesText={salesText}
            horizon={horizon}
            orderStats={orderStats}
            isLoading={isLoading}
            error={error}
            onSalesChange={updateSalesText}
            onHorizonChange={setHorizon}
            onFilePick={onFilePick}
            onLoadSample={loadSample}
            onPredict={predict}
          />

          {showEmpty && (
            <EmptyState
              title="هنوز تحلیلی اجرا نشده"
              description="JSON سفارش‌ها را وارد کنید و «اجرای تحلیل» را بزنید تا KPI، نمودار و تفکیک شعب/کارشناسان/محصولات نمایش داده شود."
            />
          )}

          <SalesResultsView
            result={result}
            chartView={chartView}
            onChartViewChange={setChartView}
          />
        </div>
      </main>
    </div>
  )
}
