// Shared helpers. Files starting with "_" are not turned into Vercel Functions.
import { createHash, timingSafeEqual } from "node:crypto";

// Optional password: if GLAZE_PASSWORD is unset, the site is open to everyone.
// If it is set, requests need a matching x-glaze-password header (constant-time check).
export function authorized(request) {
  const expected = process.env.GLAZE_PASSWORD;
  if (!expected) return true;
  const given = request.headers.get("x-glaze-password") || "";
  const a = createHash("sha256").update(given).digest();
  const b = createHash("sha256").update(expected).digest();
  return timingSafeEqual(a, b);
}

export function json(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}

// Call the Modal app. redirect: "manual" because Modal answers 303 when a request
// waits ~150s for a cold container; we report that as "warming" and the page retries.
export function modal(path, init = {}) {
  const base = (process.env.MODAL_URL || "").replace(/\/+$/, "");
  return fetch(base + path, { ...init, redirect: "manual", signal: AbortSignal.timeout(280_000) });
}

// Modal can answer 303 (long wait), 500/502/504 (container still booting) or 503 (model loading)
// during a cold start. All of these mean "retry shortly"; the page gives up after a few rounds.
export function isWarming(res) {
  return res.status === 0 || res.status === 303 || res.status >= 500;
}
