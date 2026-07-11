import SectionCard from './SectionCard.jsx'
import SalesResultHeader from './SalesResultHeader.jsx'
import SalesKpiGrid from './SalesKpiGrid.jsx'
import SalesNextPeriodCard from './SalesNextPeriodCard.jsx'
import SalesChartSection from './SalesChartSection.jsx'
import SalesMonthlyTable from './SalesMonthlyTable.jsx'
import SalesModelPanel from './SalesModelPanel.jsx'
import SalesInsightsPanel from './SalesInsightsPanel.jsx'
import SalesDimensionSection from './SalesDimensionSection.jsx'

export default function SalesResultsView({ result, chartView, onChartViewChange }) {
  if (!result) return null

  return (
    <SectionCard className="sales-result-card sa-results">
      <SalesResultHeader result={result} />
      <SalesKpiGrid result={result} />
      <SalesNextPeriodCard
        nextMonth={result.nextMonth}
        horizonMonths={result.horizonMonths}
      />
      <SalesChartSection
        chartSeries={result.chartSeries}
        chartView={chartView}
        onChartViewChange={onChartViewChange}
      />
      <SalesModelPanel model={result.model} />
      <SalesInsightsPanel
        reasons={result.reasons}
        recommendations={result.recommendations}
      />
      <SalesMonthlyTable rows={result.monthly} />

      <div className="sa-dimensions-grid">
        <SalesDimensionSection title="برترین شعب" rows={result.byBranch} />
        <SalesDimensionSection title="برترین کارشناسان" rows={result.byStaff} />
        <SalesDimensionSection title="برترین مشتریان" rows={result.byCustomer} />
        <SalesDimensionSection title="برترین محصولات" rows={result.byProduct} />
      </div>
    </SectionCard>
  )
}
