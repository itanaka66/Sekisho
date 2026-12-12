interface Window {
  count: number;
  resetAt: number;
}

// Module-level store: shared within a single Node.js process / worker.
// For multi-instance deployments, replace with a Redis-backed store (see M5 notes).
const store = new Map<string, Window>();

const LIMIT = 20;         // requests allowed per window
const WINDOW_MS = 60_000; // sliding window: 1 minute

export function checkSearchRateLimit(ip: string): boolean {
  const now = Date.now();
  const entry = store.get(ip);

  if (!entry || entry.resetAt <= now) {
    store.set(ip, { count: 1, resetAt: now + WINDOW_MS });
    return true;
  }

  if (entry.count >= LIMIT) return false;

  entry.count++;
  return true;
}

/** Exported only for unit tests — do not call in production code. */
export function _resetStoreForTest(): void {
  store.clear();
}
