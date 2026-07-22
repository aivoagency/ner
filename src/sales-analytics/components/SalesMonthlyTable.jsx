import { formatPeriodLabel, fmtCurrency, fmtNum } from '../formatters.js'

export default function SalesMonthlyTable({ rows }) {
  if (!rows?.length) return null

  return (
    <div className="sa-monthly-table">
      <h3>جدول ماهانه (شمسی)</h3>
      <div className="cv-breakdown-table-wrap">
        <table className="cv-breakdown-table">
          <thead>
            <tr>
              <th>ماه (شمسی)</th>
              <th>فروش (ریال)</th>
              <th>بازه پیش‌بینی</th>
              <th>سفارش</th>
              <th>نوع</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const key = `${row.period}-${row.type}`
              return (
                <tr
                  key={key}
                  className={row.type === 'forecast' ? 'sales-row-forecast' : ''}
                >
                  <td>{formatPeriodLabel(row, 'monthly')}</td>
                  <td>{fmtCurrency(row.revenue)}</td>
                  <td>
                    {row.type === 'forecast' && row.revenueLower != null && row.revenueUpper != null
                      ? `${fmtNum(row.revenueLower)} – ${fmtNum(row.revenueUpper)}`
                      : '—'}
                  </td>
                  <td>{fmtNum(row.orders)}</td>
                  <td>{row.type === 'forecast' ? 'پیش‌بینی' : 'محقق‌شده'}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
