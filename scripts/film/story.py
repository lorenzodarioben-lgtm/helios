"""The facts behind the README artwork and the film, computed from the Observatory's published data.

  python scripts/film/story.py            print the story as JSON
  python scripts/film/story.py --write    refresh docs/media/story.json

Nothing is typed in here: every count, time and ratio comes from assets/observatory/data/*.json. The tests in
checks/ recompute the same values from the raw CSV files, so a changed dataset cannot leave an old caption behind.
A tile counts as finished when its recorded end is at or before the clock (e <= t), the Observatory's own rule.
"""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "assets/observatory/data"
OUT = ROOT / "docs/media/story.json"
POLICIES = ("static", "dynamic", "adaptive")
SITE = "https://lorenzodarioben-lgtm.github.io/helios/"


def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def finished(tiles, t):
    return [x["id"] for x in tiles if x["e"] <= t]


def link(t):
    return f"{SITE}assets/observatory/#scheduler?policy=compare&t={t:g}"


def build():
    sched, work, perf, corr = load("scheduler"), load("workload"), load("performance"), load("correctness")
    runs = sched["policies"]
    static = runs["static"]
    ends = {w: max(x["e"] for x in static["tiles"] if x["w"] == w) for w in static["workers"]}
    last = max(static["tiles"], key=lambda x: x["e"])
    # Three moments, each defined by a rule rather than by a number:
    first_stop = math.ceil(min(ends.values()) * 1000) / 1000                                    # first worker out of work
    freeze = math.ceil(max(runs[p]["wall_seconds"] for p in ("dynamic", "adaptive")) * 100) / 100  # both others complete
    final = round((last["s"] + last["e"]) / 2, 2)                                                # last tile in flight

    def state(t):
        out = {}
        for p in POLICIES:
            tiles = runs[p]["tiles"]
            done = finished(tiles, t)
            out[p] = {"done": len(done), "left": len(tiles) - len(done),
                      "by_worker": {str(w): sum(1 for x in tiles if x["w"] == w and x["e"] <= t) for w in runs[p]["workers"]}}
        return out

    cond = {c["id"]: c for c in perf["strong"]["conditions"]}
    seq, omp = cond["sequential:1x1"], cond["openmp:1x8"]
    s = work["summary"]
    return {
        "experiment": sched["experiment"], "scene": sched["scene"], "tiles": len(static["tiles"]),
        "alignment": sched["alignment"],
        "runs": {p: {"run_id": runs[p]["run_id"], "wall_seconds": runs[p]["wall_seconds"], "last_tile_end": runs[p]["derived_end_seconds"],
                     "assignments": runs[p]["assignments"], "tiles_per_worker": runs[p]["tiles_per_worker"]} for p in POLICIES},
        "static_worker_end": {str(w): e for w, e in ends.items()},
        "worker_ratio": round(max(ends.values()) / min(ends.values()), 2),
        "last_tile": last["id"],
        "left_at_freeze": sorted(x["id"] for x in static["tiles"] if x["e"] > freeze),
        "moments": [{"id": i, "t": t, "url": link(t), "state": state(t)}
                    for i, t in (("first-worker-stops", first_stop), ("tiles-left", freeze), ("final-tile", final))],
        "workload": {"experiment": work["experiment"], "cheapest_tile": s["cheapest_tile"], "cheapest_ms": s["cheapest_ms"],
                     "dearest_tile": s["dearest_tile"], "dearest_ms": s["dearest_ms"], "ratio": s["ratio"]},
        "scaling": {"experiment": perf["strong"]["experiment"], "sequential_s": seq["median"], "openmp8_s": omp["median"],
                    "speedup": omp["speedup"], "runs": omp["n_valid"]},
        "backends": [b["label"] for b in corr["backends"]],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    text = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"
    if a.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
