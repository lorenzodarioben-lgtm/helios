<h1 align="center">
  <a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/">
    <picture>
      <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="docs/media/banner-phone-night.webp">
      <source media="(max-width: 600px)" srcset="docs/media/banner-phone.webp">
      <source media="(prefers-color-scheme: dark) and (prefers-reduced-motion: reduce)" srcset="docs/media/banner-night-still.webp">
      <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/banner-still.webp">
      <source media="(prefers-color-scheme: dark)" srcset="docs/media/banner-night.webp">
      <img src="docs/media/banner.webp" width="100%" alt="HELIOS. One image. Seven ways to render it. A ring of glass and metal spheres, arriving tile by tile in the order a recorded run finished them. Opens the Observatory.">
    </picture>
  </a>
</h1>

<p align="center">
  <a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler?policy=compare&t=2.31"><img src="docs/media/button-replay.webp" width="37%" alt="Replay the race, stopped at 2.31 seconds"></a>
  <a href="https://lorenzodarioben-lgtm.github.io/helios/film/"><img src="docs/media/button-film.webp" width="25.5%" alt="Watch the film, one minute with sound"></a>
  <a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/"><img src="docs/media/button-observatory.webp" width="33%" alt="Open the Observatory in your browser"></a>
</p>

<p align="center"><sub>
  <a href="#build-and-run">Build it</a> &nbsp;·&nbsp;
  <a href="docs/BENCHMARKING.md">Method</a> &nbsp;·&nbsp;
  <a href="report/Helios_Submitted_Report.pdf">Submitted report (PDF)</a> &nbsp;·&nbsp;
  <a href="https://youtu.be/HrEtUrKpa7U">Walkthrough video (15 min)</a>
</sub></p>

<p align="center">
  <a href="https://github.com/lorenzodarioben-lgtm/helios/actions/workflows/ci.yml"><img src="https://github.com/lorenzodarioben-lgtm/helios/actions/workflows/ci.yml/badge.svg?branch=main" alt="Status of the checks workflow on the main branch"></a>
</p>

<p align="center"><sub>The banner arrives in the order a recorded run finished its tiles. In GitHub's dark theme, each tile is as bright as the time it took.</sub></p>

Helios is a path tracer written in C++20. It can share the work of one picture in seven ways, from a single thread to MPI processes that each run several OpenMP threads. The way changes how long you wait. It never changes a pixel.

I built it as the final project for SIT315 Concurrent Programming at Deakin University.

## Which tile took the longest?

<p><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#workload"><img src="docs/media/guess.webp" width="100%" alt="The rendered scene under a grid, with three marked tiles. A is on the bright lamp, B on the matte red sphere, C on the edge of the glass sphere."></a></p>

The picture is cut into 144 tiles of the same size. One of these three needed more time than any other. Pick one.

<details>
<summary><b>A, the lamp</b></summary>
<br>

**6.2 milliseconds.** It is the brightest thing in the picture and one of the cheaper ones. This tile needed no more rays than a tile of empty sky.

</details>

<details>
<summary><b>B, the red sphere</b></summary>
<br>

**39.3 milliseconds.** Closer. A matte surface sends every ray on in a new direction and also looks back at the lamp, so this tile needed almost three times the rays of the sky.

</details>

<details>
<summary><b>C, the edge of the glass</b></summary>
<br>

**80.4 milliseconds, the slowest of all 144.** Rays bend through the glass and go on to hit whatever is behind it. The quickest tile, a corner of sky, took 2.4. That is 34 times less work for a tile of the same size.

</details>

Now try to split that picture fairly between two workers.

## 26 tiles left

The obvious plan is to give each worker 72 tiles.

<p><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler?policy=compare&t=2.31">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/media/race-phone.webp">
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/race-still.webp">
    <img src="docs/media/race.webp" width="100%" alt="Three recorded runs on one clock, stopped at 2.31 seconds. Fixed halves: 26 of 144 tiles left. One tile at a time: finished at 2.30 seconds. Shrinking batches: finished at 2.28 seconds. Opens the replay at this moment.">
  </picture>
</a></p>

The tiles are the same size but not the same work: sky takes about 2 milliseconds, glass up to 80. So the worker with the sky runs out after 0.89 seconds and then waits, while the other one needs 3.38. Handing out tiles one at a time finishes the same picture in 2.30.

> [!TIP]
> Each picture below opens the replay at that instant. Drag the clock back to zero and watch the left run fall behind.

<table>
  <tr>
    <td width="33%"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler?policy=compare&t=0.889"><img src="docs/media/moment-first.webp" width="100%" alt="0.889 seconds: worker 1 is out of work, worker 2 has 55 tiles to go."></a></td>
    <td width="33%"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler?policy=compare&t=2.31"><img src="docs/media/moment-left.webp" width="100%" alt="2.31 seconds: 26 tiles left, both other runs are done."></a></td>
    <td width="33%"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler?policy=compare&t=3.36"><img src="docs/media/moment-last.webp" width="100%" alt="3.36 seconds: the final tile, one worker still rendering."></a></td>
  </tr>
  <tr>
    <td align="center"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler?policy=compare&t=0.889">The first worker stops</a></td>
    <td align="center"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler?policy=compare&t=2.31">26 tiles left</a></td>
    <td align="center"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler?policy=compare&t=3.36">The final tile</a></td>
  </tr>
</table>

<sub>Three separate recorded runs, set on one clock.</sub>

<p align="center"><img src="docs/media/divider.svg" width="100%" alt=""></p>

## The film

<p><a href="https://lorenzodarioben-lgtm.github.io/helios/film/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="film/poster.webp">
    <img src="docs/media/trailer.webp" width="100%" alt="Trailer, silent: the view pulls out of a reflection inside a glass sphere, three recorded runs race until 26 tiles are left, and seven strips from seven backends join into one picture. Opens the film.">
  </picture>
</a></p>

**[The Last Tile](https://lorenzodarioben-lgtm.github.io/helios/film/)** tells this in one minute, with sound made from the same recordings: every pulse you hear in the race is a tile being finished. The page has a full transcript.

## One picture, nine doors

This is one render, cut into tiles. Each tile opens its room in the Observatory, where you can point at everything and nothing needs installing.

<p align="center"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#render"><img src="docs/media/door-render.webp" width="33.3%" align="top" alt="Render Lab: six scenes, from one sample per pixel upwards"></a><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#workload"><img src="docs/media/door-workload.webp" width="33.3%" align="top" alt="Workload Microscope: the cost of every tile"></a><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#scheduler"><img src="docs/media/door-scheduler.webp" width="33.3%" align="top" alt="Scheduler Lab: the race"></a><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#hardware"><img src="docs/media/door-hardware.webp" width="33.3%" align="top" alt="Hardware and Hybrid: processes and threads on four cores"></a><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#performance"><img src="docs/media/door-performance.webp" width="33.3%" align="top" alt="Performance Lab: speedup curves and the investigation"></a><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#correctness"><img src="docs/media/door-correctness.webp" width="33.3%" align="top" alt="Correctness: seven backends and one image"></a><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#stress"><img src="docs/media/door-stress.webp" width="33.3%" align="top" alt="Stress and Limits: the render that did not finish"></a><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#provenance"><img src="docs/media/door-provenance.webp" width="33.3%" align="top" alt="Provenance: where every number comes from"></a><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#defence"><img src="docs/media/door-defence.webp" width="33.3%" align="top" alt="Technical Q&amp;A: questions and answers"></a></p>

<p align="center"><sub>The digits are keys: press one anywhere in the Observatory to jump to that room.</sub></p>

## From a ray to a file

<p><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#workload">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/path-dark.svg">
    <img src="docs/media/path-light.svg" width="100%" alt="Illustration: a ray leaves a camera, passes through nested boxes, hits a sphere, bounces and samples a light. The result fills one tile of a grid, which one of two workers returns.">
  </picture>
</a></p>

1. The camera sends a ray through a pixel.
2. Its random numbers depend only on the seed, the pixel and the sample. No thread or process takes part in that choice.
3. A tree of boxes finds the nearest surface without testing every object.
4. The surface scatters, reflects or refracts the ray, and each matte hit also looks straight at the light.
5. 16 × 16 pixels make one tile.
6. A worker returns the tile as finished bytes, so no sum depends on who arrives first.

Every way of sharing the work calls the same `render_tile` function. Because of steps 2 and 6, "is it correct?" becomes a simple question: are the files identical?

| Backend | Who decides what a worker does next |
|---|---|
| `sequential` | Nobody. One thread, the reference for all the others |
| `openmp` | Threads share the tiles of one process |
| `mpi-static` | Every process gets a fixed range |
| `mpi-dynamic` | A coordinator hands out one tile at a time |
| `hybrid-static` | Fixed ranges, several threads inside each process |
| `hybrid-dynamic` | A coordinator, several threads inside each process |
| `hybrid-adaptive` | A coordinator that sizes each batch by the speed it measured, smaller towards the end |

All seven give the same image hash, and all 458 images of the final benchmarks were hashed again afterwards without a mismatch. [See the correctness wall](https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#correctness).

## Six scenes

Each picture opens in the Render Lab at full size.

<table>
  <tr>
    <td width="50%"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#render?scene=reflective"><img src="assets/observatory/media/gallery/reflective-960.webp" width="100%" alt="A ring of metal and glass spheres around a matte red, a glass and a metal sphere"></a><br><b>Reflective</b>: reflections inside reflections</td>
    <td width="50%"><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#render?scene=showcase"><img src="assets/observatory/media/gallery/showcase-960.webp" width="100%" alt="A matte, a glass and a metal sphere under a triangular light"></a><br><b>Showcase</b>: one sphere per material</td>
  </tr>
  <tr>
    <td><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#render?scene=imbalanced"><img src="assets/observatory/media/gallery/imbalanced-960.webp" width="100%" alt="The ring of spheres seen from the side, with a band of small blue spheres behind it"></a><br><b>Imbalanced</b>: the work sits in one place</td>
    <td><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#render?scene=bvh_stress"><img src="assets/observatory/media/gallery/bvh_stress-960.webp" width="100%" alt="Hundreds of blue and red spheres seen through a glass sphere"></a><br><b>BVH stress</b>: 900 small spheres</td>
  </tr>
  <tr>
    <td><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#render?scene=scheduler_stress"><img src="assets/observatory/media/gallery/scheduler_stress-960.webp" width="100%" alt="The ring of spheres with a dense patch of tiny spheres behind it"></a><br><b>Scheduler stress</b>: the densest one, 676 tiny spheres</td>
    <td><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#render?scene=uniform"><img src="assets/observatory/media/gallery/uniform-960.webp" width="100%" alt="Nine by five matte spheres in even rows"></a><br><b>Uniform</b>: 45 spheres, evenly spread</td>
  </tr>
</table>

## What I measured

One laptop: Intel Core i7-11370H with 4 cores and 8 threads, 16 GB, Windows 11, GCC 14.1, Microsoft MPI 10.1. Every condition had one warm-up and seven measured runs in random order. Values are medians.

<p><a href="https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#performance?view=speedup">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/clock-dark.svg">
    <img src="docs/media/clock-light.svg" width="100%" alt="Bars that fill in real time. One thread 3.93 seconds. Four processes with fixed ranges 2.02. Four threads on their own tiles 2.04. Four threads on the same tile 1.60. Eight threads on their own tiles 1.32.">
  </picture>
</a></p>

<p align="center"><sub>This chart runs in real time. Each bar takes as long to fill as that render took.</sub></p>

| Question | Answer |
|---|---|
| How much faster are eight threads? | **2.97×**: 1.323 s instead of 3.933 s ([curves](https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#performance?view=speedup)) |
| Best use of four threads? | One process with four threads inside each tile: 2.45×, 20.7% faster than four OpenMP threads on separate tiles |
| Does handing out tiles beat fixed ranges? | Yes, in every scene. On the natural ones by 27.5% to 31.8% |
| Does adaptive batching beat one tile at a time? | **Not consistently.** See below |
| What broke it? | A render of 1.89 billion samples was stopped at its 600-second limit. It did not finish, and it did not crash |

### Your turn: find the slowdown

Two processes with two threads each should have kept up with four plain threads. They were **43% slower**, in every single block. Where would you look first?

<details>
<summary><b>The messages between the processes</b></summary>
<br>

**Not here.** Sending took less than a millisecond, in a render of almost five seconds.

</details>

<details>
<summary><b>Threads that fight over one cache line</b></summary>
<br>

**A real problem, but not the big one.** This was my first suspect too. Counters of different threads sat next to each other, and the same program took 1.13 or about 1.5 seconds for the same tiles, depending on where the memory happened to land. Moving the counters apart made this setup 14% faster. Most of the time was still missing.

</details>

<details>
<summary><b>Memory allocation inside the renderer</b></summary>
<br>

**Yes.** Every search through the box tree asked the heap for a little stack, about 17 million times per image. A fixed array replaced it. With both fixes the setup became 53% faster, and even the renderer with one thread gained 45%. After that, the two layouts were level.

</details>

[Follow the investigation](https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#performance?view=case) with its measurements.

### Fewer messages, same time

Adaptive batching finished the race above with 73 assignments instead of 144, and kept the workers just as balanced. It gave no consistent gain in time. On one machine a message through shared memory costs next to nothing, so sending half as many saves next to nothing. It might pay off across a network, but I have not measured that.

These numbers describe one laptop with MPI over shared memory, not a cluster. The [report](report/Helios_Submitted_Report.pdf) has the statistics and the limits, and the [Workload Microscope](https://lorenzodarioben-lgtm.github.io/helios/assets/observatory/#workload) shows the cost of every tile.

<p align="center"><img src="docs/media/divider.svg" width="100%" alt=""></p>

## Build and run

You need a C++20 compiler. CMake 3.20, OpenMP, MPI and Python 3.11 are optional, and each adds something: OpenMP the threaded backends, MPI the distributed ones, Python the validators.

**Linux** (Ubuntu 24.04)

```sh
sudo apt-get install -y g++ cmake ninja-build python3 libopenmpi-dev openmpi-bin
git clone https://github.com/lorenzodarioben-lgtm/helios.git
cd helios
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build
./build/helios render --backend openmp --threads 4 --scene showcase --width 320 --height 180 --spp 16 --output first.ppm
```

**Windows** (PowerShell, with [MSYS2](https://www.msys2.org/) GCC on the `PATH`; the [Microsoft MPI](https://learn.microsoft.com/message-passing-interface/microsoft-mpi) runtime and `mpicxx` are optional)

```powershell
git clone https://github.com/lorenzodarioben-lgtm/helios.git
cd helios
./scripts/build.ps1 -Configuration release
./build-release/helios.exe render --backend openmp --threads 4 --scene showcase --width 320 --height 180 --spp 16 --output first.ppm
```

The command prints one line and writes a PPM picture, which GIMP, IrfanView or `python scripts/ppm_to_png.py first.ppm first.png` can open. The time is yours, the hash is not:

```text
Rendered 320x180 scene=showcase backend=openmp ranks=1 threads=4 time=… s hash=f4ed929905b57329 output=first.ppm
```

<details>
<summary><b>Test it</b></summary>
<br>

```sh
ctest --test-dir build --output-on-failure
```

This runs the unit tests, compares the images of 11 combinations of backend, processes and threads byte for byte, checks the box tree against brute force in all six scenes, and tries 12 invalid command lines. Without OpenMP or MPI it covers fewer backends. The [checks workflow](.github/workflows/ci.yml) fails if either is missing.

On Windows, after `build.ps1`:

```powershell
./build-release/helios_tests.exe
python scripts/validate_backends.py --exe ./build-release/helios.exe --mpi-exe ./build-release/helios_mpi.exe --openmp
```

[checks/README.md](checks/README.md) covers the other checks: the saved evidence, the links, the film and the Observatory in a browser.

</details>

<details>
<summary><b>Run it on several processes</b></summary>
<br>

```sh
mpiexec -n 3 ./build/helios render --backend hybrid-adaptive --threads 2 --scene showcase --width 800 --height 450 --spp 64 --max-depth 8 --seed 42 --output adaptive.ppm --trace-csv adaptive.csv
```

Rank 0 coordinates, so the dynamic and adaptive backends need at least two processes. Any backend prints `57881d257daf2474` for this picture. On Windows, use `./build-release/helios_mpi.exe`. If Open MPI refuses because the machine has fewer cores than processes, add `--oversubscribe`.

`helios --help` lists all options and scenes.

</details>

<details>
<summary><b>Open the Observatory without a network</b></summary>
<br>

Open `assets/observatory/index.html` in a browser. It needs no server and loads nothing from the internet. Its pages read the saved experiment files, and the liquid cursor that crosses them has [its own lab](labs/liquid-cursor/README.md).

</details>

## Find your way around

| Path | Contents |
|---|---|
| [`src/`](src/), [`include/`](include/) | The renderer (`core.cpp`), the command line, backends and MPI scheduler (`main.cpp`) |
| [`tests/`](tests/), [`checks/`](checks/README.md) | Tests of the engine, and checks of everything published around it |
| [`results/`](results/) | Records of the benchmark runs, with manifests |
| [`scripts/`](scripts/) | Build, validators, benchmark harness and analysis; the [film](scripts/film/README.md) and the pictures on this page |
| [`assets/observatory/`](assets/observatory/), [`film/`](film/) | The Observatory and the film page |
| [`report/`](report/), [`docs/`](docs/README.md) | The submitted report, architecture and investigation notes |

## Licence

Copyright © 2026 Lorenzo Dario Ben. All rights reserved. See [LICENSE](LICENSE).
