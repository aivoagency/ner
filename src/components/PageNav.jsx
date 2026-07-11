import { Link } from 'react-router-dom'

const LINKS = [
  { to: '/', id: 'chat', label: 'گفتگو' },
  { to: '/voice', id: 'voice', label: 'صوت به متن' },
  { to: '/remove-bg', id: 'remove-bg', label: 'حذف پس‌زمینه' },
  { to: '/cv-rate', id: 'cv-rate', label: 'امتیاز CV' },
  { to: '/sales-predict', id: 'sales-predict', label: 'پیش‌بینی فروش' },
  { to: '/sales-analytics', id: 'sales-analytics', label: 'تحلیل فروش' },
]

export default function PageNav({ active }) {
  return (
    <nav className="page-nav" aria-label="ناوبری صفحات">
      {LINKS.map(({ to, id, label }) =>
        active === id ? (
          <span key={id} className="nav-link active" aria-current="page">
            {label}
          </span>
        ) : (
          <Link key={id} className="nav-link" to={to}>
            {label}
          </Link>
        ),
      )}
    </nav>
  )
}
