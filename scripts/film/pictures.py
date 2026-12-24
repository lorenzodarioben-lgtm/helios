"""Turn the rendered PPM files into the pictures the film page loads.

  python scripts/film/pictures.py --shots DIR --out DIR [--only ladder zoom backends closing]

ladder, zoom and closing get one mild, fixed grade (contrast and saturation), the same for every frame. closing is also
denoised over time: neighbouring frames are aligned with optical flow and averaged where they agree. The seven backend
files are converted without any change, because that shot is about their pixels.
"""
import argparse
import functools
import json
import shutil
from pathlib import Path

import cv2
import numpy as np

CONTRAST, SATURATION, PIVOT = 1.13, 1.16, 0.56


def grade(bgr):
    x = bgr.astype(np.float32) / 255
    x = PIVOT + (x - PIVOT) * CONTRAST
    luma = x @ np.array([0.0722, 0.7152, 0.2126], np.float32)
    x = luma[..., None] + (x - luma[..., None]) * SATURATION
    noise = np.random.default_rng(1).random(x.shape[:2], np.float32)[..., None] - 0.5  # dither, so skies do not band
    return np.clip(x * 255 + noise + 0.5, 0, 255).astype(np.uint8)


def write(path, img):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(path), img, [cv2.IMWRITE_PNG_COMPRESSION, 1]):
        raise SystemExit(f"could not write {path}")


@functools.lru_cache(maxsize=6)
def frame(path):
    im = cv2.imread(str(path))
    half = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    return im.astype(np.float32), cv2.GaussianBlur(half, (0, 0), 1.0)


def temporal(files, i, reach=2):
    """Average frame i with its neighbours after aligning them; a neighbour counts only where it agrees."""
    ref, g0 = frame(files[i])
    guide = cv2.GaussianBlur(ref, (0, 0), 1.4)
    acc, weight = ref.copy(), np.ones(ref.shape[:2], np.float32)
    ys, xs = np.mgrid[0:ref.shape[0], 0:ref.shape[1]].astype(np.float32)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    for j in range(max(0, i - reach), min(len(files), i + reach + 1)):
        if j == i:
            continue
        im, g1 = frame(files[j])
        flow = 2 * cv2.resize(dis.calc(g0, g1, None), (ref.shape[1], ref.shape[0]), interpolation=cv2.INTER_LINEAR)
        moved = cv2.remap(im, xs + flow[..., 0], ys + flow[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        diff = np.abs(cv2.GaussianBlur(moved, (0, 0), 1.4) - guide).max(axis=2)
        w = np.exp(-(diff / 9.0) ** 2)
        acc += moved * w[..., None]
        weight += w
    return cv2.bilateralFilter(np.clip(acc / weight[..., None], 0, 255), 5, 7, 2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shots", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", nargs="*", default=["ladder", "zoom", "backends", "closing"])
    a = ap.parse_args()
    for name in ("ladder", "zoom"):
        if name in a.only:
            for f in sorted((a.shots / name).glob("*.ppm")):
                out = a.out / name / f"{f.stem}.png"
                if not out.exists():
                    write(out, grade(cv2.imread(str(f))))
    if "backends" in a.only:
        for f in sorted((a.shots / "backends").glob("*.ppm")):
            out = a.out / "backends" / f"{f.stem}.png"
            src = cv2.imread(str(f))
            write(out, src)
            if not np.array_equal(cv2.imread(str(out)), src):
                raise SystemExit(f"{out} is not the picture in {f}")
        digests = json.loads((a.shots / "backends/sha256.json").read_text())
        assert len(digests) == 7 and len(set(digests.values())) == 1, "backend files differ"
        shutil.copy(a.shots / "backends/sha256.json", a.out / "backends/sha256.json")
    if "closing" in a.only:
        files = sorted((a.shots / "arc").glob("[0-9]*.ppm"))
        for i, f in enumerate(files):
            out = a.out / "closing" / f"{i:04d}.png"
            if not out.exists():
                write(out, grade(temporal(files, i)))


if __name__ == "__main__":
    main()
