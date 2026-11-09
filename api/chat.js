// POST /api/chat  { messages: [{ role: "user" | "assistant", content }] }
// Streams the model's OpenAI-style SSE response straight through to the browser.
import { authorized, isWarming, json, modal } from "./_lib.js";

const MAX_MESSAGES = 40;
const MAX_CHARS = 8000;

function validMessages(messages) {
  return (
    Array.isArray(messages) &&
    messages.length > 0 &&
    messages.length <= MAX_MESSAGES &&
    messages.every(
      (m) =>
        (m?.role === "user" || m?.role === "assistant") &&
        typeof m.content === "string" &&
        m.content.length <= MAX_CHARS,
    )
  );
}

export async function POST(request) {
  if (!authorized(request)) return json(401, { error: "wrong password" });

  let body;
  try {
    body = await request.json();
  } catch {
    return json(400, { error: "invalid JSON" });
  }
  if (!validMessages(body?.messages)) return json(400, { error: "invalid messages" });

  let upstream;
  try {
    upstream = await modal("/v1/chat/completions", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${process.env.LLAMA_API_KEY}`,
      },
      body: JSON.stringify({
        // Only role and content are forwarded, so callers can't add a system prompt or other fields.
        messages: body.messages.map(({ role, content }) => ({ role, content })),
        stream: true,
        temperature: 0.8,
        max_tokens: 700,
      }),
    });
  } catch {
    return json(503, { warming: true });
  }

  if (isWarming(upstream)) return json(503, { warming: true });
  if (!upstream.ok) return json(502, { error: `model error ${upstream.status}` });

  return new Response(upstream.body, {
    headers: { "Content-Type": "text/event-stream", "Cache-Control": "no-store" },
  });
}
