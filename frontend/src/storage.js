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

// Her latest order, so the home page can link back to it.
export const loadLastOrder = () => read(localStorage, 'last-order', null)
export const saveLastOrder = (order) => write(localStorage, 'last-order', order)

// ---- Staff PIN (only for this browser tab, gone when it is closed) ----

export const loadPin = (storeId, role) => read(sessionStorage, `pin-${role}-${storeId}`, null)
export const savePin = (storeId, role, pin) => write(sessionStorage, `pin-${role}-${storeId}`, pin)
