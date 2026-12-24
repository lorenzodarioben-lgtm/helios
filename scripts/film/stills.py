"""Small WebP versions of the six gallery renders, shared by the README and the Observatory.

  python scripts/film/stills.py        # needs Pillow; reads assets/showcase/gallery/*-hero.png, never changes them
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SCENES = ["reflective", "showcase", "bvh_stress", "uniform", "imbalanced", "scheduler_stress"]
OUT = ROOT / "assets/observatory/media/gallery"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for scene in SCENES:
        with Image.open(ROOT / f"assets/showcase/gallery/{scene}-hero.png") as im:
            for width, quality in ((960, 94), (1600, 93)):
                out = OUT / f"{scene}-{width}.webp"
                im.convert("RGB").resize((width, width * 9 // 16), Image.LANCZOS).save(out, quality=quality, method=6)
                print(out.relative_to(ROOT).as_posix(), out.stat().st_size)


if __name__ == "__main__":
    main()
