export const SYNC_INTERVAL_MS = 10 * 60 * 1000;
export const retryDelay = failures => Math.min(10 * 60 * 1000, 60 * 1000 * 2 ** Math.max(0, failures - 1));

export function syncIsDue(status, now, retryAt = 0) {
  if (status?.status === 'running' || now < retryAt) return false;
  if (status?.status === 'failed') return true;
  const last = Date.parse(status?.last_success_at || '');
  return !Number.isFinite(last) || now - last >= SYNC_INTERVAL_MS;
}

// One controller serves manual clicks, focus events and timer checks.
export function createAutoSync({ getStatus, startSync, onStatus, onError, isActive = () => true, now = Date.now }) {
  let busy = false, disposed = false, latest = null, failures = 0, retryAt = 0, observed = null;
  function observe(status) {
    if (disposed || !status) return;
    latest = status;
    const key = `${status.run_id}:${status.status}:${status.finished_at}:${status.last_success_at}`;
    if (key === observed) return;
    observed = key;
    if (status.status === 'failed') {
      failures++;
      const finished = Date.parse(status.finished_at || '');
      retryAt = (Number.isFinite(finished) ? finished : now()) + retryDelay(failures);
    } else if (['succeeded', 'succeeded_with_warnings'].includes(status.status)) {
      failures = 0; retryAt = 0;
    }
  }
  function publish(status) {
    if (disposed) return;
    observe(status); onStatus(status);
  }
  function failed(error) {
    if (disposed) return;
    latest = null;
    failures++; retryAt = now() + retryDelay(failures);
    onError(error);
  }
  async function check({ force = false } = {}) {
    if (disposed || busy || !isActive() || latest?.status === 'running') return;
    if (!force && !syncIsDue(latest, now(), retryAt)) return;
    busy = true;
    try {
      const status = await getStatus();
      if (disposed) return;
      publish(status);
      if (!isActive() || status.status === 'running') return;
      if (!force && !syncIsDue(status, now(), retryAt)) return;
      publish(await startSync());
    } catch (error) {
      if (disposed) return;
      if (error.status === 409) {
        try { publish(await getStatus()); return; } catch {}
      }
      failed(error);
    } finally { busy = false; }
  }
  return { observe, check, failed, dispose() { disposed = true; } };
}
