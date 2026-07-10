import React, { useEffect, useMemo, useRef, useState } from 'react'

const STOP = new Set([
  'و', 'در', 'به', 'از', 'که', 'را', 'با', 'این', 'آن', 'برای', 'یک', 'هم', 'یا',
  'است', 'هست', 'می', 'من', 'ما', 'شما', 'چه', 'چطور', 'چگونه', 'آیا', 'های', 'ها',
  'the', 'a', 'an', 'is', 'to', 'of', 'and', 'or', 'in', 'on', 'for',
])

function normalize(text) {
  return String(text || '')
    .toLowerCase()
    .replace(/ي/g, 'ی')
    .replace(/ك/g, 'ک')
}

function tokenize(text) {
  return normalize(text)
    .split(/[^\p{L}\p{N}]+/u)
    .filter((t) => t.length > 1 && !STOP.has(t))
}

function escapeRegExp(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

function splitParagraphs(answer) {
  const parts = []
  const re = /\n+/g
  let last = 0
  let m
  while ((m = re.exec(answer)) !== null) {
    if (m.index > last) {
      parts.push({ start: last, end: m.index, text: answer.slice(last, m.index) })
    }
    last = m.index + m[0].length
  }
  if (last < answer.length) {
    parts.push({ start: last, end: answer.length, text: answer.slice(last) })
  }
  if (parts.length === 0) {
    parts.push({ start: 0, end: answer.length, text: answer })
  }
  return parts
}

function scoreParagraph(text, qTokens) {
  if (!text.trim()) return 0
  const pTokens = tokenize(text)
  const overlap = pTokens.filter((t) => qTokens.has(t))
  let score = overlap.length * 2
  const norm = normalize(text)
  for (const t of qTokens) {
    if (t.length > 2 && norm.includes(t)) score += 1.5
  }
  score += overlap.length / Math.max(pTokens.length, 1)
  return score
}

/** All matching paragraph ranges, in document order. */
export function findAllRanges(answer, question, minScore = 1.5) {
  const qTokens = new Set(tokenize(question))
  if (!answer || qTokens.size === 0) return []

  const scored = []
  for (const p of splitParagraphs(answer)) {
    const score = scoreParagraph(p.text, qTokens)
    if (score >= minScore) {
      scored.push({ ...p, score })
    }
  }

  // Keep strong matches; if none, fall back to single best
  if (scored.length === 0) {
    let best = null
    for (const p of splitParagraphs(answer)) {
      const score = scoreParagraph(p.text, qTokens)
      if (!best || score > best.score) best = { ...p, score }
    }
    if (best && best.score > 0) return [best]
    return []
  }

  return scored.sort((a, b) => a.start - b.start)
}

function highlightTerms(text, question) {
  const terms = [...new Set(tokenize(question))]
    .filter((t) => t.length > 1)
    .sort((a, b) => b.length - a.length)
  if (!terms.length || !text) return text

  const pattern = new RegExp(`(${terms.map(escapeRegExp).join('|')})`, 'giu')
  const chunks = text.split(pattern)
  return chunks.map((chunk, i) => {
    if (!chunk) return null
    const isHit = terms.some((t) => normalize(chunk) === t)
    if (isHit) {
      return (
        <mark key={i} className="hit-term">
          {chunk}
        </mark>
      )
    }
    return <React.Fragment key={i}>{chunk}</React.Fragment>
  })
}

function buildSegments(answer, ranges) {
  if (!ranges.length) {
    return [{ type: 'plain', text: answer, rangeIndex: -1 }]
  }
  const segs = []
  let cursor = 0
  ranges.forEach((r, idx) => {
    if (r.start > cursor) {
      segs.push({
        type: 'plain',
        text: answer.slice(cursor, r.start),
        rangeIndex: -1,
      })
    }
    segs.push({
      type: 'hit',
      text: answer.slice(r.start, r.end),
      rangeIndex: idx,
    })
    cursor = r.end
  })
  if (cursor < answer.length) {
    segs.push({
      type: 'plain',
      text: answer.slice(cursor),
      rangeIndex: -1,
    })
  }
  return segs
}

/**
 * Render answer with scrollable highlights + next/prev when multiple matches.
 */
export function HighlightedAnswer({ text, question, className = 'assistant-text' }) {
  const answer = text || ''
  const q = question || ''
  const scrollRef = useRef(null)
  const hitRefs = useRef([])
  const [active, setActive] = useState(0)

  const ranges = useMemo(() => {
    if (!q.trim()) return []
    if (answer.length < 120) return []
    return findAllRanges(answer, q)
  }, [answer, q])

  const segments = useMemo(
    () => buildSegments(answer, ranges),
    [answer, ranges],
  )

  useEffect(() => {
    setActive(0)
  }, [answer, q])

  useEffect(() => {
    if (!ranges.length) return
    const el = hitRefs.current[active]
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center', inline: 'nearest' })
    }
  }, [active, ranges.length])

  const total = ranges.length
  const hasNav = total > 1

  function go(delta) {
    if (!total) return
    setActive((i) => (i + delta + total) % total)
  }

  if (!q.trim() || ranges.length === 0) {
    return (
      <div className={`answer-wrap ${className}`}>
        <div className="answer-scroll" ref={scrollRef}>
          <div className="answer-body">{highlightTerms(answer, q)}</div>
        </div>
      </div>
    )
  }

  return (
    <div className={`answer-wrap ${className} has-highlight`}>
      <div className="hit-nav" role="navigation" aria-label="نتایج هایلایت">
        <span className="hit-count">
          {active + 1} از {total}
        </span>
        {hasNav && (
          <div className="hit-nav-btns">
            <button
              type="button"
              className="hit-nav-btn"
              onClick={() => go(-1)}
              aria-label="نتیجه قبلی"
            >
              ↑ قبلی
            </button>
            <button
              type="button"
              className="hit-nav-btn"
              onClick={() => go(1)}
              aria-label="نتیجه بعدی"
            >
              بعدی ↓
            </button>
          </div>
        )}
      </div>

      <div className="answer-scroll" ref={scrollRef}>
        <div className="answer-body">
          {segments.map((seg, i) => {
            if (seg.type === 'plain') {
              return (
                <span key={i} className="answer-dim">
                  {seg.text}
                </span>
              )
            }
            const isActive = seg.rangeIndex === active
            return (
              <mark
                key={i}
                ref={(el) => {
                  hitRefs.current[seg.rangeIndex] = el
                }}
                className={`hit-block${isActive ? ' hit-active' : ''}`}
                data-hit-index={seg.rangeIndex}
              >
                {highlightTerms(seg.text, q)}
              </mark>
            )
          })}
        </div>
      </div>
    </div>
  )
}
