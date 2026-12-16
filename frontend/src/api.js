// One place for every call to the backend.
//
// Thandi's data is patchy, so every request gives up after 10 seconds
// instead of hanging forever, and errors come back as plain sentences.

const TIMEOUT_MS = 10000

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status // 0 means "no connection"
  }
}

// FastAPI sends errors as {detail: "text"} or, for validation errors,
// {detail: [{msg: "..."}, ...]}. Turn either into one readable sentence.
function readableError(body) {
  if (!body || !body.detail) return 'Something went wrong. Please try again.'
  if (typeof body.detail === 'string') return body.detail
  return body.detail
    .map((error) => error.msg.replace(/^Value error, /, ''))
    .join('. ')
}

export async function api(path, { method = 'GET', body, pin } = {}) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS)

  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (pin) headers['X-Staff-Pin'] = pin

  let response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    })
  } catch {
    throw new ApiError('No connection. Check your signal and try again.', 0)
  } finally {
    clearTimeout(timer)
  }

  if (response.status === 204) return null

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    throw new ApiError(readableError(data), response.status)
  }

  return data
}
