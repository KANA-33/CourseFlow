export function canvasSyncDisplay(state, { syncing = false, requesting = false, error = '' } = {}) {
  if (syncing || (state?.status === 'running' && !error)) {
    return { label: `Syncing · ${state?.progress ?? 0}%`, action: 'Syncing…', tone: 'neutral' };
  }
  if (requesting) return { label: 'Starting sync…', action: 'Starting…', tone: 'neutral' };
  if (error || state?.status === 'failed') {
    return { label: 'Sync failed', action: 'Retry sync', tone: 'error' };
  }
  if (state?.status === 'succeeded_with_warnings') {
    return { label: 'Synced with warnings', action: 'Sync now', tone: 'warning' };
  }
  if (state?.status === 'succeeded') {
    return { label: 'Synced', action: 'Sync now', tone: 'success' };
  }
  return { label: state ? 'Not yet synced' : 'Checking status…', action: 'Sync now', tone: 'neutral' };
}

export function canvasMaterialNotices(state, courses) {
  const ids = new Set(courses.map(course => course.id));
  return (state?.notices || []).filter(notice => ids.has(notice.course_id));
}
