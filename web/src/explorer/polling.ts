const ACCEPTED_SERVICE_DEADLINE_SECONDS = 900;
const TRANSPORT_GRACE_SECONDS = 30;

export function clientPollingBudgetMs(serviceDeadlineSeconds: number): number {
  if (!Number.isFinite(serviceDeadlineSeconds) || serviceDeadlineSeconds <= 0) {
    throw new Error("service deadline must be finite and positive");
  }
  return (
    Math.min(serviceDeadlineSeconds, ACCEPTED_SERVICE_DEADLINE_SECONDS) * 1000
    + TRANSPORT_GRACE_SECONDS * 1000
  );
}
