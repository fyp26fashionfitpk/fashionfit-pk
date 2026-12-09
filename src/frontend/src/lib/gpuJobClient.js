/** Short authenticated requests keep long GPU work independent of tunnel timeouts. */
export async function runGpuJob({ submitUrl, headers, body, signal, onStatus = () => {}, fetcher = (...args) => fetch(...args), sleep = wait, maxWaitMs = 45 * 60 * 1000 }) {
  const started = Date.now()
  let jobId = null
  let failures = 0
  while (Date.now() - started < maxWaitMs) {
    signal?.throwIfAborted()
    const controller = new AbortController()
    const abort = () => controller.abort(signal.reason)
    signal?.addEventListener('abort', abort, { once: true })
    const timer = setTimeout(() => controller.abort(), 20000)
    let res, data
    try {
      res = await fetcher(jobId ? `${submitUrl.substring(0, submitUrl.lastIndexOf('/'))}/${encodeURIComponent(jobId)}` : submitUrl, {
        method: jobId ? 'GET' : 'POST', headers, ...(jobId ? {} : { body }), signal: controller.signal,
      })
      data = await res.json()
    } catch (error) {
      signal?.throwIfAborted()
      if (++failures > 6) throw new Error('Connection lost. Reconnect to the same worker and retry the same inputs to recover the existing job.')
      onStatus({ status: 'reconnecting', message: 'Reconnecting to the same GPU job…' })
    } finally {
      clearTimeout(timer)
      signal?.removeEventListener('abort', abort)
    }
    if (res && data) {
      if (res.status === 429 || res.status === 502 || res.status === 503 || res.status === 504) {
        onStatus({ status: 'waiting', message: 'GPU busy. Waiting automatically; no extra job has been queued.' })
      } else if (!res.ok) {
        const detail = typeof data.detail === 'object' ? data.detail?.message : data.detail
        throw new Error(detail || (res.status === 404 ? 'Restart the updated Colab connector and reconnect.' : `Worker error (${res.status}).`))
      } else {
        failures = 0
        if (data.result_image || data.overlay_image) return data
        jobId = data.job_id || jobId
        if (!jobId) throw new Error('Worker returned no job receipt. Restart the updated connector.')
        if (data.status === 'completed' && data.result) return data.result
        if (data.status === 'failed') throw new Error(data.error?.message || 'GPU job failed. Check Colab logs.')
        onStatus({ status: data.status, message: data.status === 'queued' ? 'Your job is queued. Please keep this page open.' : 'Generating on GPU. First use may download models; FASHN can take several minutes.' })
      }
    }
    await sleep(2000, signal)
  }
  throw new Error('Stopped waiting after 45 minutes. The GPU job may still be running; retry identical inputs to recover it.')
}
function wait(ms, signal) {
  return new Promise((resolve, reject) => {
    signal?.throwIfAborted()
    const abort = () => { clearTimeout(timer); reject(signal.reason || new DOMException('Aborted', 'AbortError')) }
    const timer = setTimeout(() => { signal?.removeEventListener('abort', abort); resolve() }, ms)
    signal?.addEventListener('abort', abort, { once: true })
  })
}
