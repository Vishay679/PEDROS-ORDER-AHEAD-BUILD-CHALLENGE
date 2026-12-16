// The API sends money as strings ("64.99") so no cents are lost.
// Only turn them into numbers to display them.
export function rands(amount) {
  return `R${Number(amount).toFixed(2)}`
}

export function minutesSince(isoDate, now = new Date()) {
  return Math.max(0, Math.floor((now - new Date(isoDate)) / 60000))
}

export function timeAgo(date) {
  if (!date) return ''
  const seconds = Math.round((Date.now() - date.getTime()) / 1000)
  if (seconds < 10) return 'just now'
  if (seconds < 60) return `${seconds}s ago`
  return `${Math.floor(seconds / 60)} min ago`
}
