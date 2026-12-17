import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'

import { api } from '../api.js'
import { minutesSince, timeAgo } from '../format.js'
import { usePolling } from '../hooks/usePolling.js'
import PinGate from '../components/PinGate.jsx'

// Sipho has greasy hands and no time to read: three columns, big numbers,
// one big button per order that always means "next step".
const COLUMNS = [
  { status: 'PENDING', title: 'New', button: 'Start cooking' },
  { status: 'PREPARING', title: 'Cooking', button: 'Ready ✓' },
  { status: 'READY', title: 'Waiting for pickup', button: 'Collected' },
]

export default function Kitchen() {
  const { storeId } = useParams()

  return (
    <PinGate storeId={storeId} role="KITCHEN" title="Kitchen screen">
      {({ pin, store, lock }) => <KitchenScreen pin={pin} store={store} lock={lock} />}
    </PinGate>
  )
}

function KitchenScreen({ pin, store, lock }) {
  const [busyIds, setBusyIds] = useState([])
  const [soundOn, setSoundOn] = useState(false)
  const audio = useRef(null)
  const seenIds = useRef(null)

  // Check for new orders every 5 seconds.
  const { data: orders, error, lastUpdated, refresh } = usePolling(
    () => api(`/stores/${store.id}/kitchen/orders`, { pin }),
    5000,
  )

  // If the PIN stops working (changed by the manager), ask for it again.
  useEffect(() => {
    if (error?.status === 401) lock()
  }, [error, lock])

  // Beep when an order arrives that we haven't seen before.
  useEffect(() => {
    if (!orders) return
    const ids = orders.map((order) => order.id)
    const isNew = seenIds.current && ids.some((id) => !seenIds.current.includes(id))
    if (isNew && soundOn) beep(audio.current)
    seenIds.current = ids
  }, [orders, soundOn])

  function turnSoundOn() {
    // Browsers only allow sound after a tap, so create the audio here.
    audio.current = audio.current || new AudioContext()
    beep(audio.current)
    setSoundOn(true)
  }

  async function advance(order) {
    if (busyIds.includes(order.id)) return // already sending this one
    setBusyIds((ids) => [...ids, order.id])

    try {
      await api(`/stores/${store.id}/kitchen/orders/${order.id}/advance`, {
        method: 'POST',
        pin,
        body: { current_status: order.status },
      })
    } catch {
      // 409 = someone else already moved it. Either way, just reload.
    } finally {
      await refresh()
      setBusyIds((ids) => ids.filter((id) => id !== order.id))
    }
  }

  return (
    <main className="kitchen">
      <header className="kitchen-header">
        <h1>Kitchen · {store.name}</h1>
        <div>
          {!soundOn && <button className="button small" onClick={turnSoundOn}>🔔 Turn on sound</button>}
          <span className={error ? 'error' : 'muted'}>
            {error ? 'Connection problem, retrying…' : `Updated ${timeAgo(lastUpdated)}`}
          </span>
          <button className="link-button" onClick={lock}>Lock</button>
        </div>
      </header>

      {!orders && !error && <p className="muted">Loading orders…</p>}

      <div className="kitchen-columns">
        {COLUMNS.map((column) => {
          const columnOrders = orders?.filter((order) => order.status === column.status) ?? []
          return (
            <section key={column.status} className={`kitchen-column column-${column.status.toLowerCase()}`}>
              <h2>{column.title} <span className="count">{columnOrders.length}</span></h2>

              {columnOrders.length === 0 && <p className="muted empty">Nothing here</p>}

              {columnOrders.map((order) => {
                const minutes = minutesSince(order.created_at)
                return (
                  <article key={order.id} className="ticket">
                    <div className="ticket-top">
                      <span className="ticket-number">{order.order_number}</span>
                      <span className={`ticket-age ${minutes >= 15 ? 'late' : minutes >= 10 ? 'slow' : ''}`}>
                        {minutes} min
                      </span>
                    </div>
                    <ul className="ticket-items">
                      {order.items.map((item) => (
                        // Same item can appear twice with different choices,
                        // so the key includes the choice.
                        <li key={`${item.item_name}|${item.choice}`}>
                          <b>{item.quantity}×</b> {item.item_name}
                          {/* Big and coloured, so Sipho bastes it right at a glance */}
                          {item.choice && <span className="ticket-choice">{item.choice}</span>}
                        </li>
                      ))}
                    </ul>
                    <p className="ticket-name">{order.customer_name}</p>
                    <button
                      className="ticket-button"
                      disabled={busyIds.includes(order.id)}
                      onClick={() => advance(order)}
                    >
                      {busyIds.includes(order.id) ? '…' : column.button}
                    </button>
                  </article>
                )
              })}
            </section>
          )
        })}
      </div>
    </main>
  )
}

function beep(context) {
  if (!context) return
  const oscillator = context.createOscillator()
  const gain = context.createGain()
  oscillator.frequency.value = 880
  gain.gain.value = 0.2
  oscillator.connect(gain).connect(context.destination)
  oscillator.start()
  oscillator.stop(context.currentTime + 0.25)
}
