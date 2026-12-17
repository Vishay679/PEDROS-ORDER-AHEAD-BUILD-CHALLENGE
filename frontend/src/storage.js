// Small helpers around localStorage / sessionStorage.
// Storage can throw (private browsing, storage full), so never let that
// break the app: fall back to "nothing saved".

function read(store, key, fallback) {
  try {
    const value = store.getItem(key)
    return value === null ? fallback : JSON.parse(value)
  } catch {
    return fallback
  }
}

function write(store, key, value) {
  try {
    if (value === null || value === undefined) store.removeItem(key)
    else store.setItem(key, JSON.stringify(value))
  } catch {
    // ignore
  }
}

// Saved data can be wrong: left by an older version of the app, edited by
// hand, or damaged. Using it as-is used to crash the home page (blank
// screen). So everything below is checked, and anything odd is ignored.
const isPlainObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value)

// ---- Kept on Thandi's phone (survives closing the browser) ----

// Cart per store: { "12": 2, "15|Hot": 1 }  (cart key -> quantity).
// The key is the menu item id, plus "|" and the choice for items with
// choices (see StoreMenu.jsx). Only keeps entries with a valid key and a
// whole quantity from 1 to 20 (the server's limit).
export function loadCart(storeId) {
  const saved = read(localStorage, `cart-${storeId}`, {})
  if (!isPlainObject(saved)) return {}

  const cart = {}
  for (const [key, quantity] of Object.entries(saved)) {
    if (/^\d+(\|.{1,50})?$/.test(key) && Number.isInteger(quantity) && quantity > 0) {
      cart[key] = Math.min(quantity, 20)
    }
  }
  return cart
}
export const saveCart = (storeId, cart) => write(localStorage, `cart-${storeId}`, cart)

// Name and number, so she doesn't retype them every lunch break.
export function loadCustomer() {
  const saved = read(localStorage, 'customer', {})
  return {
    name: typeof saved?.name === 'string' ? saved.name : '',
    mobile: typeof saved?.mobile === 'string' ? saved.mobile : '',
  }
}
export const saveCustomer = (customer) => write(localStorage, 'customer', customer)

// The double-tap / retry key for the order being placed right now.
// It is kept until the order succeeds, so if the signal drops after
// tapping "Place order", tapping again re-sends the SAME key and the
// server returns the order it already made instead of a second one.
export function loadCheckoutKey(storeId) {
  const key = read(localStorage, `checkout-key-${storeId}`, null)
  return typeof key === 'string' ? key : null
}
export const saveCheckoutKey = (storeId, key) => write(localStorage, `checkout-key-${storeId}`, key)

// Her recent orders on this phone, newest first, so she can track all of
// them (not just the last one): [{ token, number, storeName, placedAt }].
// Only the last 24 hours and at most 10 orders are kept.
const MAX_SAVED_ORDERS = 10
const KEEP_FOR_MS = 24 * 60 * 60 * 1000

export function loadMyOrders() {
  const saved = read(localStorage, 'my-orders', [])
  if (!Array.isArray(saved)) return []

  const cutoff = Date.now() - KEEP_FOR_MS
  return saved.filter(
    (order) =>
      isPlainObject(order) &&
      typeof order.token === 'string' &&
      typeof order.number === 'string' &&
      typeof order.placedAt === 'number' &&
      order.placedAt > cutoff,
  )
}

export function saveMyOrder(order) {
  const others = loadMyOrders().filter((saved) => saved.token !== order.token)
  const orders = [{ ...order, placedAt: Date.now() }, ...others].slice(0, MAX_SAVED_ORDERS)
  write(localStorage, 'my-orders', orders)
}

// Drop an order the server no longer knows about.
export function forgetMyOrder(token) {
  write(localStorage, 'my-orders', loadMyOrders().filter((order) => order.token !== token))
}

// ---- Staff PIN (only for this browser tab, gone when it is closed) ----

export const loadPin = (storeId, role) => read(sessionStorage, `pin-${role}-${storeId}`, null)
export const savePin = (storeId, role, pin) => write(sessionStorage, `pin-${role}-${storeId}`, pin)
