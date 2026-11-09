// GET /api/health          -> wakes the Modal container; { ready: true|false }
// GET /api/health?auth=1   -> only checks the password, never touches Modal
import { authorized, json, modal } from "./_lib.js";

export async function GET(request) {
  if (!authorized(request)) return json(401, { error: "wrong password" });
  if (new URL(request.url).searchParams.has("auth")) return json(200, { ok: true });
  try {
    const res = await modal("/health");
    return json(200, { ready: res.ok });
  } catch {
    return json(200, { ready: false });
  }
}
