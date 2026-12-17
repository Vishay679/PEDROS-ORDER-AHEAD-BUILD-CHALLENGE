import { useEffect, useRef } from 'react'
import { Link, useParams } from 'react-router-dom'

import { api } from '../api.js'
import { rands, timeAgo } from '../format.js'
import { usePolling } from '../hooks/usePolling.js'
import MyOrders from '../components/MyOrders.jsx'

const STEPS = [
  { status: 'PENDING', label: 'Received' },
  { status: 'PREPARING', label: 'Cooking' },
  { status: 'READY', label: 'Ready' },
  { status: 'COLLECTED', label: 'Collected' },
]

// What Thandi actually wants to know: should she walk to the counter yet?
const MESSAGES = {
  PENDING: { title: "We've got your order", text: "The kitchen will start on it soon. Stay where you are, this page updates by itself." },
  PREPARING: { title: 'Your food is cooking', text: "Not yet, stay where you are. We'll tell you here when it's time to walk over." },
  READY: { title: 'Walk to the counter now', text: 'Your order is ready. Show this number at the counter and pay when you collect.' },
  COLLECTED: { title: 'Enjoy your meal!', text: 'Thanks for ordering ahead with Pedros.' },
}

export default function TrackOrder() {
  const { token } = useParams()

  // Check every 10 seconds: often enough to feel live, light on data.
  const { data: order, error, lastUpdated } = usePolling(
    () => api(`/orders/${token}`),
    10000,
  )

  // Buzz the phone once when the order becomes ready.
  const previousStatus = useRef(null)
  useEffect(() => {
    if (!order) return
    if (order.status === 'READY' && previousStatus.current && previousStatus.current !== 'READY') {
      navigator.vibrate?.([300, 150, 300])
    }
    previousStatus.current = order.status
    document.title = order.status === 'READY' ? `✅ ${order.order_number} is READY` : `Order ${order.order_number}`
  }, [order])

  if (!order) {
    return (
      <main className="page narrow">
        {error?.status === 404 || error?.status === 422
          ? <p className="error">We couldn't find that order.</p>
          : error
            ? <p className="error">{error.message} We'll keep trying.</p>
            : <p className="muted">Loading your order…</p>}
        <Link to="/">Back to the start</Link>
      </main>
    )
  }

  const message = MESSAGES[order.status]
  const currentStep = STEPS.findIndex((step) => step.status === order.status)

  return (
    <main className="page narrow">
      <header className="top-bar">
        <Link to="/" aria-label="Home">←</Link>
        <h1>Pedros {order.store_name}</h1>
      </header>

      <section className={`status-card status-${order.status.toLowerCase()}`} aria-live="polite">
        <p className="order-number-label">Order number</p>
        <p className="order-number">{order.order_number}</p>
        <h2>{message.title}</h2>
        <p>{message.text}</p>
      </section>

      <ol className="steps">
        {STEPS.map((step, index) => (
          <li key={step.status} className={index <= currentStep ? 'done' : ''}>{step.label}</li>
        ))}
      </ol>

      <p className="muted small">
        {error ? <span className="error">No signal right now, still trying. </span> : null}
        Updated {timeAgo(lastUpdated)}
      </p>

      <section className="receipt">
        <h3>{order.customer_name}'s order</h3>
        {order.items.map((item) => (
          <p key={`${item.item_name}|${item.choice}`}>
            <span>
              {item.quantity} × {item.item_name}
              {item.choice && <span className="choice-tag">{item.choice}</span>}
            </span>
            <span>{rands(item.subtotal)}</span>
          </p>
        ))}
        <p className="cart-total"><span>Total to pay</span><strong>{rands(order.total)}</strong></p>
      </section>

      <MyOrders title="Your other orders" excludeToken={token} />

      <Link className="button order-more" to={`/store/${order.store_id}`}>Order something else</Link>
    </main>
  )
}
