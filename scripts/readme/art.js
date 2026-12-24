// The README artwork, drawn from the same recorded runs as the film and the Observatory. show(name, t) draws one frame.
import { C, COLS, ROWS, NAMES, FORMAL, RUN, story, work, canvas, g, pic, text, digits, alpha, plate, lanes, showBusy, gridLines, frameTile, cell, done, images } from "../film/film.js";

const FREEZE = story.moments[1].t, LEFT = story.left_at_freeze.length;
function size(w, h, color = C.paper) { canvas.width = w; canvas.height = h; g.imageSmoothingQuality = "high"; g.fillStyle = color; g.fillRect(0, 0, w, h); }
// The outline around the tiles the fixed split has not reached.
function gap(r) {
  const a = cell(r, story.left_at_freeze[0]), b = cell(r, 143); g.strokeStyle = C.ink; g.lineWidth = 4; g.beginPath();
  g.moveTo(a.x, a.y); g.lineTo(b.x + b.w, a.y); g.lineTo(b.x + b.w, b.y + b.h); g.lineTo(r.x, b.y + b.h); g.lineTo(r.x, b.y); g.lineTo(a.x, b.y); g.closePath(); g.stroke();
}

// The banner: one picture arriving in the order in which a recorded dynamic run finished its tiles.
function banner(t, w, h, r, words) {
  size(w, h); const busy = [];
  plate("dynamic", r, t, { edge: 0, gap: t >= RUN.dynamic.derived_end_seconds ? 0.001 : 2, busy }); showBusy(busy, 4);
  if (t >= RUN.dynamic.derived_end_seconds) g.drawImage(pic("imbalanced"), r.x, r.y, r.w, r.h);
  words();
}
// The same banner for the dark theme. Every tile is as bright as the time it took: sky stays dark, glass lights up.
const NIGHT = "#0d1117", LIT = "#eef1f3", COST = work.tiles.map((x) => x.compute_ms), MOST = Math.max(...COST);
function night(t, w, h, r, words) {
  size(w, h, NIGHT); const busy = [], img = pic("imbalanced"), iw = img.width / COLS, ih = img.height / ROWS;
  for (const x of RUN.dynamic.tiles) {
    const c = cell(r, x.id);
    if (x.e <= t) {
      const x0 = Math.floor(c.x), y0 = Math.floor(c.y), x1 = Math.floor(c.x + c.w), y1 = Math.floor(c.y + c.h);
      g.filter = "brightness(1.18) contrast(1.12)"; g.drawImage(img, (x.id % COLS) * iw, Math.floor(x.id / COLS) * ih, iw, ih, x0, y0, x1 - x0, y1 - y0); g.filter = "none";
      alpha(0.94 * (1 - (COST[x.id] / MOST) ** 0.72), () => { g.fillStyle = NIGHT; g.fillRect(x0, y0, x1 - x0, y1 - y0); });
    } else if (x.s <= t) busy.push(c);
  }
  for (const c of busy) frameTile(c, "#e0a04a", 4);
  words(LIT);
}
const wide = (color) => { text("HELIOS", 82, 196, 176, { weight: 300, track: 0.03, color }); text("One image.", 92, 276, 50, { color }); text("Seven ways to render it.", 92, 338, 50, { color }); };
const phone = (color) => { g.fillStyle = color ? NIGHT : C.paper; g.fillRect(0, 0, 960, 366); text("HELIOS", 44, 180, 178, { weight: 300, track: 0.02, color }); text("One image.", 52, 256, 54, { color }); text("Seven ways to render it.", 52, 320, 54, { color }); };

function column(p, r, T, o = {}) {
  const busy = [], n = done(p, T), k = r.w / 520, left = 144 - n;
  plate(p, r, T, { edge: Math.max(3, 4 * k), owned: p === "static", busy }); showBusy(busy, 4);
  if (p === "static" && Math.abs(T - FREEZE) < 1e-9) gap(r);
  text(NAMES[p], r.x, r.y - 20, 38); text(FORMAL[p], r.x + r.w, r.y - 20, 26, { align: "right", text: 1, color: C.ink2 });
  lanes(p, r.x, r.y + r.h + 20, r.w, 13, T);
  const y = r.y + r.h + (o.low ?? 144), end = RUN[p].derived_end_seconds, s = n < 144 ? String(left) : end.toFixed(2);
  const say = n < 144 ? (left === 1 ? "tile left" : "tiles left") : "s, finished", color = n < 144 ? C.ink : C.w1;
  if (o.side) { digits(s, 800, r.y + 150, 92, { color, align: "right" }); text(n < 144 ? say : "seconds", 800, r.y + 194, 32, { color: C.ink2, align: "right" }); return; }
  const w = digits(s, r.x - 2, y, 96, { color });
  text(say, r.x + w + 14, y - 2, 34, { color: C.ink2 });
}
function race(T) {
  size(1760, 740);
  ["static", "dynamic", "adaptive"].forEach((p, i) => column(p, { x: 60 + i * 560, y: 96, w: 520, h: 292.5 }, T));
  const y = 654, k = 1640 / 3.5; g.fillStyle = C.rule; g.fillRect(60, y, 1640, 2);
  for (let s = 0; s <= 3; s++) { g.fillRect(60 + s * k, y, 2, 12); text(`${s} s`, 60 + s * k, y + 46, 26, { text: 1, color: C.ink2, align: s ? "center" : "left" }); }
  g.fillStyle = C.now; g.fillRect(60, y - 2, T * k, 6); g.beginPath(); g.arc(60 + T * k, y + 1, 11, 0, 7); g.fill();
  digits(T.toFixed(2), 1660, y - 22, 64, { align: "right" }); text("s", 1700, y - 23, 40, { align: "right", color: C.ink2 });
}
function racePhone(T) {
  size(840, 1480); ["static", "dynamic", "adaptive"].forEach((p, i) => column(p, { x: 40, y: 190 + i * 430, w: 520, h: 292.5 }, T, { side: true }));
  const w = digits(T.toFixed(2), 38, 96, 84); text("seconds into three recorded runs", 38 + w + 18, 94, 30, { color: C.ink2 });
}
// One moment of the fixed split, cropped to what matters.
function moment(T, head, sub) {
  size(840, 640); const r = { x: 40, y: 40, w: 760, h: 427.5 }, busy = [];
  plate("static", r, T, { edge: 6, owned: true, busy }); showBusy(busy, 5); if (T === FREEZE) gap(r);
  const w = digits(T.toFixed(T * 100 % 1 > 1e-6 && T < 1 ? 3 : 2), 38, 556, 76); text("s", 38 + w + 8, 555, 44, { color: C.ink2 });
  text(head, 800, 534, 40, { align: "right" }); text(sub, 800, 580, 30, { align: "right", color: C.ink2 });
}
// The card for links shared elsewhere: the freeze, and the line that names the project.
function social() {
  size(1280, 640); const r = { x: 560, y: 96, w: 720 * 16 / 9 * 0.62, h: 446.4 }, busy = [];
  r.w = 793.6; plate("static", r, FREEZE, { edge: 6, owned: true, busy }); showBusy(busy, 5);
  text("HELIOS", 60, 196, 118, { weight: 300, track: 0.02 });
  text("One image.", 66, 282, 44); text("Seven ways", 66, 338, 44); text("to render it.", 66, 394, 44);
  text(`${LEFT} tiles left`, 66, 500, 38, { weight: 600 }); text("after 2.31 seconds", 66, 543, 30, { color: C.ink2 });
  text("Lorenzo Dario Ben", 66, 598, 26, { color: C.ink2, text: 1 });
}
// The three main links. A drawn mark and a few words, nothing else.
function button(w, color, label, extra, mark) {
  size(w, 136, color); g.fillStyle = "#ffffff"; mark(44, 68); g.fillStyle = "#ffffff";
  text(label, 118, 87, 52, { color: "#ffffff" }); if (extra) text(extra, w - 40, 86, 42, { color: "#ffffff", align: "right", weight: 300 });
}
// One render cut into nine linked tiles, one for every room of the Observatory. The digit is the room's key there.
const DOORS = [["render", "Render Lab", "Six scenes, grain by grain", 2], ["workload", "Workload", "What every tile cost", 3], ["scheduler", "Scheduler", "The race, on your clock", 4],
  ["hardware", "Hardware", "Processes times threads", 5], ["performance", "Performance", "Speed, and one slowdown", 6], ["correctness", "Correctness", "458 images, one check", 7],
  ["stress", "Limits", "Where it had to stop", 8], ["provenance", "Provenance", "Where numbers come from", 9], ["defence", "Q&A", "Hard questions, answered", 0]];
function door(i) {
  const w = 600, h = 380, img = pic("reflective"), scale = Math.max((3 * w) / img.width, (3 * h) / img.height), [, name, sub, key] = DOORS[i], cx = i % 3, cy = Math.floor(i / 3);
  size(w, h); const top = (img.height * scale - 3 * h) / 2; g.drawImage(img, 0, 0, img.width, img.height, -cx * w - (img.width * scale - 3 * w) / 2, -cy * h - top, img.width * scale, img.height * scale);
  g.fillStyle = "rgba(16, 20, 23, 0.8)"; g.fillRect(0, h - 128, w, 128);
  text(name, 28, h - 68, 58, { color: "#ffffff" }); text(sub, 30, h - 24, 32, { color: "#dfe4e7", text: 1 });
  g.strokeStyle = "#ffffff"; g.lineWidth = 3; g.strokeRect(w - 80, h - 104, 52, 52); text(String(key), w - 54, h - 65, 38, { color: "#ffffff", align: "center" });
  g.fillStyle = C.paper; if (cx < 2) g.fillRect(w - 4, 0, 4, h); if (cy < 2) g.fillRect(0, h - 4, w, 4);
}
// The question under the race: three tiles of the same picture, and one of them took the longest of all 144.
const GUESS = [["A", 26], ["B", 72], ["C", story.workload.dearest_tile]];
function guess() {
  size(1760, 720); const r = { x: 0, y: 0, w: 1760, h: 990 }, img = pic("imbalanced"); g.drawImage(img, r.x, r.y, r.w, r.h);
  gridLines(r, 0.35, "#ffffff", 1.5);
  for (const [name, id] of GUESS) {
    const c = cell(r, id); frameTile(c, "#ffffff", 7); g.fillStyle = C.ink; g.fillRect(c.x - 4, c.y - 74, 70, 74); text(name, c.x + 31, c.y - 18, 58, { color: "#ffffff", align: "center", weight: 600 });
  }
}
const M = story.moments, W1 = story.moments[0].state.static.by_worker;
const ART = {
  banner: (t) => banner(t, 1760, 720, { x: 0, y: 0, w: 1760, h: 990 }, wide),
  "banner-phone": (t) => banner(t, 960, 960, { x: -440, y: 150, w: 1493.4, h: 840 }, phone),
  "banner-night": (t) => night(t, 1760, 720, { x: 0, y: 0, w: 1760, h: 990 }, wide),
  "banner-phone-night": (t) => night(t, 960, 960, { x: -440, y: 150, w: 1493.4, h: 840 }, phone),
  race, "race-phone": racePhone,
  "moment-first": () => moment(M[0].t, "Worker 1 is out of work", `Worker 2 has ${72 - W1[2]} tiles to go`),
  "moment-left": () => moment(M[1].t, `${LEFT} tiles left`, "Both other runs are done"),
  "moment-last": () => moment(M[2].t, "The final tile", "One worker still rendering"),
  social,
  "button-replay": () => button(780, "#0f6f6b", "Replay the race", "2.31 s", (x, y) => { g.beginPath(); g.moveTo(x, y - 26); g.lineTo(x + 46, y); g.lineTo(x, y + 26); g.closePath(); g.fill(); }),
  "button-film": () => button(540, C.w2, "Watch the film", "", (x, y) => { g.fillRect(x, y - 26, 46, 52); g.fillStyle = C.w2; for (const d of [-18, -4, 10]) { g.fillRect(x + 5, y + d, 6, 8); g.fillRect(x + 35, y + d, 6, 8); } }),
  "button-observatory": () => button(690, C.w2, "Open the Observatory", "", (x, y) => { for (let i = 0; i < 9; i++) if (i !== 5) g.fillRect(x + (i % 3) * 17, y - 25 + Math.floor(i / 3) * 17, 14, 14); }),
  guess,
  ...Object.fromEntries(DOORS.map((d, i) => [`door-${d[0]}`, () => door(i)])),
};
for (const n of ["reflective"]) images.set(n, await createImageBitmap(await (await fetch(new URL(`../../assets/showcase/gallery/${n}-hero.png`, import.meta.url))).blob()));
window.art = { doors: DOORS.map((d) => d[0]), guess: GUESS, show: (name, t) => { g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; ART[name](t); return [canvas.width, canvas.height]; }, png: () => canvas.toDataURL("image/png"), end: RUN.dynamic.derived_end_seconds, freeze: FREEZE, last: story.runs.static.last_tile_end };
