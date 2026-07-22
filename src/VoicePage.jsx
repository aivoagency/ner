import { useCallback, useEffect, useRef, useState } from 'react'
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

export default function VoicePage() {
  const [file, setFile] = useState(null)
  const [text, setText] = useState('')
  const [meta, setMeta] = useState(null)
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState('عمومی')
  const [saveAsFaq, setSaveAsFaq] = useState(false)
  const [qualityMode, setQualityMode] = useState(() => {
    try {
      return localStorage.getItem('voiceQualityMode') === 'fast' ? 'fast' : 'accurate'
    } catch {
      return 'accurate'
    }
  })
  const [progress, setProgress] = useState(null)
  const [model, setModel] = useState(null)
  const [modelBusy, setModelBusy] = useState(false)
  const inputRef = useRef(null)
  const pollRef = useRef(null)

  const applyModelPayload = useCallback((data) => {
    if (!data) return
    setModel({
      name: data.name,
      displayName: data.display_name || data.name,
      repo_id: data.repo_id,
      ready: !!data.ready,
      size_bytes: data.size_bytes,
      expected_bytes: data.expected_bytes,
      cached_bytes: data.cached_bytes,
      phase: data.phase,
      downloaded: data.downloaded,
      total: data.total,
      percent: data.percent,
      message: data.message,
      can_download: !!data.can_download,
      can_pause: !!data.can_pause,
      can_resume: !!data.can_resume,
    })
    if (
      data.phase === 'downloading' ||
      data.phase === 'paused' ||
      data.phase === 'pausing' ||
      data.phase === 'error' ||
      (!data.ready && (data.downloaded > 0 || data.cached_bytes > 0))
    ) {
      setProgress({
        phase: data.phase,
        downloaded: data.downloaded || data.cached_bytes || 0,
        total: data.total || data.expected_bytes || 0,
        percent: data.percent || 0,
        message: data.message,
      })
    }
  }, [])

  const refreshModel = useCallback(async () => {
    try {
      const res = await fetch('/api/transcribe/model')
      const data = await res.json()
      if (data?.success) applyModelPayload(data)
    } catch {
      /* ignore */
    }
  }, [applyModelPayload])

  function stopPolling() {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }

  function startPolling() {
    stopPolling()
    const tick = async () => {
      try {
        const res = await fetch('/api/transcribe/progress')
        const data = await res.json()
        if (!data?.success) return
        if (data.model) applyModelPayload(data.model)
        setProgress({
          phase: data.phase,
          downloaded: data.downloaded,
          total: data.total,
          percent: data.percent,
          message: data.message,
        })
        if (data.model?.ready && data.phase !== 'downloading') {
          // keep polling lightly until ready settles
        }
      } catch {
        /* ignore transient poll errors */
      }
    }
    tick()
    pollRef.current = setInterval(tick, 400)
  }

  useEffect(() => {
    refreshModel()
    return () => stopPolling()
  }, [refreshModel])

  useEffect(() => {
    if (
      model?.phase === 'downloading' ||
      model?.phase === 'paused' ||
      model?.phase === 'pausing'
    ) {
      startPolling()
      return () => stopPolling()
    }
    if (model?.ready || model?.phase === 'error') stopPolling()
    return undefined
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [model?.phase, model?.ready])

  function onPick(e) {
    const f = e.target.files?.[0] || null
    setFile(f)
    setText('')
    setMeta(null)
    setError('')
    setStatus('')
    if (f && !title.trim()) {
      setTitle(f.name.replace(/\.[^.]+$/, '') || '')
    }
  }

  async function modelAction(path) {
    setModelBusy(true)
    setError('')
    try {
      const res = await fetch(path, { method: 'POST' })
      const data = await res.json()
      if (!res.ok || data.success === false) {
        setError(data.message || 'عملیات مدل ناموفق بود')
        return
      }
      applyModelPayload(data)
      if (
        data.phase === 'downloading' ||
        data.phase === 'pausing' ||
        path.includes('download') ||
        path.includes('resume')
      ) {
        startPolling()
      }
      await refreshModel()
    } catch (err) {
      setError(err?.message || 'خطای شبکه')
    } finally {
      setModelBusy(false)
    }
  }

  function setQuality(mode) {
    setQualityMode(mode)
    try {
      localStorage.setItem('voiceQualityMode', mode)
    } catch {
      /* ignore */
    }
  }

  async function transcribe() {
    if (!file || busy) return
    if (!model?.ready) {
      setError('ابتدا مدل Whisper را دانلود کنید.')
      return
    }
    setBusy(true)
    setError('')
    setStatus(
      qualityMode === 'accurate'
        ? 'در حال تبدیل صوت به متن (حالت دقیق)…'
        : 'در حال تبدیل صوت به متن (حالت سریع)…',
    )
    setText('')
    setMeta(null)
    startPolling()

    try {
      const form = new FormData()
      form.append('file', file)
      form.append('quality', qualityMode)
      if (saveAsFaq) {
        form.append('save', '1')
        form.append('title', title.trim() || file.name)
        form.append('category', category.trim() || 'عمومی')
      }

      const res = await fetch('/api/transcribe', {
        method: 'POST',
        body: form,
      })
      const data = await res.json()
      if (!res.ok || data.success === false) {
        setError(data.message || 'تبدیل ناموفق بود')
        setStatus('')
        return
      }

      setText(data.text || '')
      setMeta({
        duration: data.duration,
        language: data.language,
        filename: data.filename,
        saved: data.saved,
        qualityMode: data.quality_mode || qualityMode,
      })
      setStatus(
        data.saved
          ? 'متن استخراج و به‌عنوان FAQ ذخیره شد.'
          : 'متن با موفقیت استخراج شد.',
      )
    } catch (err) {
      setError(err?.message || 'خطای شبکه')
      setStatus('')
    } finally {
      stopPolling()
      setBusy(false)
      await refreshModel()
    }
  }

  function copyText() {
    if (!text) return
    navigator.clipboard?.writeText(text).then(
      () => setStatus('متن کپی شد.'),
      () => setError('کپی ناموفق بود'),
    )
  }

  const isDownloading = model?.phase === 'downloading' || progress?.phase === 'downloading'
  const isPausing = model?.phase === 'pausing' || progress?.phase === 'pausing'
  const isPaused = model?.phase === 'paused' || progress?.phase === 'paused'
  const isDlError = model?.phase === 'error' || progress?.phase === 'error'
  const showDlBar =
    isDownloading ||
    isPausing ||
    isPaused ||
    isDlError ||
    (!model?.ready && (progress?.downloaded > 0 || model?.cached_bytes > 0))
  const dlDownloaded = Math.min(
    progress?.downloaded || model?.cached_bytes || 0,
    progress?.total || model?.expected_bytes || Infinity,
  )
  const dlTotal = progress?.total || model?.expected_bytes || 0
  const percent = model?.percent ?? (dlTotal > 0 ? Math.min(100, (dlDownloaded * 100) / dlTotal) : 0)
  const canDownload = model?.can_download ?? (!model?.ready && !isDownloading && !isPausing)
  const canPause = model?.can_pause ?? isDownloading
  const canResume = model?.can_resume ?? (
    !model?.ready && !isDownloading && !isPausing && (isPaused || isDlError || dlDownloaded > 0)
  )

  return (
    <div className="shell voice-shell">
      <main className="main voice-main">
        <header className="topbar">
          <h1>صوت به متن (فارسی)</h1>
          <nav className="page-nav">
            <Link className="nav-link" to="/">
              گفتگو
            </Link>
            <Link className="nav-link" to="/remove-bg">
              حذف پس‌زمینه
            </Link>
            <Link className="nav-link" to="/cv-rate">
              امتیاز CV
            </Link>
            <Link className="nav-link" to="/sales-predict">
              پیش‌بینی فروش
            </Link>
            <span className="nav-link active">صوت به متن</span>
          </nav>
        </header>

        <div className="voice-body">
          <section className="voice-card model-card">
            <h2>مدل Whisper</h2>
            {model?.ready ? (
              <div className="model-ready">
                <p className="model-ready-line">
                  مدل آماده است:
                  {' '}
                  <strong>Whisper {model.displayName || model.name}</strong>
                </p>
                <p className="voice-meta">
                  حجم: {formatBytes(model.size_bytes || model.cached_bytes)}
                  {model.repo_id ? ` · ${model.repo_id}` : ''}
                </p>
              </div>
            ) : (
              <>
                <p className="voice-lead">
                  مدل هنوز کامل دانلود نشده. می‌توانید قبل از آپلود صوت، دانلود را شروع، متوقف یا ادامه دهید.
                  {model?.name ? (
                    <>
                      {' '}
                      مدل هدف: <strong>Whisper {model.displayName || model.name}</strong>
                      {model.expected_bytes
                        ? ` (حدود ${formatBytes(model.expected_bytes)})`
                        : ''}
                    </>
                  ) : null}
                </p>

                <div className="voice-actions">
                  <button
                    type="button"
                    className="faq-add-btn"
                    disabled={modelBusy || !canDownload || model?.ready}
                    onClick={() => modelAction('/api/transcribe/model/download')}
                  >
                    دانلود
                  </button>
                  <button
                    type="button"
                    className="pdf-btn"
                    disabled={modelBusy || !canPause}
                    onClick={() => modelAction('/api/transcribe/model/pause')}
                  >
                    توقف
                  </button>
                  <button
                    type="button"
                    className="pdf-btn"
                    disabled={modelBusy || !(canResume || isPausing) || model?.ready || isDownloading}
                    onClick={() => modelAction('/api/transcribe/model/resume')}
                  >
                    ادامه
                  </button>
                </div>

                {(showDlBar || isDownloading || isPaused || isPausing || isDlError) && (
                  <div className="dl-progress" role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}>
                    <p className={`sk-label${isDlError ? ' faq-error' : ''}`}>
                      {progress?.message || model?.message || (
                        isPausing
                          ? 'در حال توقف دانلود…'
                          : isPaused
                            ? 'دانلود متوقف شده'
                            : isDlError
                              ? 'خطا در دانلود'
                              : 'در حال دانلود…'
                      )}
                    </p>
                    <div className="dl-progress-bar">
                      <div
                        className={`dl-progress-fill${dlTotal > 0 ? '' : ' indeterminate'}`}
                        style={dlTotal > 0 ? { width: `${percent}%` } : undefined}
                      />
                    </div>
                    <div className="dl-progress-meta">
                      <span>
                        دانلود شده: <strong>{formatBytes(dlDownloaded)}</strong>
                      </span>
                      <span>
                        حجم کل: <strong>{dlTotal > 0 ? formatBytes(dlTotal) : '…'}</strong>
                      </span>
                      <span>
                        پیشرفت: <strong>{dlTotal > 0 ? `${Number(percent).toFixed(1)}٪` : '…'}</strong>
                      </span>
                    </div>
                  </div>
                )}
              </>
            )}
          </section>

          <section className="voice-card">
            <h2>آپلود فایل صوتی</h2>
            <p className="voice-lead">
              فایل صوتی فارسی را انتخاب کنید تا به متن UTF-8 تبدیل شود.
              فرمت‌ها: wav، mp3، m4a، ogg، flac، webm
            </p>

            <div className="voice-quality">
              <span className="voice-quality-label">کیفیت تبدیل:</span>
              <div className="voice-quality-toggle" role="group" aria-label="کیفیت تبدیل">
                <button
                  type="button"
                  className={`voice-quality-btn${qualityMode === 'fast' ? ' active' : ''}`}
                  disabled={busy}
                  onClick={() => setQuality('fast')}
                >
                  سریع
                </button>
                <button
                  type="button"
                  className={`voice-quality-btn${qualityMode === 'accurate' ? ' active' : ''}`}
                  disabled={busy}
                  onClick={() => setQuality('accurate')}
                >
                  دقیق
                </button>
              </div>
              <p className="voice-quality-hint">
                {qualityMode === 'accurate'
                  ? 'دقت بالاتر — برای مصاحبه، جلسات و متن رسمی پیشنهاد می‌شود.'
                  : 'سرعت بالاتر — برای یادداشت‌های کوتاه مناسب است.'}
              </p>
            </div>

            <input
              ref={inputRef}
              type="file"
              accept="audio/*,.wav,.mp3,.m4a,.ogg,.flac,.webm,.aac"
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
                انتخاب فایل
              </button>
              <button
                type="button"
                className="faq-add-btn"
                onClick={transcribe}
                disabled={busy || !file || !model?.ready}
              >
                {busy ? 'در حال تبدیل…' : 'تبدیل به متن'}
              </button>
            </div>

            {!model?.ready && (
              <p className="voice-meta">برای تبدیل صوت، ابتدا مدل را دانلود کنید.</p>
            )}

            {file && (
              <p className="voice-file">
                فایل: <strong>{file.name}</strong>
                {file.size ? ` (${(file.size / 1024 / 1024).toFixed(2)} MB)` : ''}
              </p>
            )}

            <label className="voice-check">
              <input
                type="checkbox"
                checked={saveAsFaq}
                onChange={(e) => setSaveAsFaq(e.target.checked)}
                disabled={busy}
              />
              ذخیره به‌عنوان FAQ پس از تبدیل
            </label>

            {saveAsFaq && (
              <div className="voice-faq-fields">
                <input
                  type="text"
                  placeholder="عنوان FAQ"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  disabled={busy}
                />
                <input
                  type="text"
                  placeholder="دسته"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  disabled={busy}
                />
              </div>
            )}

            {busy && (
              <div className="upload-skeleton voice-progress-box" aria-busy="true">
                <div className="sk-line sk-title" />
                <div className="sk-line sk-meta" />
                <div className="sk-line" />
                <div className="sk-line sk-short" />
                <p className="sk-label">
                  {progress?.message || 'در حال تبدیل صوت به متن…'}
                </p>
              </div>
            )}

            {status && <p className="pdf-status">{status}</p>}
            {error && <p className="faq-error">{error}</p>}
          </section>

          {(text || meta) && (
            <section className="voice-card">
              <div className="voice-result-head">
                <h2>متن استخراج‌شده</h2>
                <button type="button" className="pdf-btn" onClick={copyText}>
                  کپی
                </button>
              </div>
              {meta && (
                <p className="voice-meta">
                  {meta.filename}
                  {meta.duration != null ? ` · ${meta.duration} ثانیه` : ''}
                  {meta.language ? ` · زبان: ${meta.language}` : ''}
                  {meta.qualityMode
                    ? ` · حالت: ${meta.qualityMode === 'accurate' ? 'دقیق' : 'سریع'}`
                    : ''}
                </p>
              )}
              <textarea
                className="voice-text"
                value={text}
                onChange={(e) => setText(e.target.value)}
                rows={14}
                dir="rtl"
              />
            </section>
          )}
        </div>
      </main>
    </div>
  )
}
