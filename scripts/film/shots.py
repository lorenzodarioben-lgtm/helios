"""Render the picture material of the film "The Last Tile". Presentation footage, not measurements.

  python scripts/film/shots.py --work DIR --views VIEWS_EXE --helios HELIOS_EXE [--helios-mpi HELIOS_MPI_EXE] [--only NAME ...]

  match      the presentation camera against the command line: same view, same bytes (stops everything on a mismatch)
  ladder     reflective, 1920x1080, 1 to 256 samples per pixel; nothing but the sample count changes
  backends   showcase, 1920x1080, 64 samples per pixel, once per execution strategy; all seven files must be equal
  zoom       reflective, five nested enlargements of the same view (up to 32x), rendered, not scaled
  arc        reflective, a camera move around the ring of spheres, 300 views for 5 seconds at 60 frames per second

Finished files are kept, so an interrupted run resumes. Nothing is written outside --work.
Build the camera first:  g++ -std=c++20 -O3 -DNDEBUG -I include src/core.cpp scripts/film/views.cpp -o views
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

W, H = 1920, 1080
SPP = [1, 2, 4, 8, 16, 32, 64, 128, 256]
BACKENDS = [("sequential", 0, 1), ("openmp", 0, 8), ("mpi-static", 4, 1), ("mpi-dynamic", 3, 1),
            ("hybrid-static", 2, 2), ("hybrid-dynamic", 3, 2), ("hybrid-adaptive", 3, 2)]
ZOOM_POINT = (972.0, 546.0)     # in 1920x1080 picture coordinates; inside the smallest reflection
ZOOM_LEVELS = 5                 # level k shows 1920 / 2^k picture pixels on 3840 rendered ones
ARC_FRAMES = 300
LOW = {"creationflags": 0x00004000} if os.name == "nt" and os.environ.get("HELIOS_SHOTS_LOW") else {}


def zoom_window(level):
    """Virtual picture size and window of one zoom level. All levels share one fixed point."""
    scale, width = 2 ** (level + 1), W / 2 ** level
    x0, y0 = (round(p * (1 - width / W) * scale) for p in ZOOM_POINT)
    return W * scale, H * scale, x0, y0


def arc_camera(i, n=ARC_FRAMES):
    """Orbit just outside the ring, sinking slightly and easing to rest."""
    s = 1 - (1 - i / (n - 1)) ** 1.5
    a = math.radians(-34 + 46 * s)
    r = 4.05 - 0.45 * s
    return (r * math.sin(a), 0.62 - 0.24 * s, r * math.cos(a) - 0.2), (0.05, 0.02 + 0.28 * s, -0.25), 38


def run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **LOW)
    if p.returncode:
        sys.exit(f"failed: {' '.join(map(str, cmd))}\n{p.stderr}")
    return p.stdout


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def helios(exe, out, scene, spp, backend, threads, ranks=0):
    if not out.exists():
        part = out.with_suffix(".part")
        prefix = ["mpiexec", "-n", ranks] if ranks else []
        run(prefix + [exe, "render", "--backend", backend, "--threads", threads, "--scene", scene, "--width", W,
                      "--height", H, "--spp", spp, "--max-depth", 8, "--seed", 42, "--output", part])
        part.replace(out)
        print(out.name, flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--helios", type=Path, required=True)
    ap.add_argument("--helios-mpi", type=Path)
    ap.add_argument("--only", nargs="*", default=["match", "ladder", "zoom", "backends", "arc"])
    a = ap.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)
    mpi = a.helios_mpi or a.helios
    if "match" in a.only:
        d = a.work / "match"; d.mkdir(exist_ok=True)
        for scene in ("reflective", "showcase"):
            helios(a.helios, d / f"{scene}-cli.ppm", scene, 2, "openmp", 8)
            run([a.views, "--scene", scene, "--spp", 2, "--out", d / f"{scene}-views.ppm"])
            if sha(d / f"{scene}-cli.ppm") != sha(d / f"{scene}-views.ppm"):
                sys.exit(f"{scene}: the presentation camera does not reproduce the renderer's own output")
        print("presentation camera matches the renderer byte for byte")
    if "ladder" in a.only:
        d = a.work / "ladder"; d.mkdir(exist_ok=True)
        for spp in SPP:
            helios(a.helios, d / f"{spp:04d}.ppm", "reflective", spp, "openmp", 8)
    if "zoom" in a.only:
        d = a.work / "zoom"; d.mkdir(exist_ok=True)
        for k in range(ZOOM_LEVELS):
            vw, vh, x, y = zoom_window(k)
            print(run([a.views, "--virtual", f"{vw}x{vh}", "--window", f"{x},{y},3840,2160", "--spp", 64,
                       "--out", d / f"level{k}.ppm"]), end="", flush=True)
    if "backends" in a.only:
        d = a.work / "backends"; d.mkdir(exist_ok=True)
        for name, ranks, threads in BACKENDS:
            helios(mpi if ranks else a.helios, d / f"{name}.ppm", "showcase", 64, name, threads, ranks)
        digests = {name: sha(d / f"{name}.ppm") for name, _, _ in BACKENDS}
        (d / "sha256.json").write_text(json.dumps(digests, indent=2) + "\n")
        if len(set(digests.values())) != 1:
            sys.exit(f"backend outputs differ: {digests}")
        print("seven outputs, one digest", next(iter(digests.values())))
    if "arc" in a.only:
        d = a.work / "arc"; d.mkdir(exist_ok=True)
        order = [i for step in (0, 1) for i in range(step, ARC_FRAMES, 2)]
        lines = []
        for i in order:
            eye, at, fov = arc_camera(i)
            v = lambda p: ",".join(f"{c:.6f}" for c in p)
            lines.append(f"--spp 32 --seed {1000 + i} --from {v(eye)} --at {v(at)} --fov {fov} --out {(d / f'{i:04d}.ppm').as_posix()}")
        (d / "shots.txt").write_text("\n".join(lines) + "\n")
        run([a.views, "--list", d / "shots.txt"])


if __name__ == "__main__":
    main()
