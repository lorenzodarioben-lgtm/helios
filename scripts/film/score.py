"""Compose the soundtrack of the film from the same timeline and the same recorded tile times as its pictures.

  python scripts/film/score.py --out score.wav

Every sound is synthesised here with numpy: struck glass (a few decaying partials), soft sustained tones, filtered noise
and one small room. No samples, no presets, no outside material. What the listener hears in the race is data: each pulse is
a tile whose recorded end falls at that moment, worker 1 on the left and worker 2 on the right.
"""
import argparse
import json
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SR = 48000
TL = json.loads((HERE / "timeline.json").read_text())
STORY = json.loads((ROOT / "docs/media/story.json").read_text(encoding="utf-8"))
RUNS = json.loads((ROOT / "assets/observatory/data/scheduler.json").read_text(encoding="utf-8"))["policies"]
N = int(TL["duration"] * SR)
RNG = np.random.default_rng(315)
D, E, FS, A, B = 146.832, 164.814, 184.997, 220.0, 246.942  # third octave, D major


class Mix:
    def __init__(self):
        self.dry, self.wet = np.zeros((N, 2)), np.zeros((N, 2))

    def add(self, t, mono, pan=0.0, gain=1.0, wet=0.3):
        i = int(t * SR)
        if i >= N or i < 0:
            return
        mono = mono[: N - i]
        a = (pan + 1) * np.pi / 4
        st = np.column_stack([mono * np.cos(a), mono * np.sin(a)]) * gain
        self.dry[i:i + len(mono)] += st * (1 - wet)
        self.wet[i:i + len(mono)] += st * wet


def times(d):
    return np.arange(int(d * SR)) / SR


def fade(x, a=0.01, r=0.05):
    i, o = max(1, int(a * SR)), max(1, int(r * SR))
    env = np.ones(len(x))
    env[:i] = np.sin(np.linspace(0, np.pi / 2, i)) ** 2
    env[-o:] *= np.cos(np.linspace(0, np.pi / 2, o)) ** 2
    return x * env


def glass(f, d=2.4, bright=1.0):
    t = times(d)
    x = sum(g * np.exp(-t * k / d) * np.sin(2 * np.pi * f * r * t + p) for r, g, k, p in
            ((1, 1, 5, 0), (1.003, 0.5, 5.5, 1), (2.32, 0.32 * bright, 9, 0.4), (4.25, 0.14 * bright, 16, 2), (6.63, 0.05 * bright, 30, 1)) if f * r < 15000)
    return fade(x, 0.003, 0.2) * 0.5


def tick(f, d=0.12):
    t = times(d)
    return fade((np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 42), 0.0015, 0.02) * 0.5


def tone(f, d, a=0.8, r=1.2, bend=None):
    """A soft sustained tone: slightly detuned pairs with a few quiet harmonics. bend is a frequency factor over time."""
    t = times(d)
    k = np.ones(len(t)) if bend is None else np.interp(np.linspace(0, 1, len(t)), np.linspace(0, 1, len(bend)), bend)
    ph = 2 * np.pi * np.cumsum(f * k) / SR
    x = sum(g * np.sin(h * ph * c + h) for h, g in ((1, 1), (2, 0.22), (3, 0.07)) for c in (0.9985, 1.0015))
    return fade(x * (1 + 0.08 * np.sin(2 * np.pi * 0.23 * t)), a, r) * 0.3


def noise(d, lo, hi):
    x = sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), RNG.standard_normal(int(d * SR)))
    return x / (np.abs(x).max() + 1e-9)


def room(x, seconds=2.6):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = []
    for c in range(2):
        h = RNG.standard_normal(n) * np.exp(-t * 6.9 / seconds)
        bright, dark = sosfilt(butter(1, 5200, fs=SR, output="sos"), h), sosfilt(butter(2, 1100, fs=SR, output="sos"), h)
        h = bright * np.exp(-t * 3) + dark * 1.4
        h[: int(0.012 * SR)] = 0
        out.append(fftconvolve(x[:, c], h / np.sqrt((h ** 2).sum()))[:N])
    return np.column_stack(out)


def pulses(m, policy, film_time, lo, hi, notes, pan, gain):
    """One pulse per finished tile, thinned so that no two pulses of a worker are closer than 45 ms."""
    last = {}
    for x in sorted(RUNS[policy]["tiles"], key=lambda q: q["e"]):
        if not lo < x["e"] <= hi:
            continue
        t = film_time(x["e"])
        if t - last.get(x["w"], -1) < 0.045:
            continue
        last[x["w"]] = t
        cost = np.clip((x["e"] - x["s"]) / 0.08, 0, 1)
        m.add(t, tick(notes[x["w"]] * (1 + 0.004 * RNG.standard_normal()), 0.1 + 0.1 * cost), pan[x["w"]], 1.6 * gain * (0.55 + 0.45 * cost), 0.22)


def compose():
    m, S = Mix(), TL["scenes"]
    # 1  the reflection opens: air falls in pitch as the view widens, then the title
    for i, (lo, hi) in enumerate(((900, 2600), (420, 1200), (180, 520))):
        d = 3.2
        x = fade(noise(d, lo, hi), 1.3, 1.6)
        m.add(0.1 + i * 1.0, x, (-0.3, 0.3, 0)[i], 0.05, 0.5)
    m.add(0.2, tone(D / 2, 6.2, 2.6, 1.4), 0, 0.42, 0.25)
    m.add(1.4, tone(A / 2, 5.0, 2.2, 1.4), -0.2, 0.26, 0.3)
    m.add(3.0, tone(E * 2, 3.4, 1.2, 1.4), 0.3, 0.07, 0.5)
    for t, f, p in ((3.72, D * 4, -0.15), (3.98, A * 4, 0.2), (4.5, E * 8, 0.05)):
        m.add(t, glass(f, 3.2), p, 0.17, 0.45)
    # 2  light: the noise falls with the square root of the samples, and a chord is left standing
    L = TL["light"]
    scale = [D, E, FS, A, B, D * 2, E * 2, FS * 2, A * 2]
    for k in range(9):
        t = L["first"] + k * L["step"]
        d = L["step"] + 0.12 if k < 8 else 1.2
        m.add(t - 0.05, fade(noise(d, 500, 7000), 0.06, 0.12), 0, 0.085 / np.sqrt(2 ** k) + 0.0, 0.12)
        m.add(t, glass(scale[k] * 2, 1.8, 0.7), -0.35 + 0.0875 * k, 0.13, 0.35)
        m.add(t, tone(scale[k], S["light"][1] - t + 0.7, 0.5, 0.9), 0.3 - 0.075 * k, 0.04 + 0.004 * k, 0.35)
    m.add(6.3, tone(D / 2, 6.8, 0.8, 1.0), 0, 0.3, 0.2)
    # 3  the work: tiles land, then their costs sound from the dearest outwards
    T = S["work"][0]
    for i in range(26):
        m.add(T + i * 0.028, tick(D * 8 * (1 + 0.02 * RNG.standard_normal())), RNG.uniform(-0.6, 0.6), 0.05, 0.3)
    m.add(T + 0.75, tone(A / 2, 5.4, 0.9, 1.2), 0, 0.26, 0.2)
    m.add(T + 1.3, glass(A * 2, 2.0), -0.3, 0.12, 0.4)
    m.add(T + 2.3, glass(FS * 2, 2.4), -0.3, 0.13, 0.4)
    for i in range(18):
        m.add(T + 2.2 + i * 0.06, tick(A * 2 * 2 ** (i / 12)), 0.1 + 0.5 * np.sin(i), 0.05, 0.3)
    m.add(T + 4.25, fade(noise(0.8, 300, 1400), 0.35, 0.4), 0.1, 0.05, 0.4)
    for t in (4.95, 5.2, 5.45, 5.7, 5.9):
        m.add(T + t, tick(D * 8, 0.05), -0.2, 0.05, 0.2)
    # 4  the race: recorded tile ends, worker 1 left and worker 2 right
    R, freeze, stop, end = TL["race"], STORY["moments"][1]["t"], STORY["moments"][0]["t"], STORY["runs"]["static"]["last_tile_end"]
    solo = lambda e: R["solo"]["start"] + e / R["solo"]["rate"]
    both = lambda e: R["together"]["start"] + e / R["together"]["rate"]
    t1 = both(freeze)
    t2 = t1 + R["freeze"]
    rest = lambda e: t2 + (e - freeze) / R["resume_rate"]
    t3 = rest(end)
    m.add(S["race"][0], glass(D * 2, 2.2), 0, 0.15, 0.4)
    m.add(R["solo"]["start"], tone(D, solo(stop) - R["solo"]["start"], 0.3, 0.04), -0.75, 0.11, 0.12)   # worker 1 stops dead
    m.add(R["solo"]["start"], tone(D / 2, R["reset"] - R["solo"]["start"] + 0.3, 0.3, 0.5), 0.6, 0.2, 0.15)  # worker 2 goes on
    pulses(m, "static", solo, 0, stop, {1: A * 4, 2: D * 4}, {1: -0.8, 2: 0.8}, 0.24)
    m.add(solo(stop) + 0.05, glass(E * 2, 2.0, 0.5), -0.6, 0.10, 0.45)
    m.add(R["together"]["start"] - 0.75, fade(noise(0.8, 250, 1500), 0.6, 0.12), 0, 0.06, 0.4)
    for policy, notes, c, g in (("static", (D * 4, A * 2), -0.7, 0.2), ("dynamic", (E * 4, B * 2), 0.0, 0.14), ("adaptive", (FS * 4, D * 4), 0.7, 0.14)):
        pulses(m, policy, both, 0, freeze - 0.006, {1: notes[0], 2: notes[1]}, {1: c - 0.15, 2: c + 0.15}, g)
    for f, g in ((D / 2, 0.3), (A / 2, 0.16), (E, 0.07)):
        m.add(R["together"]["start"], tone(f, t1 - R["together"]["start"], 1.4, 0.05), 0, g, 0.12)          # everything stops with the clock
    m.add(t2, tone(D / 2, t3 - t2, 0.4, 0.3), -0.5, 0.2, 0.15)
    pulses(m, "static", rest, freeze, end - 0.001, {1: D * 4, 2: A * 2}, {1: -0.8, 2: -0.45}, 0.26)
    m.add(t3, glass(D * 8, 4.5), 0, 0.30, 0.5)                                                               # the last tile
    m.add(t3, glass(D * 4, 4.5, 0.4), 0, 0.12, 0.5)
    # 5  seven voices slide into one
    T = S["seven"][0]
    spread = (-3.1, 2.4, -1.7, 3.3, 1.2, -2.6, 0.7)
    for i, s in enumerate(spread):
        f = D * (1, 2, 1, 1.5, 2, 0.5, 1)[i]
        bend = [2 ** (s / 12), 2 ** (s / 14), 2 ** (s / 40), 1.0, 1.0, 1.0, 1.0]
        m.add(T + 0.1 + i * 0.13, tone(f, 6.7 - i * 0.13, 0.7, 0.9, bend), (-0.9 + 0.3 * i) if i != 5 else 0.0, 0.09 if i != 5 else 0.2, 0.3)
        m.add(T + 0.75 + i * 0.13, glass(A * 2 * 2 ** (s / 40), 0.9, 0.6), -0.9 + 0.3 * i, 0.06, 0.35)
    for f, p in ((D * 4, -0.2), (A * 4, 0.2), (D * 8, 0)):
        m.add(T + 3.35, glass(f, 3.4), p, 0.13, 0.5)
    # 6  two tones held for exactly the measured seconds
    at, q = TL["scale"]["start"], STORY["scaling"]
    m.add(at, tone(D, q["sequential_s"], 0.05, 0.05), -0.55, 0.24, 0.15)
    m.add(at, tone(A * 2, q["openmp8_s"], 0.03, 0.03), 0.55, 0.15, 0.15)
    m.add(at, tone(D / 2, 6.2, 0.4, 1.6), 0, 0.18, 0.15)
    m.add(at + q["openmp8_s"], glass(A * 4, 2.6), 0.5, 0.20, 0.45)
    m.add(at + q["sequential_s"], glass(D * 4, 2.8), -0.4, 0.20, 0.45)
    m.add(at + q["sequential_s"] + 0.25, glass(FS * 4, 2.8), 0.1, 0.13, 0.45)
    # 7  the liquid cursor, 8  home
    T = S["observatory"][0]
    for d, f, p in ((0.35, 520, 0.7), (0.75, 640, 0.3), (1.25, 760, 0.0), (1.85, 900, -0.1)):
        t = times(0.32)
        m.add(T + d, fade(np.sin(2 * np.pi * np.cumsum(f * (1 + 0.9 * (t / 0.32) ** 2)) / SR) * np.exp(-t * 11), 0.012, 0.08), p, 0.10, 0.5)
    m.add(T - 0.2, tone(A / 2, 3.6, 1.0, 1.4), 0, 0.22, 0.25)
    T = S["close"][0]
    for f, t, g, p in ((D / 2, 0, 0.42, 0), (A / 2, 0.15, 0.24, -0.25), (D, 0.3, 0.16, 0.25), (FS, 0.6, 0.12, -0.4), (A, 1.0, 0.10, 0.4), (E * 2, 1.6, 0.06, -0.1)):
        m.add(T + t, tone(f, 7.6 - t, 1.0, 3.6), p, g, 0.35)
    for t, f, p in ((2.9, A * 2, -0.3), (3.12, D * 4, 0.0), (3.34, FS * 4, 0.3), (3.9, A * 4, -0.1), (5.0, D * 8, 0.1)):
        m.add(T + t, glass(f, 3.0), p, 0.15, 0.5)
    x = m.dry + 0.9 * room(m.wet)
    x = sosfilt(butter(2, 28, "highpass", fs=SR, output="sos"), x, axis=0)
    x -= 0.55 * sosfilt(butter(1, 130, fs=SR, output="sos"), x, axis=0)  # leave the low end to the picture's weight, not the speakers
    # one gentle ride over the scenes, in decibels, so that none of them is louder than its picture
    ride = {"reflection": -3, "light": -1, "work": 0.5, "race": 2.5, "seven": -2, "scale": 1.5, "observatory": 1, "close": -4.5}
    mid = [(S[k][0] + S[k][1]) / 2 for k in ride]
    x *= (10 ** (np.interp(np.arange(N) / SR, mid, list(ride.values())) / 20))[:, None]
    x[-int(0.9 * SR):] *= (np.cos(np.linspace(0, np.pi / 2, int(0.9 * SR))) ** 2)[:, None]
    x = np.tanh(x / np.abs(x).max() * 1.35) / np.tanh(1.35)
    return x * 10 ** (-1.6 / 20), {"solo_stop": solo(stop), "freeze": t1, "resume": t2, "last": t3}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    x, marks = compose()
    dither = (RNG.random(x.shape) - RNG.random(x.shape)) / 32768
    with wave.open(str(a.out), "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((np.clip(x + dither, -1, 1) * 32767).astype("<i2").tobytes())
    print({k: round(v, 3) for k, v in marks.items()}, "peak", round(20 * np.log10(np.abs(x).max()), 2), "dBFS")
    for name, (s, e) in TL["scenes"].items():
        seg = x[int(s * SR):int(e * SR)]
        print(f"{name:12s} rms {20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9):6.1f} dB   L-R {20 * np.log10(np.sqrt((seg[:, 0] ** 2).mean()) / np.sqrt((seg[:, 1] ** 2).mean())):+.1f} dB")
    q = x[int((marks["freeze"] + 1.2) * SR):int((marks["resume"] - 0.05) * SR)]
    print(f"during the freeze: rms {20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-9):.1f} dB")


if __name__ == "__main__":
    main()
