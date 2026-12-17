import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'

import { api } from '../api.js'
import { rands } from '../format.js'
import PinGate from '../components/PinGate.jsx'

export default function Manager() {
  const { storeId } = useParams()

  return (
    <PinGate storeId={storeId} role="MANAGER" title="Manager screen">
      {({ pin, store, lock }) => <ManagerScreen pin={pin} store={store} lock={lock} />}
    </PinGate>
  )
}

function ManagerScreen({ pin, store, lock }) {
  const [tab, setTab] = useState('summary')

  return (
    <main className="page">
      <header className="manager-header">
        <h1>Manager · {store.name}</h1>
        <button className="link-button" onClick={lock}>Lock</button>
      </header>

      <nav className="tabs">
        <button className={tab === 'summary' ? 'active' : ''} onClick={() => setTab('summary')}>Today</button>
        <button className={tab === 'menu' ? 'active' : ''} onClick={() => setTab('menu')}>Menu & sold out</button>
      </nav>

      {tab === 'summary' && <Summary pin={pin} store={store} lock={lock} />}
      {tab === 'menu' && <MenuEditor pin={pin} store={store} lock={lock} />}
    </main>
  )
}

// ---------------- End-of-day summary ----------------

function todayString() {
  // en-CA formats dates as YYYY-MM-DD, which is what the API wants.
  return new Date().toLocaleDateString('en-CA', { timeZone: 'Africa/Johannesburg' })
}

function Summary({ pin, store, lock }) {
  const [day, setDay] = useState(todayString)
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState(null)
  const [resetting, setResetting] = useState(false)

  const load = useCallback(() => {
    api(`/stores/${store.id}/manager/summary?day=${day}`, { pin })
      .then((data) => {
        setSummary(data)
        setError(null)
      })
      .catch((err) => (err.status === 401 ? lock() : setError(err.message)))
  }, [store.id, day, pin, lock])

  useEffect(load, [load])

  async function makeEverythingAvailable() {
    setResetting(true)
    try {
      const menu = await api(`/stores/${store.id}/manager/menu`, { pin })
      const soldOut = menu.items.filter((item) => item.is_active && !item.is_available)
      for (const item of soldOut) {
        await api(`/stores/${store.id}/manager/menu-items/${item.id}/availability`, {
          method: 'PUT', pin, body: { is_available: true },
        })
      }
      load()
    } catch (err) {
      setError(err.message)
    } finally {
      setResetting(false)
    }
  }

  return (
    <section>
      <div className="summary-controls">
        <label>
          Day
          <input type="date" value={day} max={todayString()} onChange={(e) => setDay(e.target.value)} />
        </label>
        <button className="button small" onClick={load}>Refresh</button>
      </div>

      {error && <p className="error">{error}</p>}
      {!summary && !error && <p className="muted">Loading…</p>}

      {summary && (
        <>
          <div className="stat-grid">
            <Stat label="Orders" value={summary.total_orders} />
            <Stat label="Sales (all orders)" value={rands(summary.total_sales)} />
            <Stat label="Collected" value={`${summary.collected_orders} · ${rands(summary.collected_sales)}`} />
            <Stat label="Not collected yet" value={summary.open_orders} warn={summary.open_orders > 0} />
            <Stat label="Average order" value={rands(summary.average_order_value)} />
          </div>

          <h3>Best sellers</h3>
          {summary.top_items.length === 0
            ? <p className="muted">No orders on this day.</p>
            : (
              <table className="table">
                <thead><tr><th>Item</th><th>Sold</th><th>Sales</th></tr></thead>
                <tbody>
                  {summary.top_items.map((item) => (
                    <tr key={item.name}><td>{item.name}</td><td>{item.quantity}</td><td>{rands(item.revenue)}</td></tr>
                  ))}
                </tbody>
              </table>
            )}

          <h3>Still marked sold out</h3>
          {summary.sold_out_items.length === 0
            ? <p className="muted">Nothing is sold out.</p>
            : (
              <>
                <p>{summary.sold_out_items.join(', ')}</p>
                <button className="button" disabled={resetting} onClick={makeEverythingAvailable}>
                  {resetting ? 'Updating…' : 'Make all available for tomorrow'}
                </button>
              </>
            )}
        </>
      )}
    </section>
  )
}

function Stat({ label, value, warn }) {
  return (
    <div className={`stat ${warn ? 'warn' : ''}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}

// ---------------- Menu editor ----------------

function MenuEditor({ pin, store, lock }) {
  const [menu, setMenu] = useState(null)
  const [error, setError] = useState(null)
  const [search, setSearch] = useState('')
  const [showAdd, setShowAdd] = useState(false)

  const load = useCallback(() => {
    api(`/stores/${store.id}/manager/menu`, { pin })
      .then(setMenu)
      .catch((err) => (err.status === 401 ? lock() : setError(err.message)))
  }, [store.id, pin, lock])

  useEffect(load, [load])

  if (!menu) return error ? <p className="error">{error}</p> : <p className="muted">Loading menu…</p>

  const visibleItems = menu.items.filter((item) =>
    item.name.toLowerCase().includes(search.trim().toLowerCase()),
  )

  return (
    <section>
      <p className="muted small">
        The menu is shared: prices, names and <strong>Off menu (all stores)</strong> change it for
        every store. <strong>Sold out</strong> only affects {store.name}.
      </p>

      <div className="summary-controls">
        <input
          type="search"
          placeholder="Search the menu…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button className="button small" onClick={() => setShowAdd(!showAdd)}>
          {showAdd ? 'Cancel' : '+ Add item'}
        </button>
      </div>

      {showAdd && (
        <AddItemForm
          pin={pin}
          store={store}
          categories={menu.categories}
          onAdded={() => { setShowAdd(false); load() }}
        />
      )}

      {error && <p className="error">{error}</p>}

      <div className="menu-editor">
        {visibleItems.map((item) => (
          // The price is part of the key, so when a new price is loaded the
          // row starts fresh with it instead of keeping the old typed value.
          <MenuRow key={`${item.id}-${item.price}`} item={item} pin={pin} store={store} onChanged={load} onError={setError} />
        ))}
      </div>
    </section>
  )
}

function MenuRow({ item, pin, store, onChanged, onError }) {
  const [price, setPrice] = useState(item.price)
  const [saving, setSaving] = useState(false)

  async function send(path, method, body) {
    setSaving(true)
    onError(null)
    try {
      await api(`/stores/${store.id}/manager/menu-items/${item.id}${path}`, { method, pin, body })
      onChanged()
    } catch (err) {
      onError(`${item.name}: ${err.message}`)
      setPrice(item.price)
    } finally {
      setSaving(false)
    }
  }

  const priceChanged = Number(price) !== Number(item.price)

  return (
    <div className={`menu-row ${item.is_active ? '' : 'hidden-item'} ${item.is_available ? '' : 'sold-out-row'}`}>
      <div className="menu-row-name">
        <strong>{item.name}</strong>
        <span className="muted small">{item.category_name}{item.is_active ? '' : ' · off the menu at all stores'}</span>
      </div>

      <div className="menu-row-price">
        R
        <input
          type="number"
          inputMode="decimal"
          step="0.01"
          min="0.01"
          value={price}
          onChange={(e) => setPrice(e.target.value)}
          aria-label={`Price of ${item.name}`}
        />
        {priceChanged && (
          <button className="button small" disabled={saving} onClick={() => send('', 'PATCH', { price })}>Save</button>
        )}
      </div>

      <label className="toggle">
        <input
          type="checkbox"
          checked={!item.is_available}
          disabled={saving}
          onChange={(e) => send('/availability', 'PUT', { is_available: !e.target.checked })}
        />
        Sold out
      </label>

      <label className="toggle">
        <input
          type="checkbox"
          checked={!item.is_active}
          disabled={saving}
          onChange={(e) => {
            const hide = e.target.checked
            // Taking a meal off the shared menu affects every store, so ask
            // first. For "only my store, for today", Sold out is the right tool.
            const message = hide
              ? `Take "${item.name}" off the menu at ALL stores?\n\nTo stop selling it at ${store.name} only, use Sold out instead.`
              : `Put "${item.name}" back on the menu at ALL stores?`
            if (!window.confirm(message)) return
            send('', 'PATCH', { is_active: !hide })
          }}
        />
        Off menu (all stores)
      </label>
    </div>
  )
}

function AddItemForm({ pin, store, categories, onAdded }) {
  const [form, setForm] = useState({ category_id: categories[0]?.id ?? '', name: '', price: '', description: '' })
  const [error, setError] = useState(null)
  const [saving, setSaving] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await api(`/stores/${store.id}/manager/menu-items`, {
        method: 'POST',
        pin,
        body: {
          category_id: Number(form.category_id),
          name: form.name,
          price: form.price,
          description: form.description || null,
        },
      })
      onAdded()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value })

  return (
    <form className="add-item" onSubmit={submit}>
      <label>Category
        <select value={form.category_id} onChange={update('category_id')}>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </label>
      <label>Name<input required maxLength={150} value={form.name} onChange={update('name')} /></label>
      <label>Price (R)<input required type="number" step="0.01" min="0.01" value={form.price} onChange={update('price')} /></label>
      <label>Description (optional)<input maxLength={500} value={form.description} onChange={update('description')} /></label>
      {error && <p className="error">{error}</p>}
      <button className="button" disabled={saving}>{saving ? 'Adding…' : 'Add to menu'}</button>
    </form>
  )
}
