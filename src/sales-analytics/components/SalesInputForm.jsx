import { SAMPLE_SALES } from '../../salesPredictSample.js'
import SegmentedControl, { HORIZON_OPTIONS } from './SegmentedControl.jsx'
import ErrorAlert from './ErrorAlert.jsx'
import LoadingSkeleton from './LoadingSkeleton.jsx'

export default function SalesInputForm({
  salesText,
  horizon,
  orderStats,
  isLoading,
  error,
  onSalesChange,
  onHorizonChange,
  onFilePick,
  onLoadSample,
  onPredict,
}) {
  return (
    <section className="voice-card sa-input-card">
      <h2>داده فروش (JSON)</h2>
      <p className="voice-lead">
        JSON سفارش‌ها را وارد کنید. فقط سفارش‌های با وضعیت «نهایی» در تحلیل لحاظ می‌شوند.
      </p>

      <div className="sales-method-info">
        <h3>روش تحلیل</h3>
        <ul>
          <li><strong>pandas</strong> — تجمیع فروش ماهانه، شعبه، کارشناس و محصول</li>
          <li><strong>numpy</strong> — محاسبات سری زمانی</li>
          <li><strong>scikit-learn</strong> — رگرسیون خطی وزن‌دار برای روند فروش</li>
        </ul>
        <p className="sales-method-note">
          ماه‌های بدون فروش نادیده گرفته می‌شوند. ماه‌های اخیر وزن بیشتری دارند و فصلی‌سازی سال‌به‌سال اعمال نمی‌شود.
        </p>
      </div>

      <SegmentedControl
        label="افق پیش‌بینی"
        options={HORIZON_OPTIONS}
        value={horizon}
        onChange={onHorizonChange}
        disabled={isLoading}
        className="sa-horizon-control"
      />

      <input
        type="file"
        accept=".json,application/json"
        hidden
        id="sales-analytics-json-file"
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
          rows={18}
          spellCheck={false}
          disabled={isLoading}
          className="sales-json-textarea"
          placeholder='{"data":[...]}'
        />
      </label>

      <div className="sales-predict-bar">
        <div className="sales-toolbar">
          <label htmlFor="sales-analytics-json-file" className="pdf-btn sales-file-btn">
            آپلود JSON
          </label>
          <button
            type="button"
            className="pdf-btn"
            onClick={() => onLoadSample(SAMPLE_SALES)}
            disabled={isLoading}
          >
            نمونه
          </button>
        </div>
        <button
          type="button"
          className="faq-add-btn sales-predict-btn"
          onClick={onPredict}
          disabled={isLoading || !salesText.trim()}
        >
          {isLoading ? 'در حال تحلیل…' : 'اجرای تحلیل'}
        </button>
      </div>

      {isLoading && (
        <LoadingSkeleton message="در حال تحلیل روند فروش و ساخت پیش‌بینی…" />
      )}
      <ErrorAlert message={error} />
    </section>
  )
}
