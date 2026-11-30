import { useCallback, useState } from 'react'
import { AuthApiError } from '../services/api'
import type { AuthErrorData } from '../types'

export function useAsyncAction() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [errorCode, setErrorCode] = useState<string | null>(null)
  const [errorData, setErrorData] = useState<AuthErrorData | null>(null)
  const [info, setInfo] = useState<string | null>(null)

  const run = useCallback(async (action: () => Promise<void>) => {
    setLoading(true)
    setError(null)
    setErrorCode(null)
    setErrorData(null)
    setInfo(null)
    try {
      await action()
    } catch (err) {
      if (err instanceof AuthApiError) {
        setError(err.message)
        setErrorCode(err.code)
        setErrorData(err.data)
      } else {
        setError('خطای غیرمنتظره رخ داد.')
      }
    } finally {
      setLoading(false)
    }
  }, [])

  return { loading, error, errorCode, errorData, info, setError, setInfo, run }
}
