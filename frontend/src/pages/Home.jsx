import { Link } from 'react-router-dom'
import { useStores } from '../hooks/useStores.js'
import { loadLastOrder } from '../storage.js'

export default function Home() {
  const { stores, error, loading } = useStores()
  const lastOrder = loadLastOrder()

  return (
    <main className="page narrow">
      <header className="brand-header">
        <h1>Pedros <span>Order Ahead</span></h1>
        <p>Order on your phone, collect when it's ready. No app, no account.</p>
      </header>

      {lastOrder && (
        <Link className="last-order" to={`/order/${lastOrder.token}`}>
          Track your order <strong>{lastOrder.number}</strong> →
        </Link>
      )}

      <h2>Choose your store</h2>

      {loading && <p className="muted">Loading stores…</p>}
      {error && <p className="error">{error.message}</p>}

      <div className="store-list">
        {stores?.map((store) => (
          <Link key={store.id} className="store-button" to={`/store/${store.id}`}>
            <strong>{store.name}</strong>
            <span>{store.location}</span>
          </Link>
        ))}
      </div>

      <details className="staff-links">
        <summary>Staff screens</summary>
        {stores?.map((store) => (
          <p key={store.id}>
            {store.name}:{' '}
            <Link to={`/kitchen/${store.id}`}>Kitchen</Link> ·{' '}
            <Link to={`/manager/${store.id}`}>Manager</Link> ·{' '}
            <Link to={`/board/${store.id}`}>Counter TV</Link>
          </p>
        ))}
      </details>
    </main>
  )
}
