// A small static server for the repository plus one Chromium page, shared by the film and the README artwork.
// /shots/… is the picture folder given on the command line; a POST carries one drawn frame, raw RGBA.
import { createServer } from "node:http";
import { createReadStream, existsSync, statSync } from "node:fs";
import { createRequire } from "node:module";
import { extname, join, normalize, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const { chromium } = createRequire(new URL("../../checks/package.json", import.meta.url))("@playwright/test");
export const ROOT = resolve(fileURLToPath(new URL("../..", import.meta.url)));
export const opt = (n) => process.argv.flatMap((a, i) => (a === `--${n}` ? [process.argv[i + 1]] : []));
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".png": "image/png", ".webp": "image/webp" };

export async function stage(shots, path) {
  let receive = null;
  const server = createServer((req, res) => {
    const p = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname));
    if (req.method === "POST") { receive(req).then(() => res.writeHead(204), () => res.writeHead(500)).finally(() => res.end()); return; }
    const inShots = p.startsWith(`${sep}shots${sep}`), base = inShots ? shots : ROOT, file = join(base, inShots ? p.slice(7) : p);
    if (!file.startsWith(base + sep) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { "Content-Type": TYPES[extname(file)] ?? "application/octet-stream" }); createReadStream(file).pipe(res);
  }).listen(0, "127.0.0.1");
  await new Promise((r) => server.once("listening", r));
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  page.on("pageerror", (e) => { console.error(e); process.exitCode = 1; });
  await page.goto(`http://127.0.0.1:${server.address().port}${path}`);
  return { page, onFrame: (f) => { receive = f; }, close: async () => { await browser.close(); server.close(); } };
}
// Write each frame to a stream, whole and once: a sender that lost its connection may repeat a frame.
export const pipeTo = (out, bytes) => {
  let last = null;
  return async (req) => {
    const parts = []; for await (const d of req) parts.push(d);
    const frame = Buffer.concat(parts); if (frame.length !== bytes) throw new Error("incomplete frame");
    if (req.url === last) return;
    last = req.url; if (!out.write(frame)) await new Promise((ok) => out.once("drain", ok));
  };
};
