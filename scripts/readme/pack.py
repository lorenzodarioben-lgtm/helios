"""Pack the frames of art.mjs into docs/media and draw the vector pieces.   python scripts/readme/pack.py --frames DIR"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/media"
W1, W2, NOW = "#13847f", "#3d5f80", "#c3821f"


def animated(name, files, loop, quality):
    pics = [Image.open(f).convert("RGB") for f, _ in files]
    out = OUT / f"{name}.webp"
    pics[0].save(out, save_all=True, append_images=pics[1:], duration=[round(ms) for _, ms in files], loop=loop, quality=quality, method=4, minimize_size=False)
    print(f"{out.name}: {len(pics)} frames, {sum(ms for _, ms in files) / 1000:.1f} s, {out.stat().st_size / 1e6:.2f} MB")


def divider():
    """The two workers of the dynamic run, tile by tile: a rule between chapters that is also a record."""
    run = json.loads((ROOT / "assets/observatory/data/scheduler.json").read_text(encoding="utf-8"))["policies"]["dynamic"]
    k = 1760 / run["derived_end_seconds"]
    bars = "".join(f'<rect x="{t["s"] * k:.1f}" y="{4 if t["w"] == 1 else 12}" width="{max(0.8, (t["e"] - t["s"]) * k - 1):.1f}" height="5" fill="{W1 if t["w"] == 1 else W2}"/>' for t in run["tiles"])
    (OUT / "divider.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1760 21" width="1760" height="21" role="img"><title>Two workers, 144 tiles</title>{bars}</svg>\n', encoding="utf-8", newline="\n")


def path_of_light(name, ink, soft, paper):
    """An illustration, not data: camera, ray, box hierarchy, light, tile, worker. The numbers match the list in the README."""
    grid = "".join(f'<rect x="{1180 + c * 44}" y="{100 + r * 44}" width="42" height="42" fill="{NOW if (c, r) == (5, 2) else W1 if r < 2 or (r == 2 and c < 5) else soft}" fill-opacity="{1 if (c, r) == (5, 2) else 0.75 if r < 2 or (r == 2 and c < 5) else 0.35}"/>' for r in range(5) for c in range(8))
    spot = lambda n, x, y: f'<circle cx="{x}" cy="{y}" r="27" fill="{ink}"/><text x="{x}" y="{y + 12}" text-anchor="middle" font-size="34" font-weight="600" fill="{paper}">{n}</text>'
    lanes = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="14" fill="{c}"/>' for x, y, w, c in ((1180, 356, 205, W1), (1180, 380, 262, W2)))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 430" width="1600" height="430" font-family="Bahnschrift, 'DIN Alternate', 'Segoe UI', Helvetica, Arial, sans-serif" role="img">
<title>From a camera ray to a finished tile</title>
<g fill="none" stroke="{ink}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">
<path d="M60 190h90v70H60zM150 212l40-24v74l-40-24"/>
<path d="M190 225L596 262" stroke="{NOW}" stroke-width="5"/>
<path d="M596 262L770 66" stroke="{NOW}" stroke-width="5" stroke-dasharray="4 13"/>
<path d="M596 262L724 318L838 290" stroke="{NOW}" stroke-width="5"/>
<g stroke="{soft}" stroke-width="3"><rect x="420" y="120" width="600" height="280"/><rect x="444" y="176" width="290" height="204"/><rect x="760" y="196" width="240" height="184"/></g>
<circle cx="660" cy="290" r="70"/><circle cx="540" cy="330" r="34"/><circle cx="900" cy="300" r="62"/>
<path d="M700 40h150l-40 34h-70z" fill="{ink}" fill-opacity="0.12"/>
<path d="M1060 250h80m-22-20l24 20-24 20"/></g>
{grid}{lanes}
{spot(1, 105, 310)}{spot(2, 305, 190)}{spot(3, 468, 92)}{spot(4, 900, 56)}{spot(5, 1140, 122)}{spot(6, 1500, 377)}
</svg>
'''
    (OUT / name).write_text(svg, encoding="utf-8", newline="\n")


def real_time(name, ink, soft, track):
    """Five measured configurations as bars that take exactly as long to fill as the renders took. The loop waits, then restarts."""
    rows = {c["id"]: c for c in json.loads((ROOT / "assets/observatory/data/performance.json").read_text(encoding="utf-8"))["strong"]["conditions"]}
    show = (("sequential:1x1", "One thread", soft), ("mpi-static:4x1", "4 processes, fixed ranges", W2), ("openmp:1x4", "4 threads, own tiles", W2),
            ("hybrid-static:1x4", "4 threads, same tile", W2), ("openmp:1x8", "8 threads, own tiles", W1))
    loop, full, x0 = 7.0, 4.0, 470
    k, style, body = 980 / full, "", ""
    for i, (key, label, color) in enumerate(show):
        s, y, stop = rows[key]["median"], 24 + i * 72, rows[key]["median"] / loop * 100
        style += (f"@keyframes b{i}{{0%{{transform:scaleX(0);animation-timing-function:linear}}{stop:.3f}%,97%{{transform:scaleX(1);opacity:1}}100%{{transform:scaleX(1);opacity:0}}}}"
                  f"@keyframes n{i}{{0%,{stop:.3f}%{{opacity:0;animation-timing-function:step-end}}{stop + 0.01:.3f}%,97%{{opacity:1}}100%{{opacity:0}}}}"
                  f"#b{i}{{animation:b{i} {loop:g}s infinite}}#n{i}{{animation:n{i} {loop:g}s infinite}}")
        body += (f'<text x="{x0 - 24}" y="{y + 34}" text-anchor="end" font-size="31" fill="{ink}">{label}</text><rect x="{x0}" y="{y}" width="980" height="46" fill="{track}"/>'
                 f'<rect id="b{i}" class="bar" x="{x0}" y="{y}" width="{s * k:.1f}" height="46" fill="{color}"/>'
                 f'<text id="n{i}" x="{x0 + 996}" y="{y + 35}" font-size="34" fill="{ink}">{s:.2f} s</text>')
    axis = "".join(f'<path d="M{x0 + s * k:g} 384v12" stroke="{soft}" stroke-width="2"/><text x="{x0 + s * k:g}" y="424" text-anchor="middle" font-size="26" fill="{soft}">{s} s</text>' for s in range(5))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 436" width="1600" height="436" font-family="Bahnschrift, 'DIN Alternate', 'Segoe UI', Helvetica, Arial, sans-serif" role="img">
<title>Five ways to render one picture, in real time</title>
<style>.bar{{transform-box:fill-box;transform-origin:0 50%}}{style}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
{body}<path d="M{x0} 385h980" stroke="{soft}" stroke-width="2"/>{axis}
</svg>
'''
    (OUT / name).write_text(svg, encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", type=Path, required=True)
    d = ap.parse_args().frames
    OUT.mkdir(parents=True, exist_ok=True)
    reel = {}
    for name, file, ms in json.loads((d / "reel.json").read_text()):
        if ms:
            reel.setdefault(name, []).append((d / file, ms))
        else:
            im = Image.open(d / file).convert("RGB")
            if name == "social":
                im.save(OUT / "social-card.png", optimize=True)
            else:
                im.save(OUT / f"{name}{'-still' if name in ('banner', 'banner-night', 'race') else ''}.webp", quality=90, method=6)
    animated("banner", reel["banner"], 1, 88)
    animated("banner-night", reel["banner-night"], 1, 88)
    animated("race", reel["race"], 0, 84)
    divider()
    real_time("clock-light.svg", "#1b1e21", "#5c666e", "#e3e7e9")
    real_time("clock-dark.svg", "#e9ecee", "#9aa5ad", "#242b33")
    path_of_light("path-light.svg", "#1b1e21", "#9aa5ad", "#ffffff")
    path_of_light("path-dark.svg", "#e9ecee", "#6f7a83", "#14171a")
    for f in sorted(OUT.iterdir()):
        print(f"{f.stat().st_size / 1000:8.0f} kB  {f.name}")


if __name__ == "__main__":
    sys.exit(main())
