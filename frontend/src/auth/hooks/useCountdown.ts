import { useEffect, useState } from 'react'

export function useCountdown(initialSeconds: number) {
  const [seconds, setSeconds] = useState(initialSeconds)

  useEffect(() => {
    setSeconds(initialSeconds)
  }, [initialSeconds])

  useEffect(() => {
    if (seconds <= 0) return
    const id = window.setInterval(() => {
      setSeconds((s) => (s <= 1 ? 0 : s - 1))
    }, 1000)
    return () => window.clearInterval(id)
  }, [seconds > 0]) // eslint-disable-line react-hooks/exhaustive-deps

  return {
    seconds,
    isDone: seconds <= 0,
    restart: (value: number) => setSeconds(value),
  }
}
