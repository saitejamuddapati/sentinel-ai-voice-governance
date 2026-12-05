export function StatusBadge({ value }: { value: string | null | undefined }) {
  if (!value) return <span className="badge badge-muted">PENDING</span>
  let cls = 'badge badge-muted'
  if (
    value === 'CRITICAL' ||
    value === 'VIOLATION_DETECTED' ||
    value === 'INVALID_SIGNATURE' ||
    value === 'SIGNATURE_REPLAY_DETECTED' ||
    value === 'EVALUATION_INTEGRITY_ERROR' ||
    value === 'QUARANTINED_DLQ'
  ) {
    cls = 'badge badge-critical'
  } else if (value === 'HIGH' || value === 'OPEN' || value === 'ESCALATED' || value === 'COMPLETED_DEGRADED') {
    cls = 'badge badge-high'
  } else if (
    value.startsWith('UNCERTAIN') ||
    value === 'NOT_EVALUATED' ||
    value === 'TRANSCRIPT_INCOMPLETE' ||
    value === 'ACTIONS_UNAVAILABLE' ||
    value === 'UNCALIBRATED'
  ) {
    cls = 'badge badge-uncertain'
  } else if (
    value === 'NO_VIOLATION_DETECTED' ||
    value === 'COMPLETED' ||
    value === 'COMPLETE' ||
    value === 'ACTIVE' ||
    value === 'UPSTREAM_SIGNED_VERIFIED' ||
    value === 'CONFIRMED' ||
    value === 'RESOLVED'
  ) {
    cls = 'badge badge-ok'
  }
  return <span className={cls}>{value}</span>
}
