export default function ErrorAlert({ message }) {
  if (!message) return null
  return (
    <p className="faq-error" role="alert">
      {message}
    </p>
  )
}
