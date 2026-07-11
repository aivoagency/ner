import { useCallback, useMemo, useState } from 'react'
import { normalizeSalesResult } from './normalizeResult.js'
import { countOrdersInJson, parseSalesPayload } from './parseSalesInput.js'

const DEFAULT_HORIZON = '3months'

async function requestPrediction(sales, horizon) {
  const res = await fetch('/api/sales/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sales, horizon }),
  })

  const data = await res.json()
  if (!res.ok || !data?.success) {
    throw new Error(data?.message || 'پیش‌بینی ناموفق بود')
  }

  return normalizeSalesResult(data)
}

export function useSalesPredict() {
  const [salesText, setSalesText] = useState('')
  const [horizon, setHorizon] = useState(DEFAULT_HORIZON)
  const [result, setResult] = useState(null)
  const [chartView, setChartView] = useState('monthly')
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState('')

  const orderStats = useMemo(() => countOrdersInJson(salesText), [salesText])
  const isLoading = status === 'loading'

  const updateSalesText = useCallback((value) => {
    setSalesText(value)
    setError('')
  }, [])

  const loadSample = useCallback((sample) => {
    setSalesText(JSON.stringify(sample, null, 2))
    setError('')
    setResult(null)
    setStatus('idle')
  }, [])

  const loadFromFile = useCallback((file) => {
    if (!file) return Promise.resolve()

    return new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => {
        try {
          const parsed = JSON.parse(reader.result)
          setSalesText(JSON.stringify(parsed, null, 2))
          setError('')
          setResult(null)
          setStatus('idle')
          resolve()
        } catch {
          const message = 'فایل JSON نامعتبر است.'
          setError(message)
          reject(new Error(message))
        }
      }
      reader.onerror = () => reject(new Error('خواندن فایل ناموفق بود'))
      reader.readAsText(file, 'UTF-8')
    })
  }, [])

  const predict = useCallback(async () => {
    setStatus('loading')
    setError('')
    setResult(null)

    let sales
    try {
      sales = parseSalesPayload(salesText)
    } catch {
      setError('JSON نامعتبر است — داده فروش را بررسی کنید.')
      setStatus('error')
      return
    }

    try {
      const normalized = await requestPrediction(sales, horizon)
      setResult(normalized)
      setChartView('monthly')
      setStatus('success')
    } catch (err) {
      setError(err?.message || 'خطای ناشناخته')
      setStatus('error')
    }
  }, [horizon, salesText])

  return {
    salesText,
    horizon,
    result,
    chartView,
    orderStats,
    isLoading,
    error,
    status,
    setHorizon,
    setChartView,
    updateSalesText,
    loadSample,
    loadFromFile,
    predict,
  }
}
