export default function LoadingSkeleton({ message = 'در حال تحلیل…' }) {
  return (
    <div className="upload-skeleton voice-progress-box" aria-busy="true" aria-live="polite">
      <div className="sk-line sk-title" />
      <div className="sk-line" />
      <p className="sk-label">{message}</p>
    </div>
  )
}
