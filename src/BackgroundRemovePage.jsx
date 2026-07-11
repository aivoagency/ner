import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

function formatBytes(n) {
  const bytes = Number(n) || 0
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  if (bytes < 1024 * 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`
}

function base64ToBlobUrl(base64, mime) {
  const bin = atob(base64)
  const bytes = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i += 1) bytes[i] = bin.charCodeAt(i)
  const blob = new Blob([bytes], { type: mime })
  return URL.createObjectURL(blob)
}

export default function BackgroundRemovePage() {
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [pngUrl, setPngUrl] = useState('')
  const [webpUrl, setWebpUrl] = useState('')
  const [pngName, setPngName] = useState('')
  const [webpName, setWebpName] = useState('')
  const [pngSize, setPngSize] = useState(0)
  const [webpSize, setWebpSize] = useState(0)
  const [webpQuality, setWebpQuality] = useState(82)
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const inputRef = useRef(null)
  const pngUrlRef = useRef('')
  const webpUrlRef = useRef('')

  useEffect(() => {
    pngUrlRef.current = pngUrl
  }, [pngUrl])

  useEffect(() => {
    webpUrlRef.current = webpUrl
  }, [webpUrl])

  useEffect(() => {
    return () => {
      if (pngUrlRef.current) URL.revokeObjectURL(pngUrlRef.current)
      if (webpUrlRef.current) URL.revokeObjectURL(webpUrlRef.current)
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [previewUrl])

  function clearResults() {
    if (pngUrl) URL.revokeObjectURL(pngUrl)
    if (webpUrl) URL.revokeObjectURL(webpUrl)
    setPngUrl('')
    setWebpUrl('')
    setPngName('')
    setWebpName('')
    setPngSize(0)
    setWebpSize(0)
  }

  function onPick(e) {
    const picked = e.target.files?.[0]
    e.target.value = ''
    if (!picked) return

    setFile(picked)
    setError('')
    setStatus('')
    clearResults()

    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setPreviewUrl(URL.createObjectURL(picked))
  }

  async function process() {
    if (!file || busy) return

    setBusy(true)
    setError('')
    setStatus('۱/۳ حذف پس‌زمینه… ۲/۳ فشرده‌سازی… ۳/۳ تبدیل WebP…')
    clearResults()

    try {
      const form = new FormData()
      form.append('file', file)
      form.append('format', 'both')
      form.append('quality', String(webpQuality))

      const res = await fetch('/api/remove-background', { method: 'POST', body: form })
      const contentType = res.headers.get('content-type') || ''

      if (!res.ok) {
        let message = 'پردازش تصویر ناموفق بود'
        if (res.status === 404) {
          message = 'مسیر API یافت نشد — سرور Python را ری‌استارت کنید (python app.py)'
        } else {
          try {
            const data = await res.json()
            if (data?.message) message = data.message
          } catch {
            /* ignore */
          }
        }
        throw new Error(message)
      }

      if (!contentType.includes('application/json')) {
        throw new Error('پاسخ سرور نامعتبر است — سرور Python را ری‌استارت کنید')
      }

      const data = await res.json()
      if (!data?.success || !data?.png?.data || !data?.webp?.data) {
        throw new Error(data?.message || 'پردازش تصویر ناموفق بود')
      }

      setPngUrl(base64ToBlobUrl(data.png.data, 'image/png'))
      setWebpUrl(base64ToBlobUrl(data.webp.data, 'image/webp'))
      setPngName(data.png.filename || 'image_nobg.png')
      setWebpName(data.webp.filename || 'image_nobg.webp')
      setPngSize(data.png.size || 0)
      setWebpSize(data.webp.size || 0)
      setStatus('پس‌زمینه حذف شد، تصویر فشرده و به WebP تبدیل شد.')
    } catch (err) {
      setError(err?.message || 'خطای ناشناخته')
      setStatus('')
    } finally {
      setBusy(false)
    }
  }

  function download(url, name) {
    if (!url) return
    const a = document.createElement('a')
    a.href = url
    a.download = name
    a.click()
  }

  const savedPercent =
    pngSize > 0 && webpSize > 0
      ? Math.max(0, Math.round((1 - webpSize / pngSize) * 100))
      : 0

  return (
    <div className="shell voice-shell">
      <main className="main voice-main">
        <header className="topbar">
          <h1>حذف پس‌زمینه تصویر</h1>
          <nav className="page-nav">
            <Link className="nav-link" to="/">
              گفتگو
            </Link>
            <Link className="nav-link" to="/voice">
              صوت به متن
            </Link>
            <Link className="nav-link" to="/cv-rate">
              امتیاز CV
            </Link>
            <Link className="nav-link" to="/sales-predict">
              پیش‌بینی فروش
            </Link>
            <span className="nav-link active">حذف پس‌زمینه</span>
          </nav>
        </header>

        <div className="voice-body">
          <section className="voice-card">
            <h2>آپلود تصویر</h2>
            <p className="voice-lead">
              تصویر را انتخاب کنید: پس‌زمینه حذف می‌شود، سپس فشرده‌سازی و تبدیل به WebP انجام می‌شود.
              خروجی: PNG شفاف + WebP فشرده — حداکثر ۱۵ مگابایت
            </p>

            <div className="voice-quality">
              <span className="voice-quality-label">کیفیت WebP:</span>
              <input
                type="range"
                min="40"
                max="95"
                value={webpQuality}
                disabled={busy}
                onChange={(e) => setWebpQuality(Number(e.target.value))}
                className="bg-quality-range"
              />
              <span className="voice-quality-hint">{webpQuality}%</span>
            </div>
            <p className="voice-quality-hint">
              کیفیت پایین‌تر = حجم کمتر. برای وب معمولاً ۷۵–۸۵ مناسب است.
            </p>

            <input
              ref={inputRef}
              type="file"
              accept="image/png,image/jpeg,image/webp,image/gif,image/bmp,image/tiff,.png,.jpg,.jpeg,.webp,.gif,.bmp,.tif,.tiff"
              hidden
              onChange={onPick}
            />

            <div className="voice-actions">
              <button
                type="button"
                className="pdf-btn"
                onClick={() => inputRef.current?.click()}
                disabled={busy}
              >
                انتخاب تصویر
              </button>
              <button
                type="button"
                className="faq-add-btn"
                onClick={process}
                disabled={busy || !file}
              >
                {busy ? 'در حال پردازش…' : 'پردازش تصویر'}
              </button>
            </div>

            {file && (
              <p className="voice-file">
                فایل: <strong>{file.name}</strong>
                {file.size ? ` (${formatBytes(file.size)})` : ''}
              </p>
            )}

            {busy && (
              <div className="upload-skeleton voice-progress-box" aria-busy="true">
                <div className="sk-line sk-title" />
                <div className="sk-line sk-meta" />
                <div className="sk-line" />
                <p className="sk-label">{status || 'در حال پردازش…'}</p>
              </div>
            )}

            {status && !busy && <p className="voice-meta">{status}</p>}
            {error && <p className="faq-error">{error}</p>}
          </section>

          {(previewUrl || pngUrl || webpUrl) && (
            <section className="voice-card bg-remove-preview-card">
              <div className="bg-remove-preview-grid">
                {previewUrl && (
                  <div className="bg-remove-preview-col">
                    <h3>تصویر اصلی</h3>
                    <div className="bg-remove-preview-frame">
                      <img src={previewUrl} alt="تصویر اصلی" />
                    </div>
                  </div>
                )}
                {pngUrl && (
                  <div className="bg-remove-preview-col">
                    <div className="voice-result-head">
                      <h3>PNG (شفاف)</h3>
                      <button
                        type="button"
                        className="pdf-btn"
                        onClick={() => download(pngUrl, pngName)}
                      >
                        دانلود PNG
                      </button>
                    </div>
                    <div className="bg-remove-preview-frame checkerboard">
                      <img src={pngUrl} alt="PNG بدون پس‌زمینه" />
                    </div>
                    {pngSize > 0 && (
                      <p className="voice-meta">
                        حجم: {formatBytes(pngSize)}
                        {pngName ? ` · ${pngName}` : ''}
                      </p>
                    )}
                  </div>
                )}
                {webpUrl && (
                  <div className="bg-remove-preview-col">
                    <div className="voice-result-head">
                      <h3>WebP (فشرده)</h3>
                      <button
                        type="button"
                        className="faq-add-btn"
                        onClick={() => download(webpUrl, webpName)}
                      >
                        دانلود WebP
                      </button>
                    </div>
                    <div className="bg-remove-preview-frame checkerboard">
                      <img src={webpUrl} alt="WebP فشرده" />
                    </div>
                    {webpSize > 0 && (
                      <p className="voice-meta">
                        حجم: {formatBytes(webpSize)}
                        {savedPercent > 0 ? ` · ${savedPercent}% کوچک‌تر از PNG` : ''}
                        {webpName ? ` · ${webpName}` : ''}
                      </p>
                    )}
                  </div>
                )}
              </div>
            </section>
          )}
        </div>
      </main>
    </div>
  )
}
