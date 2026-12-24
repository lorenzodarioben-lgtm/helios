// The published pages in real browsers: every page opens without an error, and the links in the README and the film land
// on what they promise.
import { expect, test } from "@playwright/test";

const APP = "assets/observatory/";
const problems = new WeakMap();
test.beforeEach(async ({ page }) => {
  const list = []; problems.set(page, list);
  page.on("pageerror", (e) => list.push(`error: ${e.message}`));
  page.on("console", (m) => { if (m.type() === "error") list.push(`console: ${m.text()}`); });
  page.on("response", (r) => { if (r.status() >= 400) list.push(`${r.status()} ${r.url()}`); });
  page.on("request", (r) => { if (!/^(http:\/\/127\.0\.0\.1:8317\/|data:|blob:)/.test(r.url())) list.push(`outside request: ${r.url()}`); });
});
test.afterEach(async ({ page }) => { expect(problems.get(page)).toEqual([]); });
const overflow = (page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

for (const route of ["", "#render", "#workload", "#scheduler", "#hardware", "#performance", "#correctness", "#stress", "#provenance", "#defence"]) {
  test(`opens ${route || "the overview"}`, async ({ page }) => {
    await page.goto(APP + route);
    await expect(page.locator("#main h1, #main h2").first()).toBeVisible();
    if (route) await expect(page.locator("#main")).not.toBeEmpty();
    expect(await overflow(page)).toBeLessThanOrEqual(0);
  });
}

test("the 2.31 s link shows the moment, on all three runs", async ({ page }) => {
  await page.goto(APP + "#scheduler?policy=compare&t=2.31");
  await expect(page.locator("#sc-clock")).toHaveText("2.310");
  await expect(page.locator("#sc-cmp-static")).toContainText("118");
  await expect(page.locator("#sc-cmp-static")).toContainText("26 left");
  for (const p of ["dynamic", "adaptive"]) await expect(page.locator(`#sc-cmp-${p}`)).toContainText("all 144 tiles done");
  // the grids themselves are drawn, and the unfinished one is much paler in its last row than the finished ones
  const tone = await page.locator("canvas.sc-cmp").evaluateAll((all) => all.map((c) => { const d = c.getContext("2d").getImageData(0, Math.round(c.height * 0.93), c.width, 1).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s / (d.length / 4) / 3; }));
  expect(tone).toHaveLength(3);
  expect(tone[0]).toBeGreaterThan(tone[1] + 40); expect(tone[0]).toBeGreaterThan(tone[2] + 40);
  const box = await page.locator("canvas.sc-cmp").first().boundingBox(); // and it is on the screen without scrolling
  expect(box.y).toBeGreaterThanOrEqual(0); expect(box.y + box.height).toBeLessThanOrEqual(page.viewportSize().height);
});

test("the three moments, by link, by button and back again", async ({ page }) => {
  for (const [t, clock, count] of [["0.889", "0.889", "89"], ["3.36", "3.360", "143"]]) {
    await page.goto(APP + "#scheduler?policy=compare&t=" + t);
    await expect(page.locator("#sc-clock")).toHaveText(clock); await expect(page.locator("#sc-cmp-static")).toContainText(count);
  }
  await page.locator(".moments button").nth(1).click();
  await expect(page.locator("#sc-clock")).toHaveText("2.310"); await expect(page).toHaveURL(/t=2\.310/);
  await page.reload(); await expect(page.locator("#sc-clock")).toHaveText("2.310");
});

test("the replay runs through to the last tile", async ({ page }) => {
  await page.goto(APP + "#scheduler?policy=compare&t=0.8");
  await page.locator('#sc-speed button[data-k="1"]').click(); await page.locator("#sc-play").click();
  await expect(page.locator("#sc-cmp-static")).toContainText("all 144 tiles done", { timeout: 60_000 });
  await expect(page.locator("#sc-clock")).toHaveText(/^3\.37/);
});

test("the short address keeps the moment", async ({ page }) => {
  await page.goto("index.html#scheduler?policy=compare&t=2.31");
  await expect(page).toHaveURL(/assets\/observatory\/#scheduler\?policy=compare&t=2\.31/);
  await expect(page.locator("#sc-clock")).toHaveText("2.310");
});

test("a broken link still opens a page", async ({ page }) => {
  await page.goto(APP + "#scheduler?policy=%E0%A4%A&t=soon"); await expect(page.locator("#sc-clock")).toBeVisible();
  await page.goto(APP + "#nothing"); await expect(page.locator("#main h1").first()).toBeVisible();
});

test("the gallery links choose their scene", async ({ page }) => {
  for (const scene of ["reflective", "showcase", "imbalanced", "bvh_stress", "scheduler_stress", "uniform"]) {
    await page.goto(`${APP}#render?scene=${scene}`);
    await expect(page.locator("#rl-img")).toHaveAttribute("src", new RegExp(scene.replace(/_/g, "[-_]")));
    await expect.poll(() => page.locator("#rl-img").evaluate((i) => i.naturalWidth)).toBeGreaterThan(0);
  }
});

test("works with the keyboard and without motion", async ({ browser }) => {
  const context = await browser.newContext({ reducedMotion: "reduce", viewport: { width: 1366, height: 768 } }), page = await context.newPage();
  await page.goto("http://127.0.0.1:8317/" + APP + "#scheduler?policy=compare&t=0.889");
  await page.locator(".moments button").nth(1).focus(); await page.keyboard.press("Enter");
  await expect(page.locator("#sc-clock")).toHaveText("2.310");
  expect(await page.evaluate(() => !!window.HeliosLiquidCursor?.active)).toBe(false);
  await context.close();
});

test("the left edge opens the menu only where the rail is", async ({ page, isMobile }) => {
  await page.goto(APP + "#scheduler?policy=compare&t=2.31"); await expect(page.locator("#sc-clock")).toHaveText("2.310");
  await page.mouse.move(200, 300); await page.mouse.move(2, 300);
  if (isMobile) { await page.waitForTimeout(600); await expect(page.locator("#nav")).not.toHaveClass(/open/); }
  else await expect(page.locator("#nav")).toHaveClass(/open/);
});

test("the film page: player, captions, transcript and the way back", async ({ page, browserName, isMobile }) => {
  await page.goto("film/");
  const video = page.locator("video");
  await expect(video).toHaveJSProperty("controls", true); await expect(video).toHaveAttribute("playsinline", ""); await expect(video).toHaveJSProperty("autoplay", false);
  await expect(page.locator("#transcript")).toBeVisible(); expect(await overflow(page)).toBeLessThanOrEqual(0);
  const box = await video.boundingBox(); expect(box.width / box.height).toBeCloseTo(16 / 9, 1); // no empty bands around the picture
  if (browserName === "firefox") await expect.poll(() => video.evaluate((v) => v.videoWidth || v.error?.code || 0)).not.toBe(0);
  const plays = await video.evaluate((v) => v.canPlayType('video/mp4; codecs="avc1.64002A, mp4a.40.2"'));
  if (plays) { // a browser without the H.264 decoder cannot open the file; checks/test_published.py reads its header instead
    await expect.poll(() => video.evaluate((v) => v.videoWidth)).toBe(1920);
    expect(await video.evaluate((v) => v.duration)).toBeGreaterThan(50);
  }
  await page.getByRole("link", { name: "Replay the race" }).click();
  await expect(page.locator("#sc-clock")).toHaveText("2.310");
});
