/** Probe a user-selected worker with one bounded, cancellable request budget. */
export async function probeGpuWorker(rawUrl, token, { fetcher = (...args) => fetch(...args), signal, timeoutMs = 10000 } = {}) {
  const url = new URL(rawUrl)
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)
  if ((url.protocol !== 'https:' && !(local && url.protocol === 'http:')) || url.username || url.password || url.search || url.hash || !['', '/'].includes(url.pathname)) {
    throw new Error('Enter the HTTPS worker base URL, without a path, query or credentials.')
  }
  const base = url.origin
  const controller = new AbortController()
  const abort = () => controller.abort(signal.reason)
  signal?.throwIfAborted()
  signal?.addEventListener('abort', abort, { once: true })
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const res = await fetcher(`${base}/health`, { signal: controller.signal, redirect: 'error' })
    if (!res.ok) throw new Error(`Worker health returned HTTP ${res.status}.`)
    const data = await res.json()
    let authenticated = !data.auth_required
    let authError = ''
    if (data.auth_required) {
      if (!token) authError = 'Bearer token required.'
      else {
        const verified = await fetcher(`${base}/auth/verify`, { headers: { Authorization: `Bearer ${token}` }, signal: controller.signal, redirect: 'error' })
        authenticated = verified.ok
        if (!verified.ok) authError = `Token rejected (HTTP ${verified.status}).`
      }
    }
    return { data, authenticated, authError, base }
  } finally {
    clearTimeout(timer)
    signal?.removeEventListener('abort', abort)
  }
}
