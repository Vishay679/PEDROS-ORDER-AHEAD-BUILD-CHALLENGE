import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'

import { api } from '../api.js'
import { useStores } from '../hooks/useStores.js'
import { loadPin, savePin } from '../storage.js'

// Shows a PIN pad until the right PIN for THIS store is entered, then
// renders the staff screen. The PIN is checked by the server; it is kept
// only in this browser tab (sessionStorage) and sent with every request.
//
// `children` is a function: children({ pin, store, lock }) => screen
export default function PinGate({ storeId, role, title, children }) {
  const { store, error: storeError, loading } = useStores(storeId)
  const [pin, setPin] = useState(() => loadPin(storeId, role))
  const [typed, setTyped] = useState('')
  const [error, setError] = useState(null)
  const [checking, setChecking] = useState(false)

  // useCallback keeps the same function between renders, so screens can
  // safely list it in their useEffect / useCallback dependencies.
  const lock = useCallback(() => {
    savePin(storeId, role, null)
    setPin(null)
  }, [storeId, role])

  async function submit(event) {
    event.preventDefault()
    setChecking(true)
    setError(null)

    try {
      const result = await api(`/stores/${storeId}/staff/check-pin`, { method: 'POST', pin: typed })

      if (role === 'MANAGER' && result.role !== 'MANAGER') {
        setError("That's the kitchen PIN. The manager screen needs the manager PIN.")
      } else {
        savePin(storeId, role, typed)
        setPin(typed)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setTyped('')
      setChecking(false)
    }
  }

  if (loading) return <main className="page narrow"><p className="muted">Loading…</p></main>

  if (storeError || !store) {
    return (
      <main className="page narrow">
        <p className="error">{storeError?.message || 'Store not found.'}</p>
        <Link to="/">Back to the start</Link>
      </main>
    )
  }

  if (pin) return children({ pin, store, lock })

  return (
    <main className="page narrow pin-page">
      <h1>{title}</h1>
      <p className="pin-store">Pedros {store.name}</p>

      <form onSubmit={submit}>
        <label>
          Enter the 4-digit {role === 'MANAGER' ? 'manager' : 'kitchen'} PIN
          <input
            className="pin-input"
            type="password"
            inputMode="numeric"
            pattern="[0-9]{4}"
            maxLength={4}
            autoFocus
            value={typed}
            onChange={(e) => setTyped(e.target.value.replace(/\D/g, ''))}
          />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="button big" disabled={typed.length !== 4 || checking}>
          {checking ? 'Checking…' : 'Open'}
        </button>
      </form>
    </main>
  )
}
