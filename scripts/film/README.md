# The film and the README pictures

[The Last Tile](https://lorenzodarioben-lgtm.github.io/helios/film/) is a program. Its frames are drawn one by one, from the recorded runs, from pictures rendered by the engine and from the real Observatory. Nothing is captured in real time, and there is no project file to lose.

| File | Purpose |
|---|---|
| `timeline.json` | When each scene starts, how fast the recorded clocks run |
| `story.py` | Works out the counts and moments, and writes `docs/media/story.json` |
| `views.cpp` | A camera for presentation renders, linked with the unchanged `src/core.cpp`: other viewpoints, and windows into a larger virtual picture |
| `shots.py` | Renders the footage. It first checks that `views.cpp` reproduces the command line renderer to the byte |
| `pictures.py` | PPM to PNG, the grade, and the denoising of the closing move |
| `interface.mjs` | Films two gestures in the real Observatory on a controlled clock |
| `film.html`, `film.js` | The film: `renderAt(t)` draws the frame for any second |
| `capture.mjs`, `stage.mjs` | Draw every frame into one near-lossless file per scene |
| `score.py` | Composes the sound from the same timeline and the same tile times |
| `build.py` | Joins picture and sound, and cuts the poster and the trailer |
| `stills.py` | The gallery pictures of the README and the Observatory |

## Rebuild it

You need the build of the engine with OpenMP and MPI, Node.js 20 or later, ffmpeg with x264, and Python with `numpy`, `scipy`, `pillow` and `opencv-python-headless`. Some lettering uses Bahnschrift and Segoe UI, which come with Windows. The renders take one to three hours on a laptop, and the frames another hour. Every step resumes or can be repeated on its own.

```sh
npm ci --prefix checks && npx --prefix checks playwright install chromium
python scripts/film/story.py --write
g++ -std=c++20 -O3 -DNDEBUG -I include src/core.cpp scripts/film/views.cpp -o work/views
python scripts/film/shots.py --work work/shots --views work/views --helios build/helios --helios-mpi build/helios
python scripts/film/pictures.py --shots work/shots --out work/pictures
python scripts/observatory/serve.py --port 8420 --no-browser &
node scripts/film/interface.mjs --out work/pictures/ui
node scripts/film/capture.mjs --shots work/pictures --out work/scenes
python scripts/film/score.py --out work/score.wav
python scripts/film/build.py --scenes work/scenes --score work/score.wav
```

To look at a single moment, add `--still 30.6` to `capture.mjs`.

The banner, the race and the other README pictures come from the same drawing code:

```sh
node scripts/readme/art.mjs --out work/art
python scripts/readme/pack.py --frames work/art
```

## What is measured and what is staged

The [film page](https://lorenzodarioben-lgtm.github.io/helios/film/#transcript) lists it scene by scene. In short: tile times, counts and clocks are recordings, and the seven strips come from seven real outputs without any grading. The other pictures were rendered for the film and never timed. None of this material is evidence for a performance claim. The evidence is in [`results/`](../../results).
