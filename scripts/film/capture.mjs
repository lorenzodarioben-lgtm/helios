// Draw the film page frame by frame into ffmpeg. Nothing is recorded in real time, so a slow machine changes nothing.
//   node scripts/film/capture.mjs --shots DIR --out DIR [--scene NAME ...]        one near-lossless file per scene
//   node scripts/film/capture.mjs --shots DIR --out DIR --still 27.5 [--still …]   single frames as PNG
// Needs the packages of checks/ (npm ci --prefix checks), Chromium for Playwright, and ffmpeg on the PATH (or in FFMPEG).
import { mkdirSync, readFileSync, renameSync } from "node:fs";
import { spawn } from "node:child_process";
import { join, resolve } from "node:path";
import { opt, pipeTo, stage } from "./stage.mjs";

const out = resolve(opt("out")[0]), ffmpeg = process.env.FFMPEG || "ffmpeg", TL = JSON.parse(readFileSync(new URL("timeline.json", import.meta.url), "utf8"));
mkdirSync(out, { recursive: true });
const st = await stage(resolve(opt("shots")[0]), "/scripts/film/film.html");
await st.page.waitForFunction(() => window.film, null, { timeout: 120000 });
function encode(args) {
  const p = spawn(ffmpeg, ["-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", `${TL.width}x${TL.height}`, "-r", String(TL.fps), "-i", "-", ...args], { stdio: ["pipe", "inherit", "inherit"] });
  st.onFrame(pipeTo(p.stdin, TL.width * TL.height * 4));
  return () => new Promise((ok, fail) => { p.on("close", (c) => (c ? fail(new Error(`ffmpeg ${c}`)) : ok())); p.stdin.end(); });
}
const frame = (t) => st.page.evaluate((x) => window.film.send(x, `/frame?${x}`), t), stills = opt("still");
for (const t of stills) { const end = encode(["-frames:v", "1", join(out, `still-${Number(t).toFixed(2)}.png`)]); await frame(Number(t)); await end(); }
for (const name of stills.length ? [] : opt("scene").length ? opt("scene") : Object.keys(TL.scenes)) {
  const [a, b] = TL.scenes[name].map((s) => Math.round(s * TL.fps)), file = join(out, `${name}.mkv`), started = Date.now();
  const end = encode(["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv444p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "6", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", `${file}.part.mkv`]);
  for (let i = a; i < b; i++) { await frame(i / TL.fps); if ((i - a) % 120 === 119) console.log(`${name}: ${i - a + 1} of ${b - a}`); }
  await end(); renameSync(`${file}.part.mkv`, file); console.log(`${name}: ${b - a} frames in ${Math.round((Date.now() - started) / 1000)} s`);
}
await st.close();
