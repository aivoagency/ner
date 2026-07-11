const OPTIONS = [
  { value: '1month', label: 'ماه آینده' },
  { value: '3months', label: '۳ ماه' },
  { value: '1year', label: '۱ سال' },
  { value: 'auto', label: 'خودکار' },
]

export default function SegmentedControl({
  options = OPTIONS,
  value,
  onChange,
  disabled = false,
  label,
  className = '',
}) {
  return (
    <div className={`sa-segmented${className ? ` ${className}` : ''}`}>
      {label && <span className="sa-segmented-label">{label}</span>}
      <div className="voice-quality-toggle" role="group" aria-label={label}>
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            className={`voice-quality-btn${value === option.value ? ' active' : ''}`}
            disabled={disabled}
            onClick={() => onChange(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  )
}

export const HORIZON_OPTIONS = OPTIONS

export const CHART_VIEW_OPTIONS = [
  { value: 'daily', label: 'روزانه' },
  { value: 'weekly', label: 'هفتگی' },
  { value: 'monthly', label: 'ماهانه' },
]
