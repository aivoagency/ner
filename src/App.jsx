import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { HighlightedAnswer } from './highlight.jsx'
import { formatJalali } from './jalali.js'

export default function App() {
  const [conversations, setConversations] = useState([])
  const [activeId, setActiveId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [sideTab, setSideTab] = useState('history')
  const [faqs, setFaqs] = useState([])
  const [faqSaving, setFaqSaving] = useState(false)
  const [faqError, setFaqError] = useState('')
  const [faqForm, setFaqForm] = useState({
    title: '',
    value: '',
    category: '',
  })
  const [editingFaqId, setEditingFaqId] = useState(null)
  const [previewFaq, setPreviewFaq] = useState(null)
  const [uploadJob, setUploadJob] = useState(null) // { kind, fileName }
  const [categories, setCategories] = useState([])
  const [selectedCategory, setSelectedCategory] = useState('')
  const [pdfUploading, setPdfUploading] = useState(false)
  const [pdfStatus, setPdfStatus] = useState('')
  const [wordUploading, setWordUploading] = useState(false)
  const [wordStatus, setWordStatus] = useState('')
  const [imageUploading, setImageUploading] = useState(false)
  const [imageStatus, setImageStatus] = useState('')
  const [excelStatus, setExcelStatus] = useState('')
  const [excelBusy, setExcelBusy] = useState(false)
  const [importMode, setImportMode] = useState('append')
  const pdfInputRef = useRef(null)
  const wordInputRef = useRef(null)
  const imageInputRef = useRef(null)
  const excelInputRef = useRef(null)
  const messagesEl = useRef(null)
  const textareaEl = useRef(null)

  const isDocUploading = pdfUploading || wordUploading || imageUploading

  const loadConversations = useCallback(async () => {
    const res = await fetch('/api/conversations')
    const data = await res.json()
    setConversations(data.conversations || [])
  }, [])

  const loadFaqs = useCallback(async () => {
    const res = await fetch('/api/faqs')
    const data = await res.json()
    setFaqs(Array.isArray(data) ? data : [])
  }, [])

  const loadCategories = useCallback(async () => {
    const res = await fetch('/api/categories')
    const data = await res.json()
    setCategories(data.categories || [])
  }, [])

  useEffect(() => {
    loadConversations()
    loadCategories()
  }, [loadConversations, loadCategories])

  useEffect(() => {
    if (!previewFaq) return undefined
    function onKey(e) {
      if (e.key === 'Escape') setPreviewFaq(null)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [previewFaq])

  useEffect(() => {
    if (messagesEl.current) {
      messagesEl.current.scrollTop = messagesEl.current.scrollHeight
    }
  }, [messages, loading])

  useEffect(() => {
    const el = textareaEl.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`
  }, [input])

  function openFaqTab() {
    setSideTab('faq')
    loadFaqs()
    loadCategories()
  }

  async function addFaq(e) {
    e.preventDefault()
    setFaqError('')
    setFaqSaving(true)
    try {
      const payload = {
        title: faqForm.title.trim(),
        value: faqForm.value.trim(),
        category: faqForm.category.trim() || 'عمومی',
      }

      const res = editingFaqId
        ? await fetch(`/api/faqs/${editingFaqId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
          })
        : await fetch('/api/add-faq', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
          })

      const data = await res.json()
      if (!res.ok || data.success === false) {
        setFaqError(data.message || (editingFaqId ? 'ویرایش ناموفق بود' : 'افزودن ناموفق بود'))
        return
      }
      setFaqForm({ title: '', value: '', category: '' })
      setEditingFaqId(null)
      await loadFaqs()
      await loadCategories()
    } catch {
      setFaqError('اتصال به سرور برقرار نشد')
    } finally {
      setFaqSaving(false)
    }
  }

  function startEditFaq(f) {
    setEditingFaqId(f.id)
    setFaqForm({
      title: f.title || '',
      value: f.value || '',
      category: f.category || 'عمومی',
    })
    setFaqError('')
    setPdfStatus('')
  }

  function cancelEditFaq() {
    setEditingFaqId(null)
    setFaqForm({ title: '', value: '', category: '' })
    setFaqError('')
  }

  async function deleteFaq(id) {
    if (editingFaqId === id) cancelEditFaq()
    await fetch(`/api/faqs/${id}`, { method: 'DELETE' })
    await loadFaqs()
    await loadCategories()
  }

  async function exportBackup() {
    setExcelBusy(true)
    setExcelStatus('در حال ساخت بکاپ…')
    try {
      const res = await fetch('/api/backup/export')
      if (!res.ok) {
        const data = await res.json().catch(() => ({}))
        setExcelStatus(data.message || 'خروجی ناموفق بود')
        return
      }
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `ner_backup_${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.xlsx`
      a.click()
      URL.revokeObjectURL(url)
      setExcelStatus('بکاپ Excel دانلود شد')
    } catch {
      setExcelStatus('خطا در دانلود بکاپ')
    } finally {
      setExcelBusy(false)
    }
  }

  async function downloadFaqTemplate() {
    try {
      const res = await fetch('/api/backup/faq-template')
      if (!res.ok) return
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'faq_import_template.xlsx'
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      setExcelStatus('دانلود قالب ناموفق بود')
    }
  }

  async function onExcelSelected(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return

    if (!file.name.toLowerCase().endsWith('.xlsx')) {
      setExcelStatus('فقط فایل .xlsx مجاز است')
      return
    }

    if (importMode === 'replace') {
      const ok = window.confirm(
        'حالت جایگزینی همه FAQهای فعلی را پاک می‌کند. ادامه می‌دهید؟',
      )
      if (!ok) return
    }

    setExcelBusy(true)
    setExcelStatus('در حال ایمپورت FAQ…')
    try {
      const body = new FormData()
      body.append('file', file)
      body.append('mode', importMode)
      const res = await fetch('/api/backup/import-faqs', {
        method: 'POST',
        body,
      })
      const data = await res.json()
      if (!res.ok || !data.success) {
        setExcelStatus(data.message || 'ایمپورت ناموفق بود')
        return
      }
      setExcelStatus(
        `ایمپورت شد: ${data.imported} | رد شد: ${data.skipped} (${data.mode})`,
      )
      await loadFaqs()
      await loadCategories()
    } catch {
      setExcelStatus('خطا در ایمپورت Excel')
    } finally {
      setExcelBusy(false)
    }
  }

  async function onPdfSelected(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setPdfStatus('فقط فایل PDF مجاز است')
      return
    }

    setPdfUploading(true)
    setUploadJob({ kind: 'pdf', fileName: file.name })
    setPdfStatus('در حال استخراج و ذخیره…')
    setWordStatus('')
    setImageStatus('')
    try {
      const body = new FormData()
      body.append('file', file)
      const title = faqForm.title.trim() || file.name.replace(/\.pdf$/i, '')
      const category = faqForm.category.trim() || 'عمومی'
      body.append('title', title)
      body.append('category', category)
      body.append('save', '1')

      const res = await fetch('/api/upload-pdf', {
        method: 'POST',
        body,
      })
      const data = await res.json()
      if (!res.ok || !data.success) {
        setPdfStatus(data.message || 'استخراج ناموفق بود')
        if (data.text) {
          setFaqForm((p) => ({
            ...p,
            title: p.title || title,
            value: data.text,
            category: p.category || category,
          }))
        }
        return
      }

      setFaqForm({ title: '', value: '', category: '' })
      setPdfStatus(
        `ذخیره خودکار شد (${data.pages} صفحه، ${data.text.length.toLocaleString('fa-IR')} کاراکتر)`,
      )
      await loadFaqs()
      await loadCategories()
      if (data.faq) setPreviewFaq(data.faq)
    } catch {
      setPdfStatus('خطا در آپلود PDF')
    } finally {
      setPdfUploading(false)
      setUploadJob(null)
    }
  }

  async function onWordSelected(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return

    if (!file.name.toLowerCase().endsWith('.docx')) {
      setWordStatus('فقط فایل .docx مجاز است')
      return
    }

    setWordUploading(true)
    setUploadJob({ kind: 'word', fileName: file.name })
    setWordStatus('در حال استخراج و ذخیره…')
    setPdfStatus('')
    setImageStatus('')
    try {
      const body = new FormData()
      body.append('file', file)
      const title = faqForm.title.trim() || file.name.replace(/\.docx$/i, '')
      const category = faqForm.category.trim() || 'عمومی'
      body.append('title', title)
      body.append('category', category)
      body.append('save', '1')

      const res = await fetch('/api/upload-word', {
        method: 'POST',
        body,
      })
      const data = await res.json()
      if (!res.ok || !data.success) {
        setWordStatus(data.message || 'استخراج ناموفق بود')
        if (data.text) {
          setFaqForm((p) => ({
            ...p,
            title: p.title || title,
            value: data.text,
            category: p.category || category,
          }))
        }
        return
      }

      setFaqForm({ title: '', value: '', category: '' })
      setWordStatus(
        `ذخیره خودکار شد (${data.blocks} بخش، ${data.text.length.toLocaleString('fa-IR')} کاراکتر)`,
      )
      await loadFaqs()
      await loadCategories()
      if (data.faq) setPreviewFaq(data.faq)
    } catch {
      setWordStatus('خطا در آپلود Word')
    } finally {
      setWordUploading(false)
      setUploadJob(null)
    }
  }

  async function onImageSelected(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return

    const okExt = /\.(png|jpe?g|webp|gif|bmp|tiff?)$/i.test(file.name)
    if (!okExt) {
      setImageStatus('فرمت تصویر مجاز نیست')
      return
    }

    setImageUploading(true)
    setUploadJob({ kind: 'image', fileName: file.name })
    setImageStatus('در حال OCR و ذخیره…')
    setPdfStatus('')
    setWordStatus('')
    try {
      const body = new FormData()
      body.append('file', file)
      const title =
        faqForm.title.trim() || file.name.replace(/\.[^.]+$/i, '')
      const category = faqForm.category.trim() || 'عمومی'
      body.append('title', title)
      body.append('category', category)
      body.append('save', '1')

      const res = await fetch('/api/upload-image', {
        method: 'POST',
        body,
      })
      const data = await res.json()
      if (!res.ok || !data.success) {
        setImageStatus(data.message || 'OCR ناموفق بود')
        if (data.text) {
          setFaqForm((p) => ({
            ...p,
            title: p.title || title,
            value: data.text,
            category: p.category || category,
          }))
        }
        return
      }

      setFaqForm({ title: '', value: '', category: '' })
      setImageStatus(
        `ذخیره خودکار شد (OCR: ${data.lang}، ${data.text.length.toLocaleString('fa-IR')} کاراکتر)`,
      )
      await loadFaqs()
      await loadCategories()
      if (data.faq) setPreviewFaq(data.faq)
    } catch {
      setImageStatus('خطا در آپلود تصویر')
    } finally {
      setImageUploading(false)
      setUploadJob(null)
    }
  }

  async function loadConversation(id) {
    const res = await fetch(`/api/conversations/${id}`)
    if (!res.ok) return
    const data = await res.json()
    setActiveId(id)
    setMessages(data.messages || [])
    setSideTab('history')
    setInput('')
  }

  function startNewChat() {
    setActiveId(null)
    setMessages([])
    setInput('')
    setSideTab('history')
    textareaEl.current?.focus()
  }

  async function deleteConversation(id, e) {
    e?.stopPropagation()
    await fetch(`/api/conversations/${id}`, { method: 'DELETE' })
    if (activeId === id) {
      setActiveId(null)
      setMessages([])
    }
    await loadConversations()
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  async function sendMessage() {
    const text = input.trim()
    if (!text || loading) return

    setInput('')
    setLoading(true)

    // Always start a fresh current chat view (history stays in the sidebar)
    const tempId = `temp-${Date.now()}`
    setActiveId(null)
    setMessages([{ id: tempId, role: 'user', content: text }])

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          // New conversation every send — past chats only via sidebar
          conversationId: null,
          message: text,
          category: selectedCategory || null,
        }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || 'خطا')

      setActiveId(data.conversationId)
      setMessages([data.userMessage, data.assistantMessage])
      await loadConversations()
    } catch {
      setMessages([
        { id: `u-${Date.now()}`, role: 'user', content: text },
        {
          id: `e-${Date.now()}`,
          role: 'assistant',
          content: 'خطایی رخ داد. مطمئن شوید سرور پایتون روی پورت 5002 در حال اجراست.',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="shell">
      <aside className={`sidebar${sidebarOpen ? '' : ' closed'}`}>
        <div className="sidebar-inner">
          <div className="sidebar-top">
            <button className="new-chat" type="button" onClick={startNewChat}>
              <span>+</span> گفتگوی جدید
            </button>
            <button
              className="icon-btn"
              type="button"
              onClick={() => setSidebarOpen(false)}
              aria-label="بستن"
            >
              «
            </button>
          </div>

          <div className="side-tabs">
            <button
              type="button"
              className={`side-tab${sideTab === 'history' ? ' active' : ''}`}
              onClick={() => setSideTab('history')}
            >
              تاریخچه
            </button>
            <button
              type="button"
              className={`side-tab${sideTab === 'faq' ? ' active' : ''}`}
              onClick={openFaqTab}
            >
              FAQ
            </button>
          </div>

          {sideTab === 'history' ? (
            <ul className="conv-list">
              {conversations.length === 0 && (
                <li className="empty-hint">هنوز گفتگویی نیست</li>
              )}
              {conversations.map((c) => (
                <li key={c.id}>
                  <button
                    type="button"
                    className={`conv-item${activeId === c.id ? ' active' : ''}`}
                    onClick={() => loadConversation(c.id)}
                  >
                    <span className="conv-main">
                      <span className="conv-title">{c.title}</span>
                      <span className="conv-date">
                        {formatJalali(c.updated_at || c.created_at)}
                      </span>
                    </span>
                    <span
                      className="conv-del"
                      onClick={(e) => deleteConversation(c.id, e)}
                    >
                      ×
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <div className="faq-panel">
              <form className="faq-form" onSubmit={addFaq}>
                <input
                  value={faqForm.title}
                  onChange={(e) =>
                    setFaqForm((p) => ({ ...p, title: e.target.value }))
                  }
                  type="text"
                  placeholder="عنوان (فقط برچسب)"
                  required
                />
                <input
                  value={faqForm.category}
                  onChange={(e) =>
                    setFaqForm((p) => ({ ...p, category: e.target.value }))
                  }
                  type="text"
                  list="faq-category-options"
                  placeholder="دسته (مثلاً فنی)"
                  required
                />
                <datalist id="faq-category-options">
                  {categories.map((c) => (
                    <option key={c} value={c} />
                  ))}
                </datalist>
                <textarea
                  value={faqForm.value}
                  onChange={(e) =>
                    setFaqForm((p) => ({ ...p, value: e.target.value }))
                  }
                  placeholder="مقدار (برای NER و پاسخ)"
                  rows={4}
                  required
                />
                <div className="pdf-row">
                  <input
                    ref={pdfInputRef}
                    type="file"
                    accept="application/pdf,.pdf"
                    hidden
                    onChange={onPdfSelected}
                  />
                  <button
                    type="button"
                    className="pdf-btn"
                    disabled={isDocUploading}
                    onClick={() => pdfInputRef.current?.click()}
                  >
                    {pdfUploading ? '…' : 'آپلود PDF'}
                  </button>
                  <input
                    ref={wordInputRef}
                    type="file"
                    accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    hidden
                    onChange={onWordSelected}
                  />
                  <button
                    type="button"
                    className="pdf-btn"
                    disabled={isDocUploading}
                    onClick={() => wordInputRef.current?.click()}
                  >
                    {wordUploading ? '…' : 'آپلود Word'}
                  </button>
                  <input
                    ref={imageInputRef}
                    type="file"
                    accept="image/png,image/jpeg,image/webp,image/gif,image/bmp,image/tiff,.png,.jpg,.jpeg,.webp,.gif,.bmp,.tif,.tiff"
                    hidden
                    onChange={onImageSelected}
                  />
                  <button
                    type="button"
                    className="pdf-btn"
                    disabled={isDocUploading}
                    onClick={() => imageInputRef.current?.click()}
                  >
                    {imageUploading ? '…' : 'آپلود تصویر'}
                  </button>
                </div>
                <span className="pdf-hint">پس از اتمام، خودکار ذخیره می‌شود</span>
                {pdfStatus && <p className="pdf-status">{pdfStatus}</p>}
                {wordStatus && <p className="pdf-status">{wordStatus}</p>}
                {imageStatus && <p className="pdf-status">{imageStatus}</p>}
                {uploadJob && (
                  <div className="upload-skeleton" aria-busy="true">
                    <div className="sk-line sk-title" />
                    <div className="sk-line sk-meta" />
                    <div className="sk-line" />
                    <div className="sk-line" />
                    <div className="sk-line sk-short" />
                    <p className="sk-label">
                      در حال پردازش {uploadJob.kind === 'image' ? 'تصویر' : uploadJob.kind === 'word' ? 'Word' : 'PDF'}
                      {uploadJob.fileName ? `: ${uploadJob.fileName}` : ''}…
                    </p>
                  </div>
                )}
                <div className="excel-box">
                  <div className="pdf-row">
                    <button
                      type="button"
                      className="pdf-btn"
                      disabled={excelBusy}
                      onClick={exportBackup}
                    >
                      بکاپ Excel
                    </button>
                    <button
                      type="button"
                      className="pdf-btn"
                      disabled={excelBusy}
                      onClick={downloadFaqTemplate}
                    >
                      قالب FAQ
                    </button>
                  </div>
                  <div className="pdf-row">
                    <select
                      className="import-mode"
                      value={importMode}
                      onChange={(e) => setImportMode(e.target.value)}
                      disabled={excelBusy}
                    >
                      <option value="append">ایمپورت: افزودن</option>
                      <option value="replace">ایمپورت: جایگزینی همه</option>
                    </select>
                    <input
                      ref={excelInputRef}
                      type="file"
                      accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                      hidden
                      onChange={onExcelSelected}
                    />
                    <button
                      type="button"
                      className="pdf-btn"
                      disabled={excelBusy}
                      onClick={() => excelInputRef.current?.click()}
                    >
                      ایمپورت Excel
                    </button>
                  </div>
                  {excelStatus && <p className="pdf-status">{excelStatus}</p>}
                </div>
                <div className="faq-actions">
                  <button type="submit" className="faq-add-btn" disabled={faqSaving}>
                    {faqSaving ? '…' : editingFaqId ? 'ذخیره تغییرات' : 'افزودن FAQ'}
                  </button>
                  {editingFaqId && (
                    <button
                      type="button"
                      className="faq-cancel-btn"
                      onClick={cancelEditFaq}
                      disabled={faqSaving}
                    >
                      انصراف
                    </button>
                  )}
                </div>
                {faqError && <p className="faq-error">{faqError}</p>}
              </form>

              <ul className="conv-list faq-list">
                {uploadJob && (
                  <li className="faq-item faq-skeleton-item" aria-busy="true">
                    <div className="faq-item-main">
                      <div className="sk-line sk-title" />
                      <div className="sk-line sk-meta" />
                      <div className="sk-line" />
                      <div className="sk-line sk-short" />
                    </div>
                  </li>
                )}
                {faqs.length === 0 && !uploadJob && (
                  <li className="empty-hint">FAQای نیست</li>
                )}
                {faqs.map((f) => (
                  <li
                    key={f.id}
                    className={`faq-item${editingFaqId === f.id ? ' editing' : ''}`}
                  >
                    <button
                      type="button"
                      className="faq-item-main faq-preview-hit"
                      onClick={() => setPreviewFaq(f)}
                    >
                      <span className="faq-title">{f.title}</span>
                      <span className="faq-meta">{f.category || 'عمومی'}</span>
                      <span className="faq-result">{f.value}</span>
                    </button>
                    <div className="faq-item-actions">
                      <button
                        type="button"
                        className="faq-preview"
                        onClick={() => setPreviewFaq(f)}
                        aria-label="پیش‌نمایش"
                      >
                        ◎
                      </button>
                      <button
                        type="button"
                        className="faq-edit"
                        onClick={() => startEditFaq(f)}
                        aria-label="ویرایش"
                      >
                        ✎
                      </button>
                      <button
                        type="button"
                        className="conv-del faq-del"
                        onClick={() => deleteFaq(f.id)}
                        aria-label="حذف"
                      >
                        ×
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          {!sidebarOpen && (
            <button
              className="icon-btn"
              type="button"
              onClick={() => setSidebarOpen(true)}
              aria-label="باز کردن"
            >
              »
            </button>
          )}
          <h1>دستیار دانش</h1>
          <nav className="page-nav">
            <span className="nav-link active">گفتگو</span>
            <Link className="nav-link" to="/voice">
              صوت به متن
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
          </nav>
        </header>

        <div className="messages" ref={messagesEl}>
          {messages.length === 0 && !loading ? (
            <div className="empty-state">
              <h2>دستیار دانش</h2>
              <p>
                سؤال خود را بپرسید؛ پاسخ از پایگاه دانش FAQ انتخاب و در دیتابیس ذخیره
                می‌شود.
              </p>
            </div>
          ) : (
            <div className="thread">
              {messages.map((m, idx) => {
                const prev = idx > 0 ? messages[idx - 1] : null
                const question =
                  m.role === 'assistant' && prev?.role === 'user'
                    ? prev.content
                    : ''
                return (
                  <div key={m.id} className={`row ${m.role}`}>
                    {m.role === 'user' ? (
                      <div className="bubble-wrap">
                        <div className="bubble">{m.content}</div>
                        {m.created_at && (
                          <time className="msg-date">
                            {formatJalali(m.created_at)}
                          </time>
                        )}
                      </div>
                    ) : (
                      <div className="assistant-wrap">
                        <HighlightedAnswer text={m.content} question={question} />
                        {m.created_at && (
                          <time className="msg-date">
                            {formatJalali(m.created_at)}
                          </time>
                        )}
                      </div>
                    )}
                  </div>
                )
              })}
              {loading && <div className="thinking">در حال پاسخ…</div>}
            </div>          )}
        </div>

        <div className="composer-wrap">
          <div className="composer-box">
            <div className="composer-tools">
              <select
                className="category-select"
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                aria-label="دسته"
              >
                <option value="">همه دسته‌ها</option>
                {categories.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div className="composer">
              <textarea
                ref={textareaEl}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                rows={1}
                placeholder={
                  selectedCategory
                    ? `سؤال در دسته «${selectedCategory}»…`
                    : 'پیام خود را بنویسید…'
                }
                disabled={loading}
                onKeyDown={onKeyDown}
              />
              <button
                type="button"
                className="send"
                disabled={loading || !input.trim()}
                onClick={sendMessage}
                aria-label="ارسال"
              >
                ↑
              </button>
            </div>
          </div>
          <p className="footnote">
            با انتخاب دسته، فقط FAQهای همان دسته برای پاسخ استفاده می‌شوند.
          </p>
        </div>
      </main>

      {previewFaq && (
        <div
          className="modal-backdrop"
          role="presentation"
          onClick={() => setPreviewFaq(null)}
        >
          <div
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="faq-preview-title"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-head">
              <div>
                <h2 id="faq-preview-title">{previewFaq.title}</h2>
                <p className="modal-meta">{previewFaq.category || 'عمومی'}</p>
              </div>
              <button
                type="button"
                className="modal-close"
                onClick={() => setPreviewFaq(null)}
                aria-label="بستن"
              >
                ×
              </button>
            </div>
            <div className="modal-body">
              <HighlightedAnswer
                className="modal-value"
                text={previewFaq.value}
                question={
                  [...messages].reverse().find((m) => m.role === 'user')
                    ?.content || ''
                }
              />
            </div>
            <div className="modal-foot">
              <button
                type="button"
                className="pdf-btn"
                onClick={() => {
                  startEditFaq(previewFaq)
                  setPreviewFaq(null)
                  setSideTab('faq')
                }}
              >
                ویرایش
              </button>
              <button
                type="button"
                className="faq-add-btn modal-ok"
                onClick={() => setPreviewFaq(null)}
              >
                بستن
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
