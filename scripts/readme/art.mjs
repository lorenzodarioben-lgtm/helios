// Draw the README artwork as PNG frames; pack.py turns them into the files in docs/media.
//   node scripts/readme/art.mjs --out DIR
import { mkdirSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { opt, stage } from "../film/stage.mjs";
const out = resolve(opt("out")[0]); mkdirSync(out, { recursive: true });
const st = await stage(out, "/scripts/readme/art.html"); await st.page.waitForFunction(() => window.art, null, { timeout: 60000 });
const { end, freeze, last, doors } = await st.page.evaluate(() => ({ end: art.end, freeze: art.freeze, last: art.last, doors: art.doors }));
const reel = []; // [file, milliseconds]
async function draw(name, t, ms = 0, n = 0) {
  const url = await st.page.evaluate(([a, b]) => { art.show(a, b); return art.png(); }, [name, t]), file = ms ? `${name}-${String(n).padStart(3, "0")}.png` : `${name}.png`;
  writeFileSync(join(out, file), Buffer.from(url.split(",")[1], "base64")); reel.push([name, file, ms]);
}
const FPS = 20, step = 1000 / FPS;
for (const name of ["moment-first", "moment-left", "moment-last", "social", "guess", "button-replay", "button-film", "button-observatory", ...doors.map((d) => `door-${d}`)]) await draw(name, 0);
await draw("race-phone", freeze);
await draw("banner-phone", end); await draw("banner-phone-night", end); await draw("race", freeze); await draw("banner", end); await draw("banner-night", end); // the stills; animation frames follow under the same names
let n; const from = 0.62, seconds = 3.6; // the picture already covers the words when the banner starts, then completes
for (const name of ["banner", "banner-night"]) { n = 0; for (let i = 0; i <= seconds * FPS; i++) await draw(name, from + (end - from) * (i / (seconds * FPS)), i === seconds * FPS ? 1000 : step, n++); }
n = 0; for (let t = 0; t < freeze; t += 0.7 / FPS) await draw("race", t, step, n++);
await draw("race", freeze, 3200, n++);
for (let t = freeze + 0.5 / FPS; t < last; t += 0.5 / FPS) await draw("race", t, step, n++);
await draw("race", last, 1800, n++);
writeFileSync(join(out, "reel.json"), JSON.stringify(reel)); await st.close();
