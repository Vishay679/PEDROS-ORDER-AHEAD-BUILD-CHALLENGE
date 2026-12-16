import { useCallback, useEffect, useRef, useState } from 'react'

// Calls `load` now and then every `intervalMs`, so screens stay up to date
// without needing websockets.
//
// - Skips a round while the tab is hidden (saves Thandi's data and battery)
//   and refreshes straight away when the tab comes back.
// - Keeps showing the last good data if one request fails.
export function usePolling(load, intervalMs, enabled = true) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [lastUpdated, setLastUpdated] = useState(null)

  // Always call the latest `load` without restarting the timer.
  const loadRef = useRef(load)
  useEffect(() => {
    loadRef.current = load
  })

  const refresh = useCallback(async () => {
    try {
      const result = await loadRef.current()
      setData(result)
      setError(null)
      setLastUpdated(new Date())
    } catch (err) {
      setError(err)
    }
  }, [])

  useEffect(() => {
    if (!enabled) return

    refresh()

    const timer = setInterval(() => {
      if (!document.hidden) refresh()
    }, intervalMs)

    const onVisible = () => {
      if (!document.hidden) refresh()
    }
    document.addEventListener('visibilitychange', onVisible)

    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [enabled, intervalMs, refresh])

  return { data, error, lastUpdated, refresh }
}
