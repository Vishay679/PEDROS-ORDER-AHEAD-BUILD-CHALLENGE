import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { api } from '../api.js'
import { rands } from '../format.js'
import { useStores } from '../hooks/useStores.js'
import {
  loadCart,
  loadCheckoutKey,
  saveCart,
  saveCheckoutKey,
  forgetSavedCustomer,
  saveMyOrder,
} from '../storage.js'

const MAX_PER_ITEM = 20 // the server refuses more than this

// Cart keys: "12" for an item without choices, "12|Hot" for 1/4 Chicken
// with Hot basting. So the same item with two bastings is two cart lines.
const cartKey = (itemId, choice) => (choice ? `${itemId}|${choice}` : String(itemId))

function parseCartKey(key) {
  const [id, ...rest] = key.split('|')
  return { id, choice: rest.length ? rest.join('|') : null }
}

export default function StoreMenu() {
  const { storeId } = useParams()
  const navigate = useNavigate()
  const { store } = useStores(storeId)

  const [menu, setMenu] = useState(null)
  const [menuError, setMenuError] = useState(null)
  const [cart, setCart] = useState(() => loadCart(storeId))
  const [showCart, setShowCart] = useState(false)
  // Starts empty on purpose: the name and number are never saved on the phone.
  const [customer, setCustomer] = useState({ name: '', mobile: '' })
  const [placing, setPlacing] = useState(false)
  const [orderError, setOrderError] = useState(null)
  const [picking, setPicking] = useState(null) // item whose choice is being picked

  function loadMenu() {
    api(`/stores/${storeId}/menu`)
      .then((data) => {
        setMenu(data)
        setMenuError(null)
      })
      .catch(setMenuError)
  }

  useEffect(loadMenu, [storeId])
  useEffect(forgetSavedCustomer, [])
  useEffect(() => saveCart(storeId, cart), [storeId, cart])

  // Look up menu items by id, to show cart lines with names and prices.
  const itemsById = useMemo(() => {
    const map = {}
    menu?.forEach((category) => category.items.forEach((item) => (map[item.id] = item)))
    return map
  }, [menu])

  const cartLines = Object.entries(cart)
    .map(([key, quantity]) => {
      const { id, choice } = parseCartKey(key)
      return { key, item: itemsById[id], choice, quantity }
    })
    // Drop lines that no longer match the menu: the item is gone, or its
    // choice isn't one of the item's choices any more.
    .filter(({ item, choice }) =>
      item && (item.choices.length ? item.choices.includes(choice) : choice === null),
    )

  const itemCount = cartLines.reduce((sum, line) => sum + line.quantity, 0)
  // Shown as a guide only: the server works out the real total.
  const estimatedTotal = cartLines.reduce((sum, line) => sum + Number(line.item.price) * line.quantity, 0)
  const hasSoldOut = cartLines.some((line) => !line.item.is_available)

  // How many of an item are in the cart, across all its choices.
  const countInCart = (itemId) =>
    cartLines.filter((line) => line.item.id === itemId).reduce((sum, line) => sum + line.quantity, 0)

  function changeQuantity(key, change) {
    setCart((current) => {
      const quantity = Math.min(MAX_PER_ITEM, (current[key] || 0) + change)
      const next = { ...current }
      if (quantity <= 0) delete next[key]
      else next[key] = quantity
      return next
    })
  }

  async function placeOrder(event) {
    event.preventDefault()
    if (placing) return // ignore a second tap while the first is sending

    setPlacing(true)
    setOrderError(null)

    // Reuse the key from a failed attempt, so a retry can't make a 2nd order.
    let key = loadCheckoutKey(storeId)
    if (!key) {
      key = crypto.randomUUID() // built into every modern browser on HTTPS
      saveCheckoutKey(storeId, key)
    }

    try {
      const order = await api(`/stores/${storeId}/orders`, {
        method: 'POST',
        body: {
          customer_name: customer.name,
          mobile_number: customer.mobile,
          idempotency_key: key,
          items: cartLines.map((line) => ({
            menu_item_id: line.item.id,
            quantity: line.quantity,
            choice: line.choice ?? undefined, // left out for items without choices
          })),
        },
      })

      saveCheckoutKey(storeId, null)
      setCart({})
      saveMyOrder({ token: order.tracking_token, number: order.order_number, storeName: order.store_name })
      navigate(`/order/${order.tracking_token}`)
    } catch (error) {
      setOrderError(error.message)

      // A 4xx answer means the server looked at the order and said no,
      // so nothing was created and a fresh key is safe next time.
      // With no answer (status 0) or a server error we can't be sure,
      // so keep the key: retrying will then return the existing order.
      if (error.status >= 400 && error.status < 500) saveCheckoutKey(storeId, null)

      if (error.status === 409) loadMenu() // something just sold out
    } finally {
      setPlacing(false)
    }
  }

  if (menuError) {
    return (
      <main className="page narrow">
        <p className="error">{menuError.message}</p>
        <button className="button" onClick={loadMenu}>Try again</button>
      </main>
    )
  }

  return (
    <main className="page narrow with-cart-bar">
      <header className="top-bar">
        <Link to="/" aria-label="Change store">←</Link>
        <h1>Pedros {store?.name}</h1>
      </header>

      {!menu && <p className="muted">Loading menu…</p>}

      {menu && (
        <nav className="category-chips">
          {menu.filter((c) => c.items.length).map((category) => (
            <a key={category.id} href={`#category-${category.id}`}>{category.name}</a>
          ))}
        </nav>
      )}

      {menu?.filter((c) => c.items.length).map((category) => (
        <section key={category.id} id={`category-${category.id}`} className="menu-category">
          <h2>{category.name}</h2>
          {category.items.map((item) => (
            <div key={item.id} className={`menu-item ${item.is_available ? '' : 'sold-out'}`}>
              <div>
                <strong>{item.name}</strong>
                {item.description && <p className="muted">{item.description}</p>}
                <span className="price">{item.is_available ? rands(item.price) : 'Sold out'}</span>
              </div>
              {/* Items with choices open the picker; others add straight away. */}
              {item.is_available && item.choices.length > 0 && (
                <div className="add-with-choice">
                  <button type="button" className="add-button" onClick={() => setPicking(item)}>Add</button>
                  {countInCart(item.id) > 0 && <span className="muted small">{countInCart(item.id)} in order</span>}
                </div>
              )}
              {item.is_available && item.choices.length === 0 && (
                <Stepper
                  quantity={cart[cartKey(item.id)] || 0}
                  onAdd={() => changeQuantity(cartKey(item.id), 1)}
                  onRemove={() => changeQuantity(cartKey(item.id), -1)}
                />
              )}
            </div>
          ))}
        </section>
      ))}

      {itemCount > 0 && !showCart && (
        <button className="cart-bar" onClick={() => setShowCart(true)}>
          <span>View order · {itemCount} item{itemCount === 1 ? '' : 's'}</span>
          <strong>{rands(estimatedTotal)}</strong>
        </button>
      )}

      {showCart && (
        <div className="sheet-backdrop" onClick={() => setShowCart(false)}>
          <form className="sheet" onClick={(e) => e.stopPropagation()} onSubmit={placeOrder}>
            <div className="sheet-header">
              <h2>Your order</h2>
              <button type="button" className="link-button" onClick={() => setShowCart(false)}>Close</button>
            </div>

            {cartLines.length === 0 && <p className="muted">Your cart is empty.</p>}

            {cartLines.map(({ key, item, choice, quantity }) => (
              <div key={key} className="cart-line">
                <div>
                  <strong>{item.name}</strong>
                  {choice && <span className="choice-tag">{choice}</span>}
                  {item.is_available
                    ? <span className="muted"> {rands(Number(item.price) * quantity)}</span>
                    : <span className="error"> Sold out, please remove</span>}
                </div>
                <Stepper
                  quantity={quantity}
                  onAdd={() => changeQuantity(key, 1)}
                  onRemove={() => changeQuantity(key, -1)}
                />
              </div>
            ))}

            <p className="cart-total">Total <strong>{rands(estimatedTotal)}</strong></p>
            <p className="muted small">Pay at the counter when you collect.</p>

            <label>
              First name
              <input
                required
                maxLength={50}
                autoComplete="given-name"
                value={customer.name}
                onChange={(e) => setCustomer({ ...customer, name: e.target.value })}
              />
            </label>

            <label>
              Mobile number
              <input
                required
                type="tel"
                inputMode="tel"
                autoComplete="tel"
                placeholder="082 123 4567"
                maxLength={20}
                value={customer.mobile}
                onChange={(e) => setCustomer({ ...customer, mobile: e.target.value })}
              />
            </label>

            {orderError && <p className="error" role="alert">{orderError}</p>}

            <button
              className="button big"
              type="submit"
              disabled={placing || cartLines.length === 0 || hasSoldOut}
            >
              {placing ? 'Placing order…' : `Place order · ${rands(estimatedTotal)}`}
            </button>
          </form>
        </div>
      )}

      {picking && (
        <ChoicePicker
          item={picking}
          onCancel={() => setPicking(null)}
          onAdd={(choice) => {
            changeQuantity(cartKey(picking.id, choice), 1)
            setPicking(null)
          }}
        />
      )}
    </main>
  )
}

// Bottom sheet for picking an item's choice, e.g. its basting.
// Nothing is picked at first, so the customer has to choose on purpose.
function ChoicePicker({ item, onCancel, onAdd }) {
  const [choice, setChoice] = useState(null)
  const label = item.choice_label || 'Option'

  return (
    <div className="sheet-backdrop" onClick={onCancel}>
      <form
        className="sheet"
        onClick={(e) => e.stopPropagation()}
        onSubmit={(e) => {
          e.preventDefault()
          if (choice) onAdd(choice)
        }}
      >
        <div className="sheet-header">
          <h2>{item.name}</h2>
          <button type="button" className="link-button" onClick={onCancel}>Cancel</button>
        </div>
        <fieldset className="choice-list">
          <legend>Choose your {label.toLowerCase()}</legend>
          {item.choices.map((name) => (
            <label key={name} className={`choice-option ${choice === name ? 'selected' : ''}`}>
              <input
                type="radio"
                name="choice"
                value={name}
                checked={choice === name}
                onChange={() => setChoice(name)}
              />
              {name}
            </label>
          ))}
        </fieldset>
        <button className="button big" type="submit" disabled={!choice}>
          {choice ? `Add ${choice} · ${rands(item.price)}` : `Choose a ${label.toLowerCase()}`}
        </button>
      </form>
    </div>
  )
}

function Stepper({ quantity, onAdd, onRemove }) {
  if (quantity === 0) {
    return <button type="button" className="add-button" onClick={onAdd}>Add</button>
  }
  return (
    <div className="stepper">
      <button type="button" onClick={onRemove} aria-label="Remove one">−</button>
      <span>{quantity}</span>
      <button type="button" onClick={onAdd} aria-label="Add one" disabled={quantity >= MAX_PER_ITEM}>+</button>
    </div>
  )
}
