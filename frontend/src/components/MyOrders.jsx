import { Link } from 'react-router-dom'

import { api } from '../api.js'
import { rands } from '../format.js'
import { usePolling } from '../hooks/usePolling.js'
import { forgetMyOrder, loadMyOrders } from '../storage.js'

// What each status means to Thandi, in a few words.
const STATUS_LABELS = {
  PENDING: 'Received',
  PREPARING: 'Cooking',
  READY: 'Ready, go collect',
  COLLECTED: 'Collected',
}

// One row of the list. `status` and `total` are null until the server answers
// (or while there is no signal), so the saved order can still be shown.
function toRow(saved, fromServer = null) {
  return {
    token: saved.token,
    number: saved.number,
    storeName: saved.storeName,
    status: fromServer?.status ?? null,
    total: fromServer?.total ?? null,
  }
}

// The orders placed on THIS phone, with their live status. Each one is looked
// up with its own tracking token, the same way the tracking page does, so no
// new API or login is needed.
export default function MyOrders({ title, excludeToken }) {
  const saved = loadMyOrders().filter((order) => order.token !== excludeToken)

  // Check every 15 seconds: one request per saved order (at most 10).
  const { data: rows } = usePolling(
    () =>
      Promise.all(
        saved.map(async (order) => {
          try {
            return toRow(order, await api(`/orders/${order.token}`))
          } catch (error) {
            if (error.status === 404) {
              forgetMyOrder(order.token) // the server no longer knows it
              return null
            }
            return toRow(order) // no signal: show it without a status
          }
        }),
      ).then((results) => results.filter(Boolean)),
    15000,
    saved.length > 0,
  )

  if (saved.length === 0) return null

  // Before the first check finishes, show the saved orders without a status.
  const list = rows ?? saved.map((order) => toRow(order))

  // Orders still on their way first, collected ones last.
  const sorted = [
    ...list.filter((row) => row.status !== 'COLLECTED'),
    ...list.filter((row) => row.status === 'COLLECTED'),
  ]

  return (
    <section className="my-orders">
      <h2>{title}</h2>
      {sorted.map((row) => (
        <Link
          key={row.token}
          to={`/order/${row.token}`}
          className={`my-order status-${(row.status ?? 'unknown').toLowerCase()}`}
        >
          <span className="my-order-number">{row.number}</span>
          <span className="my-order-details">
            Pedros {row.storeName}
            {row.total && ` · ${rands(row.total)}`}
          </span>
          <span className="my-order-status">
            {row.status ? STATUS_LABELS[row.status] : 'Checking…'}
          </span>
        </Link>
      ))}
    </section>
  )
}
