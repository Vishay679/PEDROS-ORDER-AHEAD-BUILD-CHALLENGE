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

// ---- Kept on Thandi's phone (survives closing the browser) ----

// Cart per store: { "12": 2, "15": 1 }  (menu item id -> quantity)
export const loadCart = (storeId) => read(localStorage, `cart-${storeId}`, {})
export const saveCart = (storeId, cart) => write(localStorage, `cart-${storeId}`, cart)

// Name and number, so she doesn't retype them every lunch break.
export const loadCustomer = () => read(localStorage, 'customer', { name: '', mobile: '' })
export const saveCustomer = (customer) => write(localStorage, 'customer', customer)

// The double-tap / retry key for the order being placed right now.
// It is kept until the order succeeds, so if the signal drops after
// tapping "Place order", tapping again re-sends the SAME key and the
// server returns the order it already made instead of a second one.
export const loadCheckoutKey = (storeId) => read(localStorage, `checkout-key-${storeId}`, null)
export const saveCheckoutKey = (storeId, key) => write(localStorage, `checkout-key-${storeId}`, key)

// Her recent orders on this phone, newest first, so she can track all of
// them (not just the last one): [{ token, number, storeName, placedAt }].
// Only the last 24 hours and at most 10 orders are kept.
const MAX_SAVED_ORDERS = 10
const KEEP_FOR_MS = 24 * 60 * 60 * 1000

export function loadMyOrders() {
  const cutoff = Date.now() - KEEP_FOR_MS
  return read(localStorage, 'my-orders', []).filter((order) => order.placedAt > cutoff)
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
