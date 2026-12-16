import { useEffect, useState } from 'react'
import { api } from '../api.js'

// The list of active stores, plus the one matching `storeId` (if given).
export function useStores(storeId) {
  const [stores, setStores] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api('/stores').then(setStores).catch(setError)
  }, [])

  const store = stores?.find((s) => String(s.id) === String(storeId)) ?? null

  return { stores, store, error, loading: stores === null && !error }
}
