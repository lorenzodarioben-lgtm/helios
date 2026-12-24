// The Last Tile: every frame of the film as a function of time. renderAt(t) draws the frame for t seconds and nothing else
// decides what is on screen, so a frame can be drawn alone, twice or out of order. Counts, tile times and ratios come from
// docs/media/story.json and assets/observatory/data; pictures come from shots.py; interface footage from interface.mjs.
const W = 1920, H = 1080, COLS = 16, ROWS = 9;
const C = { paper: "#f6f5f1", ink: "#1b1e21", ink2: "#4a5259", ink3: "#6b737a", rule: "#c9ccca", blank: "#e6e9ea", w1: "#13847f", w2: "#3d5f80", now: "#c3821f" };
const canvas = document.getElementById("stage"), g = canvas.getContext("2d", { willReadFrequently: true });
g.imageSmoothingQuality = "high";
const here = (u) => new URL(u, import.meta.url), json = (u) => fetch(here(u)).then((r) => { if (!r.ok) throw new Error(u); return r.json(); });
const [TL, story, sched, work] = await Promise.all(["timeline.json", "../../docs/media/story.json", "../../assets/observatory/data/scheduler.json", "../../assets/observatory/data/workload.json"].map(json));
const S = TL.scenes, WALL = 1 / TL.fps;

// ---------------------------------------------------------------- small tools
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const mix = (a, b, x) => a + (b - a) * x;
const seg = (t, a, d) => clamp((t - a) / d);
const out = (x) => 1 - (1 - x) ** 3;
const inout = (x) => (x < 0.5 ? 4 * x ** 3 : 1 - (2 - 2 * x) ** 3 / 2);
const smooth = (x) => x * x * (3 - 2 * x);
const DISPLAY = "Bahnschrift, 'DIN Alternate', sans-serif", TEXT = "'Segoe UI Variable Text', 'Segoe UI', sans-serif";
const alpha = (a, f) => { if (a <= 0.002) return; g.save(); g.globalAlpha *= clamp(a); f(); g.restore(); };
function text(s, x, y, size, o = {}) {
  g.save();
  g.font = `${o.weight ?? 400} ${size}px ${o.text ? TEXT : DISPLAY}`;
  g.letterSpacing = `${(o.track ?? 0) * size}px`;
  g.fontKerning = "normal"; g.textAlign = o.align ?? "left"; g.fillStyle = o.color ?? C.ink;
  if (o.tnum) g.fontVariantCaps = "normal";
  g.globalAlpha *= clamp(o.alpha ?? 1);
  g.fillText(s, x, y); const w = g.measureText(s).width; g.restore(); return w;
}
// Figures that change on screen: each digit sits in a cell of equal width, so nothing jitters.
function digits(s, x, y, size, o = {}) {
  g.save(); g.font = `${o.weight ?? 300} ${size}px ${DISPLAY}`; const cell = g.measureText("0").width, dot = g.measureText(".").width; g.restore();
  const widths = [...s].map((c) => (/\d/.test(c) ? cell : c === "." ? dot : c === " " ? cell * 0.4 : cell));
  let at = o.align === "right" ? x - widths.reduce((a, b) => a + b, 0) : x;
  [...s].forEach((c, i) => { text(c, at + widths[i] / 2, y, size, { ...o, align: "center", weight: o.weight ?? 300 }); at += widths[i]; });
  return widths.reduce((a, b) => a + b, 0);
}
// Text that arrives by rising a little and leaves by fading.
function say(t, s, x, y, size, from, to, o = {}) {
  const a = out(seg(t, from, 0.55)) * (1 - smooth(seg(t, to, 0.35)));
  if (a > 0) text(s, x, y + (1 - out(seg(t, from, 0.7))) * 18, size, { ...o, alpha: a * (o.alpha ?? 1) });
}
const paper = () => { g.fillStyle = C.paper; g.fillRect(0, 0, W, H); };
const images = new Map();
async function load(...names) {
  await Promise.all(names.filter((n) => !images.has(n)).map(async (n) => {
    const r = await fetch(n); if (!r.ok) throw new Error(`missing picture ${n}`);
    images.set(n, await createImageBitmap(await r.blob()));
  }));
}
const pic = (n) => images.get(n);
const SHOT = (n) => `/shots/${n}`;

// ---------------------------------------------------------------- tiles
const sx = (i) => (i % COLS), sy = (i) => Math.floor(i / COLS);
// A change that travels over the picture tile by tile, starting at one tile. Returns 0..1 per tile.
function wave(t, start, spread, each, from) {
  const max = Math.hypot(Math.max(sx(from), COLS - 1 - sx(from)), Math.max(sy(from), ROWS - 1 - sy(from)));
  return (i) => clamp((t - start - (Math.hypot(sx(i) - sx(from), sy(i) - sy(from)) / max) * spread) / each);
}
function tileReveal(img, p, r = { x: 0, y: 0, w: W, h: H }) {
  const tw = r.w / COLS, th = r.h / ROWS, iw = img.width / COLS, ih = img.height / ROWS;
  for (let i = 0; i < COLS * ROWS; i++) {
    const k = out(p(i)); if (k <= 0) continue;
    const m = (1 - k) / 2, x = r.x + sx(i) * tw, y = r.y + sy(i) * th;
    g.drawImage(img, (sx(i) + m) * iw, (sy(i) + m) * ih, iw * k, ih * k, x + m * tw, y + m * th, tw * k, th * k);
  }
}
function gridLines(r, a, color = C.paper, lw = 1.5) {
  alpha(a, () => {
    g.strokeStyle = color; g.lineWidth = lw; g.beginPath();
    for (let i = 1; i < COLS; i++) { const x = Math.round(r.x + (i * r.w) / COLS); g.moveTo(x, r.y); g.lineTo(x, r.y + r.h); }
    for (let i = 1; i < ROWS; i++) { const y = Math.round(r.y + (i * r.h) / ROWS); g.moveTo(r.x, y); g.lineTo(r.x + r.w, y); }
    g.stroke();
  });
}
const cell = (r, i) => ({ x: r.x + (sx(i) * r.w) / COLS, y: r.y + (sy(i) * r.h) / ROWS, w: r.w / COLS, h: r.h / ROWS });
const frameTile = (c, color, lw, grow = 0) => { g.strokeStyle = color; g.lineWidth = lw; g.strokeRect(c.x - grow, c.y - grow, c.w + 2 * grow, c.h + 2 * grow); };

// ---------------------------------------------------------------- 1  the reflection
const P = { x: 972, y: 546 }, TILE = 4 * COLS + 8; // the shared centre of the enlargements, and the tile it lies in
function drawZoom(width) {
  const level = clamp(Math.floor(Math.log2(W / width) + 1e-9), 0, 4), full = W / 2 ** level, img = pic(SHOT(`zoom/level${level}.png`));
  const x0 = P.x * (1 - full / W), y0 = P.y * (1 - full / W), vx = P.x * (1 - width / W), vy = P.y * (1 - width / W), k = img.width / full;
  g.drawImage(img, (vx - x0) * k, (vy - y0) * k, width * k, ((width * H) / W) * k, 0, 0, W, H);
  return { x: -vx * (W / width), y: -vy * (W / width), w: W * (W / width), h: H * (W / width) };
}
function reflection(t) {
  const u = seg(t, 0.35, 4.5), e = u < 1 ? inout(u) * 0.55 + smooth(u) * 0.45 : 1;
  const r = drawZoom(2 ** mix(Math.log2(62), Math.log2(W), e));
  gridLines(r, smooth(seg(t, 4.1, 0.8)) * 0.5);
  alpha(seg(t, 4.5, 0.5), () => frameTile(cell(r, TILE), C.now, 4, mix(26, 0, out(seg(t, 4.5, 0.6)))));
  say(t, "HELIOS", 130, 218, 132, 3.7, 99, { weight: 300, track: 0.02 });
  say(t, "The Last Tile", 137, 278, 42, 4.0, 99, { weight: 400 });
}

// ---------------------------------------------------------------- 2  light
const SPP = [1, 2, 4, 8, 16, 32, 64, 128, 256], ladder = (k) => pic(SHOT(`ladder/${String(SPP[k]).padStart(4, "0")}.png`));
function light(t) {
  const L = TL.light, k = Math.floor((t - L.first) / L.step), top = SPP.length - 1;
  if (k < 0) {
    drawZoom(W); const p = wave(t, S.light[0], 0.4, 0.3, TILE);
    gridLines({ x: 0, y: 0, w: W, h: H }, 0.5 * (1 - seg(t, S.light[0], 0.4)));
    tileReveal(ladder(0), p);
  } else {
    g.drawImage(ladder(clamp(k - 1, 0, top)), 0, 0);
    if (k <= top && k > 0) tileReveal(ladder(k), wave(t, L.first + k * L.step, 0.24, 0.2, TILE));
    else g.drawImage(ladder(clamp(k, 0, top)), 0, 0);
  }
  alpha(1 - seg(t, S.light[0], 0.3), () => { text("HELIOS", 130, 218, 132, { weight: 300, track: 0.02 }); text("The Last Tile", 137, 278, 42); frameTile(cell({ x: 0, y: 0, w: W, h: H }, TILE), C.now, 4); });
  say(t, "Light, one sample at a time.", 120, 200, 58, 6.5, 99, { weight: 400 });
  const n = SPP[clamp(k, 0, top)], a = out(seg(t, 6.8, 0.5));
  alpha(a, () => { const w = digits(String(n), 116, 322, 112); text(n === 1 ? "sample in every pixel" : "samples in every pixel", 116 + w + 20, 320, 30); });
  // a loupe on the light focused by the glass sphere: the real pixels, enlarged ten times
  const src = { x: 938, y: 676, s: 34 }, L2 = { x: 1476, y: 74, s: 340 };
  alpha(a, () => {
    g.strokeStyle = C.ink; g.lineWidth = 2; g.strokeRect(src.x, src.y, src.s, src.s);
    g.save(); g.globalAlpha *= 0.55; g.lineWidth = 1.2; g.beginPath(); g.moveTo(src.x + src.s, src.y); g.lineTo(L2.x, L2.y + L2.s); g.stroke(); g.restore();
    g.save(); g.imageSmoothingEnabled = false;
    g.drawImage(k <= 0 ? ladder(0) : ladder(clamp(seg(t, L.first + k * L.step, 0.24) > 0.4 ? k : k - 1, 0, top)), src.x, src.y, src.s, src.s, L2.x, L2.y, L2.s, L2.s); g.restore();
    g.strokeRect(L2.x, L2.y, L2.s, L2.s);
  });
}

// ---------------------------------------------------------------- 3  the work
const SOLO = { x: 520, y: 150, w: 1280, h: 720 }, FULL = { x: 0, y: 0, w: W, h: H };
const lerpRect = (a, b, k) => ({ x: mix(a.x, b.x, k), y: mix(a.y, b.y, k), w: mix(a.w, b.w, k), h: mix(a.h, b.h, k) });
const MS = work.tiles.map((x) => x.compute_ms), DEAR = story.workload.dearest_tile, CHEAP = story.workload.cheapest_tile;
let ui = null; // { workload: {rect, frames}, hero: {frames} }, written by interface.mjs
// The measured time of every tile, written on it; the less work it took, the more its picture gives way to paper.
function costs(r, p) {
  for (let i = 0; i < 144; i++) {
    const c = cell(r, i), k = smooth(p(i)), share = MS[i] / MS[DEAR]; if (k <= 0) continue;
    alpha(k * 0.86 * (1 - share), () => { g.fillStyle = C.paper; g.fillRect(c.x + 1, c.y + 1, c.w - 2, c.h - 2); });
    text(MS[i].toFixed(1), c.x + c.w / 2, c.y + c.h / 2 + 8, (24 * r.w) / SOLO.w, { align: "center", weight: share > 0.5 ? 600 : 400, color: share > 0.5 ? "#ffffff" : C.ink, alpha: k });
  }
}
const workFrame = (t) => clamp(Math.floor((t - S.work[0] - 4.2) * 60), 0, ui.workload.frames - 1);
function workScene(t) {
  const T = S.work[0]; paper();
  const img = pic("imbalanced"), shrink = inout(seg(t, T + 0.75, 0.9)), r = lerpRect(FULL, SOLO, shrink);
  if (t < T + 0.75) { g.drawImage(ladder(8), 0, 0); tileReveal(img, wave(t, T, 0.45, 0.3, TILE)); }
  else g.drawImage(img, r.x, r.y, r.w, r.h);
  gridLines(r, smooth(seg(t, T + 0.9, 0.6)) * 0.85);
  costs(r, wave(t, T + 2.2, 0.7, 0.45, DEAR));
  const leave = 1 - smooth(seg(t, T + 4.0, 0.3));
  alpha(smooth(seg(t, T + 3.0, 0.4)) * leave, () => { frameTile(cell(r, DEAR), C.ink, 4); frameTile(cell(r, CHEAP), C.ink, 4); });
  const end = T + 4.15;
  say(t, "144 equal", 120, 204, 66, T + 1.3, end); say(t, "tiles.", 120, 274, 66, T + 1.36, end);
  say(t, "Unequal", 120, 392, 66, T + 2.3, end); say(t, "work.", 120, 462, 66, T + 2.36, end);
  say(t, `${MS[CHEAP].toFixed(1)} ms`, 120, 640, 52, T + 3.0, end, { weight: 300 }); say(t, "the quickest tile", 120, 678, 26, T + 3.0, end, { text: 1, color: C.ink2 });
  say(t, `${MS[DEAR].toFixed(1)} ms`, 120, 774, 52, T + 3.2, end, { weight: 300 }); say(t, "the slowest", 120, 812, 26, T + 3.2, end, { text: 1, color: C.ink2 });
  say(t, "Median compute time of seven sequential runs.  Imbalanced scene, 256 × 144, 192 samples per pixel.", 520, 930, 24, T + 2.6, end, { text: 1, color: C.ink2 });
  // into the real interface: the plate lands exactly on the picture of the Workload Microscope
  if (ui && t > T + 4.2) {
    const k = inout(seg(t, T + 4.2, 0.55)), q = lerpRect(SOLO, ui.workload.rect, k), f = workFrame(t);
    paper(); alpha(smooth(seg(t, T + 4.55, 0.25)), () => g.drawImage(pic(SHOT(`ui/workload-${String(f).padStart(3, "0")}.png`)), 0, 0));
    alpha(1 - smooth(seg(t, T + 4.78, 0.22)), () => { g.drawImage(img, q.x, q.y, q.w, q.h); gridLines(q, 0.85); costs(q, () => 1); });
  }
}

// ---------------------------------------------------------------- 4  the race
const R = TL.race, RUN = sched.policies, NAMES = { static: "Fixed halves", dynamic: "One at a time", adaptive: "Shrinking batches" };
const FORMAL = { static: "static", dynamic: "dynamic", adaptive: "adaptive" };
const FREEZE = story.moments[1].t, STOP = story.moments[0].t, LAST = story.last_tile, END = story.runs.static.last_tile_end;
const T1 = R.together.start + FREEZE / R.together.rate, T2 = T1 + R.freeze, T3 = T2 + (END - FREEZE) / R.resume_rate;
export const marks = { soloStop: R.solo.start + STOP / R.solo.rate, freeze: T1, resume: T2, last: T3 };
function clockAt(t) {
  if (t < R.reset) return clamp((t - R.solo.start) * R.solo.rate, 0, STOP);
  if (t < T1) return clamp((t - R.together.start) * R.together.rate, 0, FREEZE);
  return t < T2 ? FREEZE : Math.min(END, FREEZE + (t - T2) * R.resume_rate);
}
const done = (p, T, w) => RUN[p].tiles.filter((x) => x.e <= T && (w === undefined || x.w === w)).length;
function plate(p, r, T, o = {}) {
  const img = pic("imbalanced"), iw = img.width / COLS, ih = img.height / ROWS;
  for (const x of RUN[p].tiles) {
    const c = cell(r, x.id), tone = x.w === 1 ? C.w1 : C.w2, busy = x.s <= T && x.e > T;
    if (x.e <= T) {
      g.drawImage(img, sx(x.id) * iw, sy(x.id) * ih, iw, ih, c.x, c.y, c.w, c.h);
      const age = o.age ? clamp((T - x.e) / o.age) : 1; if (age < 1) alpha(0.7 * (1 - age), () => { g.fillStyle = "#ffffff"; g.fillRect(c.x, c.y, c.w, c.h); });
      g.fillStyle = tone; g.fillRect(c.x, c.y + c.h - o.edge, c.w, o.edge);
    } else {
      g.fillStyle = C.blank; g.fillRect(c.x, c.y, c.w, c.h);
      if (o.owned) { g.save(); g.globalAlpha *= 0.12; g.fillStyle = tone; g.fillRect(c.x, c.y, c.w, c.h); g.restore(); }
    }
    if (busy) o.busy?.push(c);
  }
  gridLines(r, 1, C.paper, o.gap ?? 2);
}
const showBusy = (list, lw) => list.forEach((c) => frameTile(c, C.now, lw, -lw / 2 + 1));
function lanes(p, x, y, w, h, T, o = {}) {
  const k = w / 3.5;
  for (const id of [1, 2]) {
    const yy = y + (id - 1) * (h + 8);
    g.fillStyle = C.blank; g.fillRect(x, yy, w, h); g.fillStyle = id === 1 ? C.w1 : C.w2;
    for (const q of RUN[p].tiles) if (q.w === id && q.s < T) g.fillRect(x + q.s * k, yy, Math.max(0.6, (Math.min(q.e, T) - q.s) * k), h);
  }
  g.fillStyle = C.now; g.fillRect(x + T * k - 1.5, y - 8, 3, 2 * h + 24);
}
const COL = [120, 700, 1280], SMALL = COL.map((x) => ({ x, y: 296, w: 520, h: 292.5 })), ORDER = ["static", "dynamic", "adaptive"];
function race(t) {
  paper(); const T = clockAt(t), busy = [];
  if (t < R.reset + 0.7) {
    const go = inout(seg(t, R.reset, 0.7)), r = lerpRect(SOLO, SMALL[0], go), leave = 1 - seg(t, R.reset - 0.1, 0.35), split = smooth(seg(t, 18.75, 0.45));
    const empty = seg(t, R.reset + 0.25, 0.4);
    if (t < R.solo.start - 0.05) { // the finished picture hands over to an empty grid, half per worker
      g.drawImage(pic("imbalanced"), r.x, r.y, r.w, r.h);
      const p = wave(t, S.race[0] + 0.05, 0.35, 0.25, 0);
      for (const x of RUN.static.tiles) { const c = cell(r, x.id), k = smooth(p(x.id)); alpha(k, () => { g.fillStyle = C.blank; g.fillRect(c.x, c.y, c.w, c.h); g.globalAlpha *= 0.12; g.fillStyle = x.w === 1 ? C.w1 : C.w2; g.fillRect(c.x, c.y, c.w, c.h); }); }
      gridLines(r, 1, C.paper, 2);
    } else { plate("static", r, T, { edge: mix(8, 4, go), owned: true, busy }); showBusy(busy, 5); }
    if (empty > 0) alpha(empty, () => { plate("static", r, 0, { edge: 4, owned: true }); });
    alpha(leave * split, () => {
      const names = [["Worker 1", C.w1, 1, 262], ["Worker 2", C.w2, 2, 622]];
      for (const [name, color, id, y] of names) {
        g.fillStyle = color; g.fillRect(120, y - 92, 26, 26); text(name, 160, y - 68, 36, { color });
        const n = done("static", T, id), idle = id === 1 && n === 72;
        const w = digits(String(n), 116, y + 62, 124, { color: C.ink }); text("of 72", 116 + w + 16, y + 60, 34, { color: C.ink2 });
        if (idle) say(t, "out of work", 120, y + 118, 40, marks.soloStop, 99, { color: C.ink });
        if (id === 2) say(t, `${72 - done("static", STOP, 2)} still to go`, 120, y + 118, 40, marks.soloStop + 0.35, 99, { color: C.ink });
      }
      lanes("static", 520, 900, 1280, 20, T);
      const x = 520; digits(T.toFixed(3), x, 1026, 58); text("seconds, at a quarter of real speed", x + 176, 1024, 28, { text: 1, color: C.ink2 });
      text("One recorded run, imbalanced scene", 1800, 1024, 24, { text: 1, align: "right", color: C.ink2 });
    });
    if (t < R.reset + 0.45) say(t, "Half the picture each.", 520, 112, 52, 18.8, R.reset - 0.1);
    if (go <= 0) return;
  }
  const inn = (i) => out(seg(t, R.reset + 0.25 + i * 0.12, 0.6)), rest = out(seg(t, R.reset + 0.45, 0.5));
  const expand = seg(t, T3 + 0.18, R.expand - 0.2), dim = t >= T1 ? smooth(seg(t, T1 + 0.05, 0.35)) * (1 - smooth(seg(t, T2 - 0.1, 0.3))) : 0;
  ORDER.forEach((p, i) => {
    const r = SMALL[i], a = inn(i), n = done(p, T), left = 144 - n, late = p === "static", fin = story.runs[p].last_tile_end, y = r.y;
    alpha(a * (late ? 1 : 1 - 0.55 * dim), () => {
      const b = [];
      if (!(late && t < R.reset + 0.7)) plate(p, r, T, { edge: 4, owned: late, busy: b });
      showBusy(b, 4);
      text(NAMES[p], r.x, y - 26, 40); text(FORMAL[p], r.x + r.w, y - 26, 26, { align: "right", text: 1, color: C.ink2 });
      lanes(p, r.x, y + r.h + 22, r.w, 14, T);
      if (n < 144) { const w = digits(String(n), r.x - 3, y + 446, 104); text("of 144 tiles", r.x + w + 14, y + 444, 30, { color: C.ink2 }); }
      else { const s = fin.toFixed(2), w = digits(s, r.x - 3, y + 446, 104, { color: late ? C.ink : C.w1 }); text("s, all 144 done", r.x + w + 12, y + 444, 30, { color: C.ink2 }); }
    });
  });
  if (dim > 0) alpha(dim, () => { // the gap that gives the moment its name
    const c = (id) => cell(SMALL[0], id), a = c(118), b = c(143);
    g.strokeStyle = C.ink; g.lineWidth = 4; g.beginPath(); g.moveTo(a.x, a.y - 1); g.lineTo(b.x + b.w + 1, a.y - 1); g.lineTo(b.x + b.w + 1, b.y + b.h + 1); g.lineTo(SMALL[0].x - 1, b.y + b.h + 1); g.lineTo(SMALL[0].x - 1, b.y - 1); g.lineTo(a.x, b.y - 1); g.closePath(); g.stroke();
  });
  alpha(rest, () => {
    const y = 896; g.fillStyle = C.rule; g.fillRect(120, y, 1680, 2); const k = 1680 / 3.5;
    for (let s = 0; s <= 7; s++) { g.fillRect(120 + (s / 2) * k - (s === 7 ? 2 : 0), y, 2, 12); }
    for (let s = 0; s <= 3; s++) text(`${s} s`, 120 + s * k, y + 44, 24, { text: 1, color: C.ink2, align: s ? "center" : "left" });
    g.fillStyle = C.now; g.fillRect(120, y - 2, T * k, 6); g.beginPath(); g.arc(120 + T * k, y + 1, 11, 0, 7); g.fill();
    digits(T.toFixed(2), 1800, 1026, 84, { align: "right", color: C.ink });
  });
  say(t, "Two workers. Three ways to share.", 120, 146, 60, R.reset + 0.5, T1 - 0.15);
  say(t, `${story.left_at_freeze.length} tiles left.`, 120, 154, 78, T1 + 0.05, T2 - 0.1, { weight: 600 });
  say(t, "The last tile decides.", 120, 146, 60, T2 + 0.3, 99);
  say(t, "Three separate recorded runs of the imbalanced scene, set on one clock.", 120, 1024, 26, R.reset + 0.7, 99, { text: 1, color: C.ink2 });
  if (t > T3) { // the last tile fills the frame
    const c = cell(SMALL[0], LAST), e = expand ** 2 * (3 - 2 * expand), r = lerpRect(c, FULL, inout(expand)), img = pic("imbalanced"), iw = img.width / COLS, ih = img.height / ROWS;
    const ring = out(seg(t, T3, 0.6)); alpha(1 - ring, () => frameTile(c, C.now, 5, 4 + ring * 60));
    if (expand > 0) { g.drawImage(img, sx(LAST) * iw, sy(LAST) * ih, iw, ih, r.x, r.y, r.w, r.h); alpha(1 - e, () => frameTile(r, C.now, 5)); }
    else frameTile(c, C.now, 5);
  }
}

// ---------------------------------------------------------------- 5  seven files
const STRIPS = ["sequential", "openmp", "mpi-static", "mpi-dynamic", "hybrid-static", "hybrid-dynamic", "hybrid-adaptive"], LABELS = story.backends;
let digest = null;
function seven(t) {
  const T = S.seven[0], img = pic("imbalanced"), iw = img.width / COLS, ih = img.height / ROWS;
  g.drawImage(img, sx(LAST) * iw, sy(LAST) * ih, iw, ih, 0, 0, W, H);
  const w = W / 7, join = smooth(seg(t, T + 3.0, 0.5)), names = 1 - smooth(seg(t, T + 3.2, 0.4));
  STRIPS.forEach((n, i) => {
    const at = T + 0.1 + i * 0.13, k = seg(t, at, 1.9); if (k <= 0) return;
    const e = 1 - (1 - k) ** 4, dy = (1 - e) * (i % 2 ? -H : H), x = Math.round(i * w), x1 = Math.round((i + 1) * w), im = pic(SHOT(`backends/${n}.png`));
    g.drawImage(im, x, 0, x1 - x, H, x, dy, x1 - x, H);
    alpha((1 - join) * 0.95, () => { g.fillStyle = C.paper; if (i) g.fillRect(x - 1, dy, 3, H); });
    alpha(names * out(seg(t, at + 0.7, 0.5)), () => text(LABELS[i], x + w / 2, 1022 + dy, 30, { align: "center", color: "#ffffff" }));
  });
  if (digest) {
    say(t, "Seven ways", 120, 124, 66, T + 1.9, T + 6.62, { weight: 400 }); say(t, "to share the work.", 120, 200, 66, T + 2.0, T + 6.62, { weight: 400 });
    say(t, "Not one pixel different.", 120, 300, 66, T + 3.35, T + 6.62, { weight: 600 });
    say(t, `Seven files, one SHA-256: ${digest.slice(0, 16)}…`, 120, 1010, 28, T + 3.6, T + 6.62, { text: 1, color: "#ffffff" });
  }
}

// ---------------------------------------------------------------- 6  real time
function scale(t) {
  const T = S.scale[0], A = TL.scale.start, k = 1300 / 4, x = 500, q = story.scaling, now = t - A; paper();
  const bars = [["One thread", q.sequential_s, 392, C.ink2], ["Eight threads", q.openmp8_s, 612, C.w1]];
  bars.forEach(([name, len, y, color], i) => {
    const a = out(seg(t, T + 0.45 + i * 0.12, 0.5)), v = clamp(now, 0, len), over = now >= len;
    alpha(a, () => {
      text(name, 120, y + 62, 48); g.fillStyle = C.blank; g.fillRect(x, y, 1300, 90); g.fillStyle = color; g.fillRect(x, y, v * k, 90);
      if (!over && now > 0) { g.fillStyle = C.now; g.fillRect(x + v * k - 3, y - 10, 6, 110); }
      const f = `${(over ? len : v).toFixed(2)}`, inside = v * k > 240; if (now > 0) { const dw = digits(f, inside ? x + v * k - 66 : x + v * k + 24, y + 65, 58, { color: inside ? "#ffffff" : C.ink, align: inside ? "right" : "left", weight: 400 }); text("s", inside ? x + v * k - 54 : x + v * k + 24 + dw + 10, y + 64, 40, { color: inside ? "#ffffff" : C.ink }); }
    });
  });
  // the picture leaves tile by tile, back to paper
  if (t < T + 0.9) { const p = wave(t, T, 0.45, 0.3, LAST), im = pic(SHOT("backends/sequential.png")); for (let i = 0; i < 144; i++) { const c = cell(FULL, i), m = out(p(i)) / 2; if (m < 0.5) g.drawImage(im, c.x + m * c.w, c.y + m * c.h, c.w * (1 - 2 * m), c.h * (1 - 2 * m), c.x + m * c.w, c.y + m * c.h, c.w * (1 - 2 * m), c.h * (1 - 2 * m)); } }
  const hit = A + q.openmp8_s, full = A + q.sequential_s;
  say(t, "The same picture, in real time.", 120, 208, 66, T + 0.6, full - 0.1);
  say(t, `${q.speedup.toFixed(2)}× faster on four cores.`, 120, 208, 66, full + 0.25, 99, { weight: 600 });
  alpha(out(seg(t, hit, 0.4)), () => { g.fillStyle = C.rule; g.fillRect(x + q.openmp8_s * k - 1, 482, 2, 130); });
  say(t, `Median of ${q.runs} runs of a separate experiment.  Imbalanced scene, 256 × 144.  Intel i7-11370H, 4 cores, 8 threads.`, 120, 850, 28, T + 0.9, 99, { text: 1, color: C.ink2 });
}

// ---------------------------------------------------------------- 7  the real Observatory, and 8  the end card
function observatory(t) {
  const f = clamp(Math.floor((t - S.observatory[0]) * 60 + 1e-6), 0, ui.hero.frames - 1);
  g.drawImage(pic(SHOT(`ui/hero-${String(f).padStart(3, "0")}.png`)), 0, 0);
  if (t < S.observatory[0] + 0.35) alpha(1 - smooth(seg(t, S.observatory[0], 0.35)), () => scale(S.observatory[0] - WALL));
}
const ARC = 300;
function close(t) {
  const T = S.close[0], f = clamp(Math.floor((t - T) * 60 + 1e-6), 0, ARC - 1);
  g.drawImage(pic(SHOT(`closing/${String(f).padStart(4, "0")}.png`)), 0, 0);
  if (t < T + 0.4) alpha(1 - smooth(seg(t, T, 0.4)), () => g.drawImage(pic(SHOT(`ui/hero-${String(ui.hero.frames - 1).padStart(3, "0")}.png`)), 0, 0));
  say(t, "Replay the race.", 116, 262, 116, T + 2.9, 99, { weight: 400 });
  say(t, "lorenzodarioben-lgtm.github.io/helios", 122, 324, 38, T + 3.5, 99);
  say(t, "HELIOS", 120, 1012, 46, T + 3.9, 99, { weight: 400, track: 0.02, color: "#ffffff" });
  say(t, "Lorenzo Dario Ben", 1800, 1012, 34, T + 4.0, 99, { color: "#ffffff", align: "right" });
}

// ---------------------------------------------------------------- frames
const DRAW = { reflection, light, work: workScene, race, seven, scale, observatory, close };
const sceneAt = (t) => Object.keys(S).find((k) => t >= S[k][0] - 1e-6 && t < S[k][1] - 1e-6) ?? "close";
const NEEDS = {
  reflection: () => [0, 1, 2, 3, 4].map((k) => SHOT(`zoom/level${k}.png`)),
  light: () => [SHOT("zoom/level0.png"), ...SPP.map((s) => SHOT(`ladder/${String(s).padStart(4, "0")}.png`))],
  work: () => [SHOT("ladder/0256.png")],
  race: () => [], seven: () => STRIPS.map((n) => SHOT(`backends/${n}.png`)), scale: () => [SHOT("backends/sequential.png")],
  observatory: () => [], close: () => [],
};
await document.fonts.ready;
ui = await json(SHOT("ui/ui.json")).catch(() => null);
const digests = await json(SHOT("backends/sha256.json")).catch(() => null);
if (digests) { const all = new Set(Object.values(digests)); if (all.size !== 1 || Object.keys(digests).length !== 7) throw new Error("the seven backend files are not identical"); digest = [...all][0]; }
images.set("imbalanced", await createImageBitmap(await (await fetch(here("../../assets/showcase/gallery/imbalanced-hero.png"))).blob()));
let ready = null;
export async function renderAt(t) {
  const name = sceneAt(t);
  if (ready !== name) { for (const [k, v] of images) if (k !== "imbalanced") { v.close(); images.delete(k); } await load(...NEEDS[name]()); ready = name; }
  if (name === "work" && ui && t > S.work[0] + 4.2) { // interface frames come one at a time, or they would fill the memory
    const n = SHOT(`ui/workload-${String(workFrame(t)).padStart(3, "0")}.png`);
    for (const [k, v] of images) if (k.includes("ui/workload") && k !== n) { v.close(); images.delete(k); }
    await load(n);
  }
  if (name === "observatory" || name === "close") { // long sequences come one frame at a time
    const f = Math.floor((t - S[name][0]) * 60 + 1e-6), last = SHOT(`ui/hero-${String(ui.hero.frames - 1).padStart(3, "0")}.png`);
    const need = name === "close" ? [SHOT(`closing/${String(clamp(f, 0, ARC - 1)).padStart(4, "0")}.png`), last] : [SHOT(`ui/hero-${String(clamp(f, 0, ui.hero.frames - 1)).padStart(3, "0")}.png`), SHOT("backends/sequential.png")];
    for (const [k, v] of images) if (k !== "imbalanced" && !need.includes(k)) { v.close(); images.delete(k); }
    await load(...need);
  }
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, W, H); DRAW[name](t);
}
export async function send(t, url) { await renderAt(t); const d = g.getImageData(0, 0, W, H).data; 
  for (let go = 1; ; go++) { // a busy machine can drop a local connection before anything is sent
    try { const r = await fetch(url, { method: "POST", body: d }); if (r.ok) return; throw new Error("frame refused"); }
    catch (e) { if (go === 5) throw e; await new Promise((ok) => setTimeout(ok, 400 * go)); }
  }
}
// for the README artwork, which draws the same plates at other sizes
export { C, COLS, ROWS, NAMES, FORMAL, RUN, SMALL, story, work, canvas, g, pic, text, digits, alpha, plate, lanes, showBusy, gridLines, frameTile, cell, done, clamp, load, images };
window.film = { renderAt, send, marks, scenes: S };
const at = new URLSearchParams(location.search).get("t"); if (at !== null) await renderAt(+at);
