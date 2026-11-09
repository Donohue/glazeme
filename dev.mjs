// Local stand-in for Vercel: serves public/index.html and routes /api/* to the same handlers.
// Run with: npm run dev   (reads .env.local)
import http from "node:http";
import { readFile } from "node:fs/promises";
import { Readable } from "node:stream";

const routes = {
  "/api/chat": await import("./api/chat.js"),
  "/api/health": await import("./api/health.js"),
};
const PORT = process.env.PORT || 3001;

http
  .createServer(async (req, res) => {
    const url = new URL(req.url, `http://localhost:${PORT}`);
    const mod = routes[url.pathname];
    if (mod) {
      const handler = mod[req.method];
      if (!handler) return res.writeHead(405).end();
      const hasBody = !["GET", "HEAD"].includes(req.method);
      const request = new Request(url, {
        method: req.method,
        headers: req.headers,
        body: hasBody ? Readable.toWeb(req) : undefined,
        duplex: "half",
      });
      const response = await handler(request);
      res.writeHead(response.status, Object.fromEntries(response.headers));
      if (response.body) for await (const chunk of response.body) res.write(chunk);
      return res.end();
    }
    if (url.pathname !== "/") return res.writeHead(404).end();
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(await readFile(new URL("./public/index.html", import.meta.url)));
  })
  .listen(PORT, "127.0.0.1", () => console.log(`http://localhost:${PORT}`));
