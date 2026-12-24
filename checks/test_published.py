"""What the README and the film page claim, against the data, the files and the links behind them."""
import csv
import json
import re
import struct
import sys
import unittest
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/film"))
import story  # noqa: E402

SITE = story.SITE
OBSERVATORY = SITE + "assets/observatory/"
STORY = json.loads((ROOT / "docs/media/story.json").read_text(encoding="utf-8"))
SCHEDULER = json.loads((ROOT / "assets/observatory/data/scheduler.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")
FILM = (ROOT / "film/index.html").read_text(encoding="utf-8")
PAGES = [ROOT / p for p in ("README.md", "film/index.html", "index.html", "docs/README.md", "checks/README.md", "scripts/film/README.md")]
MEDIA = sorted([*(ROOT / "docs/media").glob("*.*"), *(ROOT / "film").glob("*.*")])


def rows(path):
    with open(ROOT / path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def links(path):
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    text = re.sub(r"<script.*?</script>", "", text, flags=re.S)
    found = re.findall(r'(?:href|src|srcset|poster|content)="([^"]+)"', text)
    found = [f for f in found if re.match(r"(https?:|#|\.{0,2}/|[\w./-]+\.\w{2,4}(#|$)|[\w-]+/)", f) and " " not in f]
    return [unescape(x) for x in found + re.findall(r"\]\(([^)\s]+)\)", text)]


def anchors(path):
    text = path.read_text(encoding="utf-8")
    slugs = {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}
    return slugs | set(re.findall(r'id="([^"]+)"', text))


class Story(unittest.TestCase):
    def test_story_is_current(self):
        self.assertEqual(json.loads(json.dumps(story.build())), STORY, "run: python scripts/film/story.py --write")

    def test_fixed_split_from_the_raw_record(self):
        """The static run stores one duration per tile. Its workers go through their ranges in order."""
        raw, clock, ends = rows(SCHEDULER["policies"]["static"]["sources"][0]), {}, {}
        for r in raw:
            clock[r["worker"]] = clock.get(r["worker"], 0) + float(r["compute_seconds"]) + float(r["stall_seconds"])
            ends[int(r["tile_id"])] = clock[r["worker"]]
        self.assertEqual(sorted(ends), list(range(144)))
        self.assertAlmostEqual(clock["1"], STORY["static_worker_end"]["1"], places=4)
        self.assertAlmostEqual(clock["2"], STORY["static_worker_end"]["2"], places=4)
        self.assertEqual([i for i, e in ends.items() if e > 2.31], STORY["left_at_freeze"])
        self.assertEqual(len(STORY["left_at_freeze"]), 26)
        self.assertEqual(max(ends, key=ends.get), STORY["last_tile"])

    def test_other_runs_from_the_raw_traces(self):
        for policy, assignments in (("dynamic", 144), ("adaptive", 73)):
            trace = rows(SCHEDULER["policies"][policy]["sources"][1])
            self.assertEqual(len(trace), assignments)
            self.assertEqual(sum(int(r["tile_count"]) for r in trace), 144)
            self.assertLess(max(float(r["completed_seconds"]) for r in trace), 2.31)

    def test_moments(self):
        self.assertEqual([m["t"] for m in STORY["moments"]], [0.889, 2.31, 3.36])
        first, freeze, final = (m["state"] for m in STORY["moments"])
        self.assertEqual(first["static"]["by_worker"], {"1": 72, "2": 17})
        self.assertEqual([freeze[p]["left"] for p in story.POLICIES], [26, 0, 0])
        self.assertEqual(final["static"]["left"], 1)


class Claims(unittest.TestCase):
    """Sentences with numbers, rebuilt from the data. If the data moves, the sentence has to."""

    def expect(self, text, *parts):
        flat = re.sub(r"\s+", " ", unescape(text))
        for p in parts:
            with self.subTest(p):
                self.assertIn(p, flat)

    def test_readme(self):
        s, runs, scale = STORY["static_worker_end"], STORY["runs"], STORY["scaling"]
        self.expect(README, f"runs out after {s['1']:.2f} seconds", f"the other one needs {s['2']:.2f}", f"same picture in {runs['dynamic']['last_tile_end']:.2f}",
                    f"{len(STORY['left_at_freeze'])} tiles left", f"glass up to {STORY['workload']['dearest_ms']:.0f}", f"sky takes about {STORY['workload']['cheapest_ms']:.0f} milliseconds",
                    f"**{scale['speedup']:.2f}×**: {scale['openmp8_s']:.3f} s instead of {scale['sequential_s']:.3f} s", f"with {runs['adaptive']['assignments']} assignments instead of {runs['dynamic']['assignments']}")

    def test_readme_puzzles(self):
        data = lambda n: json.loads((ROOT / f"assets/observatory/data/{n}.json").read_text(encoding="utf-8"))
        tiles, perf = {t["id"]: t for t in data("workload")["tiles"]}, data("performance")
        art = dict(re.findall(r'\["([AB])", (\d+)\]', (ROOT / "scripts/readme/art.js").read_text(encoding="utf-8")))
        lamp, red, glass, sky = tiles[int(art["A"])], tiles[int(art["B"])], tiles[STORY["workload"]["dearest_tile"]], tiles[STORY["workload"]["cheapest_tile"]]
        self.assertEqual(lamp["rays"], sky["rays"])
        self.assertTrue(2.8 < red["rays"] / sky["rays"] < 3)
        case, ab = perf["case"], {g["id"]: g for g in perf["ab"]["groups"]}
        self.assertEqual(case["hist_pair_vs_openmp4"]["faster_blocks"], 0)
        self.assertLess(case["max_rank_send_s_median"], 0.001)
        self.expect(README, f"**{lamp['compute_ms']:.1f} milliseconds.**", f"**{red['compute_ms']:.1f} milliseconds.**", f"**{glass['compute_ms']:.1f} milliseconds, the slowest of all 144.**",
                    f"took {sky['compute_ms']:.1f}. That is {glass['compute_ms'] / sky['compute_ms']:.0f} times", f"**{case['hist_pair_vs_openmp4']['change']:.0%} slower**",
                    f"{-ab['hybrid-static-2x2']['counter-only']['change']:.0%} faster. Most", f"became {-ab['hybrid-static-2x2']['fixed']['change']:.0%} faster",
                    f"one thread gained {-ab['sequential']['fixed']['change']:.0%}", f"about {case['rays_per_image'] / 1e6:.0f} million times per image")

    def test_real_time_chart(self):
        rows = {c["id"]: c["median"] for c in json.loads((ROOT / "assets/observatory/data/performance.json").read_text(encoding="utf-8"))["strong"]["conditions"]}
        for name in ("clock-light.svg", "clock-dark.svg"):
            svg = (ROOT / "docs/media" / name).read_text(encoding="utf-8")
            for i, key in enumerate(("sequential:1x1", "mpi-static:4x1", "openmp:1x4", "hybrid-static:1x4", "openmp:1x8")):
                stop = float(re.search(rf"@keyframes b{i}.*?linear}}([\d.]+)%", svg)[1])
                self.assertAlmostEqual(stop / 100 * 7, rows[key], places=2, msg="a bar takes as long as the render")
                self.assertIn(f"{rows[key]:.2f}", unescape(README))

    def test_film_page(self):
        s, runs, scale, work = STORY["static_worker_end"], STORY["runs"], STORY["scaling"], STORY["workload"]
        self.expect(FILM, f"“{len(STORY['left_at_freeze'])} tiles left.”", f"{work['cheapest_ms']:.1f} milliseconds for the quickest, {work['dearest_ms']:.1f} for the slowest",
                    f"ends at {s['2']:.2f} seconds, the others at {runs['dynamic']['last_tile_end']:.2f} and {runs['adaptive']['last_tile_end']:.2f}", "Worker 2 has 55 tiles still to go",
                    f"One thread needs {scale['sequential_s']:.2f} seconds, eight threads need {scale['openmp8_s']:.2f}", f"“{scale['speedup']:.2f}× faster on four cores.”")


class Links(unittest.TestCase):
    def test_local_links_lead_somewhere(self):
        for page in PAGES:
            for link in links(page):
                if link.startswith(SITE):
                    target, base = link[len(SITE):], ROOT
                elif re.match(r"https?:|data:|mailto:", link):
                    continue
                else:
                    target, base = link, page.parent
                part = urlsplit(target)
                with self.subTest(page=page.relative_to(ROOT).as_posix(), link=link):
                    path = (base / unquote(part.path)).resolve() if part.path else page
                    self.assertTrue(path.exists(), "no such file")
                    if part.fragment and path.suffix == ".md":
                        self.assertIn(part.fragment, anchors(path))

    def test_observatory_routes(self):
        js = (ROOT / "assets/observatory/app.js").read_text(encoding="utf-8")
        sections = set(re.findall(r'\{ id: "([a-z]+)", num:', js))
        scenes = {g["scene"] for g in json.loads((ROOT / "assets/observatory/data/scenes.json").read_text(encoding="utf-8"))["gallery"]}
        values = {"scene": scenes, "policy": {"compare", *story.POLICIES}, "view": {"case", "speedup"}}
        seen = set()
        for page in PAGES:
            for link in links(page):
                m = re.search(r"assets/observatory/#(\w+)(?:\?(.*))?$", link)
                if not m:
                    continue
                with self.subTest(link):
                    self.assertIn(m[1], sections)
                    for k, v in parse_qs(m[2] or "").items():
                        if k == "t":
                            self.assertTrue(0 <= float(v[0]) <= STORY["runs"]["static"]["last_tile_end"])
                        else:
                            self.assertIn(v[0], values[k])
                    seen.add(link.split("#")[1])
        self.assertIn("scheduler?policy=compare&t=2.31", seen)
        self.assertEqual({s.split("scene=")[1] for s in seen if "scene=" in s}, scenes, "the gallery shows every scene")

    def test_pictures_have_text(self):
        for page, text in (("README", README), ("film", FILM)):
            for tag in re.findall(r"<img [^>]*>", text):
                with self.subTest(tag[:80]):
                    self.assertRegex(tag, r'alt="')
                    if "divider" not in tag:
                        self.assertGreater(len(re.search(r'alt="([^"]*)"', tag)[1]), 20)


def atoms(data, start=0, end=None):
    end = len(data) if end is None else end
    while start + 8 <= end:
        size, kind = struct.unpack(">I4s", data[start:start + 8])
        head = 8
        if size == 1:
            size, head = struct.unpack(">Q", data[start + 8:start + 16])[0], 16
        size = size or end - start
        yield kind.decode("latin-1"), start + head, start + size
        start += size


def find(data, path, start=0, end=None):
    head, *rest = path.split("/")
    for kind, a, b in atoms(data, start, end):
        if kind == head:
            if rest:
                yield from find(data, "/".join(rest), a, b)
            else:
                yield a, b


def webp_size(data):
    kind = data[12:16]
    if kind == b"VP8X":
        return tuple(1 + int.from_bytes(data[i:i + 3], "little") for i in (24, 27))
    if kind == b"VP8 ":
        return tuple(x & 0x3FFF for x in struct.unpack("<HH", data[26:30]))
    bits = int.from_bytes(data[21:25], "little")
    return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1


class Media(unittest.TestCase):
    def test_film_stream(self):
        data = (ROOT / "film/helios-the-last-tile.mp4").read_bytes()
        order = [k for k, _, _ in atoms(data)]
        self.assertLess(order.index("moov"), order.index("mdat"), "the index comes first, so playback starts at once")
        kinds = {}
        for a, b in find(data, "moov/trak"):
            handler = next(find(data, "mdia/hdlr", a, b))[0]
            kinds[data[handler + 8:handler + 12].decode()] = (a, b)
        self.assertEqual(set(kinds), {"vide", "soun"})
        a, b = kinds["vide"]
        entry = next(find(data, "mdia/minf/stbl/stsd", a, b))[0] + 8
        self.assertEqual(data[entry + 4:entry + 8], b"avc1")
        self.assertEqual(struct.unpack(">HH", data[entry + 32:entry + 36]), (1920, 1080))
        scale, length = struct.unpack(">II", data[(m := next(find(data, "mdia/mdhd", a, b))[0]) + 12:m + 20])
        t = next(find(data, "mdia/minf/stbl/stts", a, b))[0]
        self.assertEqual(struct.unpack(">I", data[t + 4:t + 8])[0], 1, "constant frame rate: one entry in the time table")
        count, delta = struct.unpack(">II", data[t + 8:t + 16])
        self.assertEqual(scale / delta, 60)
        self.assertTrue(50 <= length / scale <= 65)
        self.assertEqual(count, round(length / delta))
        a, b = kinds["soun"]
        entry = next(find(data, "mdia/minf/stbl/stsd", a, b))[0] + 8
        self.assertEqual((data[entry + 4:entry + 8], struct.unpack(">H", data[entry + 24:entry + 26])[0]), (b"mp4a", 2))

    def test_picture_sizes(self):
        want = {"banner.webp": (1760, 720), "banner-still.webp": (1760, 720), "race.webp": (1760, 740), "race-still.webp": (1760, 740), "trailer.webp": (960, 540),
                "banner-night.webp": (1760, 720), "banner-night-still.webp": (1760, 720), "banner-phone-night.webp": (960, 960), "banner-phone.webp": (960, 960), "guess.webp": (1760, 720)}
        for name, size in want.items():
            with self.subTest(name):
                self.assertEqual(webp_size((ROOT / "docs/media" / name).read_bytes()), size)
        card = (ROOT / "docs/media/social-card.png").read_bytes()
        self.assertEqual(struct.unpack(">II", card[16:24]), (1280, 640))

    def test_animations(self):
        for name, plays, low, high in (("banner.webp", 1, 3, 6), ("banner-night.webp", 1, 3, 6), ("race.webp", 0, 8, 14), ("trailer.webp", 0, 6, 10)):
            data, at, seconds, loop = (ROOT / "docs/media" / name).read_bytes(), 12, 0, None
            while at + 8 <= len(data):
                kind, size = data[at:at + 4], int.from_bytes(data[at + 4:at + 8], "little")
                if kind == b"ANIM":
                    loop = int.from_bytes(data[at + 12:at + 14], "little")
                if kind == b"ANMF":
                    seconds += int.from_bytes(data[at + 20:at + 23], "little") / 1000
                at += 8 + size + size % 2
            with self.subTest(name):
                self.assertEqual(loop, plays)
                self.assertTrue(low <= seconds <= high, seconds)

    def test_weight(self):
        limits = {"helios-the-last-tile.mp4": 30e6, "trailer.webp": 6e6, "race.webp": 3e6}
        for f in MEDIA:
            with self.subTest(f.name):
                self.assertLessEqual(f.stat().st_size, limits.get(f.name, 0.6e6))

    def test_vector_files_stand_alone(self):
        for f in (ROOT / "docs/media").glob("*.svg"):
            text = f.read_text(encoding="utf-8")
            with self.subTest(f.name):
                self.assertNotRegex(text, r"<script|<image|foreignObject|href=")
                self.assertIn("<title>", text)

    def test_captions(self):
        text = (ROOT / "film/captions.vtt").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("WEBVTT\n\n"))
        clock = lambda s: int(s[:2]) * 60 + float(s[3:])
        cues = [(clock(a), clock(b)) for a, b in re.findall(r"^(\d\d:\d\d\.\d{3}) --> (\d\d:\d\d\.\d{3})$", text, re.M)]
        self.assertGreater(len(cues), 10)
        for (a, b), (c, _) in zip(cues, cues[1:] + [(61, 61)]):
            self.assertTrue(a < b <= c, (a, b, c))

    def test_nothing_private_in_the_files(self):
        for f in MEDIA:
            with self.subTest(f.name):
                self.assertNotRegex(f.read_bytes().decode("latin-1"), r"[A-Z]:\\Users|/home/[a-z]|/Users/[a-z]")


if __name__ == "__main__":
    unittest.main()
