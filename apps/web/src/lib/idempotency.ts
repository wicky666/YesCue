const store = new Map<string, string>();

/** Stable UUID per user-action key for the lifetime of this page session. */
export function idempotencyKeyFor(action: string): string {
  const existing = store.get(action);
  if (existing) return existing;
  const key =
    typeof crypto !== "undefined" && "randomUUID" in crypto
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  store.set(action, key);
  return key;
}

export function resetIdempotency(action: string): void {
  store.delete(action);
}
