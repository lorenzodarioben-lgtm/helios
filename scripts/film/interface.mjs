// Film the real Observatory: two short gestures, stepped at 60 frames per second on a controlled clock.
//   node scripts/film/interface.mjs --out DIR [--url http://127.0.0.1:8420/assets/observatory/]
// Serve the repository first (python scripts/observatory/serve.py, or any static server) and pass its address.
import { createRequire } from "node:module";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
const { chromium } = createRequire(new URL("../../checks/package.json", import.meta.url))("@playwright/test");
const opt = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1]; };
const out = opt("out"), url = opt("url", "http://127.0.0.1:8420/assets/observatory/"), only = opt("only", "");
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const pad = (i) => String(i).padStart(3, "0"), ease = (x) => { const u = Math.min(1, Math.max(0, x)); return u < 0.5 ? 4 * u ** 3 : 1 - (2 - 2 * u) ** 3 / 2; };

async function open(route) {
  const page = await (await browser.newContext({ viewport: { width: 1920, height: 1080 } })).newPage();
  page.on("pageerror", (e) => { console.error(e); process.exitCode = 1; });
  await page.clock.install({ time: 0 }); await page.clock.pauseAt(1); await page.goto(url + route); await page.waitForLoadState("load");
  for (let i = 0; i < 20; i++) { await page.clock.runFor(60); await page.waitForTimeout(60); } // entrances finish, the montage stays on its first render
  return page;
}
async function film(page, name, frames, pointer) {
  let last = null;
  for (let i = 0; i < frames; i++) {
    const p = pointer(i / 60);
    if (p && (!last || p[0] !== last[0] || p[1] !== last[1])) { await page.mouse.move(p[0], p[1]); last = p; }
    await page.clock.runFor(i % 3 ? 17 : 16); // 50 ms every three frames
    await page.screenshot({ path: join(out, `${name}-${pad(i)}.png`), animations: "allow" });
  }
}
const meta = { workload: { frames: 120 }, hero: { frames: 168 } };

{ // the pointer reads tiles in the Workload Microscope
  const page = await open("#workload"), box = await page.locator("#wm-canvas").boundingBox();
  meta.workload.rect = { x: box.x, y: box.y, w: box.width, h: box.height };
  const at = (c, r) => [box.x + ((c + 0.5) * box.width) / 16, box.y + ((r + 0.5) * box.height) / 9], stops = [[0.75, at(10, 4)], [1.25, at(8, 6)], [1.7, at(14, 6)]];
  if (!only || only === "workload") await film(page, "workload", meta.workload.frames, (t) => {
    if (t < 0.6) return null; let p = stops[0][1];
    for (let k = 1; k < stops.length; k++) { const u = ease((t - stops[k - 1][0]) / (stops[k][0] - stops[k - 1][0])); if (t >= stops[k - 1][0]) p = [stops[k - 1][1][0] + (stops[k][1][0] - stops[k - 1][1][0]) * u, stops[k - 1][1][1] + (stops[k][1][1] - stops[k - 1][1][1]) * u]; }
    return p;
  });
}
{ // the liquid cursor crosses the opening render
  const page = await open("");
  const path = [[1730, 330], [1430, 720], [1080, 640], [955, 470]], at = (u) => [0, 1].map((k) => (1 - u) ** 3 * path[0][k] + 3 * (1 - u) ** 2 * u * path[1][k] + 3 * (1 - u) * u * u * path[2][k] + u ** 3 * path[3][k]);
  await page.mouse.move(...path[0]); await page.clock.runFor(300);
  if (!only || only === "hero") await film(page, "hero", meta.hero.frames, (t) => {
    const u = Math.min(1, Math.max(0, (t - 0.2) / 2.2)); return at(u * u * (3 - 2 * u)); // over the metal sphere, to rest inside the glass one
  });
}
writeFileSync(join(out, "ui.json"), JSON.stringify(meta, null, 1) + "\n");
await browser.close();
