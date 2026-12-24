"""Join the drawn scenes and the soundtrack into the film, and cut the poster and the README trailer from it.

  python scripts/film/build.py --scenes DIR --score score.wav [--ffmpeg PATH]

Writes film/helios-the-last-tile.mp4, film/poster.webp, film/poster.jpg and docs/media/trailer.webp.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TL = json.loads((HERE / "timeline.json").read_text())
POSTER = 30.6                       # the freeze at 2.31 seconds
# (start, end, speed) in film seconds: out of the reflection, the race up to its freeze, the seven files closing
CUTS = [(0.9, 5.5, 1.75), (26.3, 30.6, 1.35), (36.0, 39.8, 1.45)]
TRAILER_FPS, TRAILER_SIZE, CROSS = 18, (960, 540), 5


def frames(ffmpeg, movie, start, seconds):
    raw = subprocess.run([ffmpeg, "-v", "error", "-ss", str(start), "-t", str(seconds), "-i", str(movie), "-vf",
                          f"scale={TRAILER_SIZE[0]}:{TRAILER_SIZE[1]}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, TRAILER_SIZE[1], TRAILER_SIZE[0], 3)


def trailer(ffmpeg, movie, out):
    reel = []
    for a, b, speed in CUTS:
        clip = frames(ffmpeg, movie, a, b - a)
        take = clip[np.minimum((np.arange(0, (b - a) / speed, 1 / TRAILER_FPS) * speed * TL["fps"]).astype(int), len(clip) - 1)].astype(np.float32)
        for k in range(CROSS if reel else 0):  # short dissolve into the next cut
            w = (k + 1) / (CROSS + 1)
            reel[-CROSS + k] = reel[-CROSS + k] * (1 - w) + take[k] * w
        reel += list(take[CROSS if len(reel) else 0:])
    head = [x.copy() for x in reel[:CROSS]]
    for k in range(CROSS):  # and from the end back into the beginning, so the loop has no jump
        w = (k + 1) / (CROSS + 1)
        reel[-CROSS + k] = reel[-CROSS + k] * (1 - w) + head[k] * w
    reel = reel[CROSS:]
    pics = [Image.fromarray(np.clip(x + 0.5, 0, 255).astype(np.uint8)) for x in reel]
    pics[0].save(out, save_all=True, append_images=pics[1:], duration=round(1000 / TRAILER_FPS), loop=0, quality=74, method=6)
    print(f"{out.name}: {len(pics)} frames, {len(pics) / TRAILER_FPS:.1f} s, {out.stat().st_size / 1e6:.2f} MB")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", type=Path, required=True)
    ap.add_argument("--score", type=Path, required=True)
    ap.add_argument("--ffmpeg", default="ffmpeg")
    ap.add_argument("--crf", default="19")
    a = ap.parse_args()
    (ROOT / "film").mkdir(exist_ok=True)
    movie = ROOT / "film/helios-the-last-tile.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        names = Path(tmp) / "scenes.txt"
        names.write_text("".join(f"file '{(a.scenes / f'{s}.mkv').resolve().as_posix()}'\n" for s in TL["scenes"]))
        subprocess.run([a.ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(names), "-i", str(a.score),
                        "-map", "0:v", "-map", "1:a", "-r", str(TL["fps"]), "-fps_mode", "cfr", "-t", str(TL["duration"]),
                        "-c:v", "libx264", "-preset", "slow", "-crf", a.crf, "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p", "-g", "120",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-map_metadata", "-1",
                        "-metadata", "title=HELIOS / The Last Tile", "-metadata", "artist=Lorenzo Dario Ben", "-movflags", "+faststart", str(movie)], check=True)
    print(f"{movie.name}: {movie.stat().st_size / 1e6:.2f} MB")
    png = subprocess.run([a.ffmpeg, "-v", "error", "-ss", str(POSTER), "-i", str(movie), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    poster = Image.frombytes("RGB", (TL["width"], TL["height"]), png)
    poster.save(ROOT / "film/poster.webp", quality=90, method=6)
    poster.save(ROOT / "film/poster.jpg", quality=88, optimize=True, progressive=True)
    trailer(a.ffmpeg, movie, ROOT / "docs/media/trailer.webp")


if __name__ == "__main__":
    main()
