export default function SectionCard({ title, subtitle, actions, children, className = '' }) {
  return (
    <section className={`voice-card sa-section${className ? ` ${className}` : ''}`}>
      {(title || actions) && (
        <header className="sa-section-head">
          <div>
            {title && <h2>{title}</h2>}
            {subtitle && <p className="voice-meta">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      {children}
    </section>
  )
}
