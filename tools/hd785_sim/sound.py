"""Звук ролика — синтез по расчётным оборотам и порядку вспышек (не запись настоящего двигателя): sound.py <sim> <shots.json> <звук.wav>
Каждая вспышка — импульс давления выпуска (затухающие собственные частоты блока и трубы), сила — по подаче топлива; плюс стартеры, турбины, вентилятор."""
import json
import sys
import wave

import numpy as np

SIM, SH, OUT = sys.argv[1:4]; SR = 44100; Z = dict(np.load(SIM + "/run.npz")); T = Z["t"]; F = np.sort(np.load(SIM + "/kin.npz")["fire"] % 720); shots = json.load(open(SH)); rng = np.random.default_rng(7); I = lambda k, t: np.interp(t, T, Z[k])
OFF = {float(f): (.86 if n % 2 else 1.0) for n, f in enumerate(F)}                 # ряды чуть различаются — так слышен чередующийся ритм V-образного двигателя


def pulse(freqs, tau, n):
    t = np.arange(n) / SR; return sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t / u) for (f, a, p), u in zip(freqs, tau))


KB = pulse([(46, 1.0, .3), (92, .55, 1.1), (171, .30, .4), (640, .10, 0), (1480, .055, .6), (2750, .03, .2)], [.050, .034, .022, .010, .006, .004], int(.22 * SR)); KB[:40] *= np.linspace(0, 1, 40)


def engine(t0, dur, vol=1.0):
    n = int(dur * SR); t = t0 + np.arange(n) / SR; th, rpm, st = I("theta_deg", t), I("rpm", t), I("starter", t); y = np.zeros(n + len(KB)); fu = np.interp(t, T, np.maximum(Z["fuel_mg"], 0)); lit = th >= 744
    for f in F:
        k = np.floor((th - f) / 720); w = np.nonzero(np.diff(k) > 0)[0]
        for i in w:
            c = .20 + (.75 + .25 * min(fu[i] / 60, 2)) * bool(lit[i]); y[i:i + len(KB)] += KB * c * OFF[float(f)] * rng.uniform(.9, 1.1)
    y = y[:n]; nz = rng.normal(size=n); sp = np.fft.rfft(nz); fr = np.fft.rfftfreq(n, 1 / SR); band = lambda a, b: np.fft.irfft(sp * np.exp(-(((fr - (a + b) / 2) / ((b - a) / 2 + 1)) ** 4)), n); r = np.clip(rpm / 2250, 0, 1.1)
    y += band(150, 1400) / 6 * r ** 1.6 * 1.6 + np.sin(2 * np.pi * np.cumsum(rpm / 60 * 45) / SR) * .05 * r                                   # поток вентилятора и зубчатая частота шестерён (45 зубьев)
    tb = I("n_turbo_rpm" if Z["n_turbo_rpm"].ndim == 1 else "rpm", t) if Z["n_turbo_rpm"].ndim == 1 else np.interp(t, T, Z["n_turbo_rpm"][:, 0]); y += np.sin(2 * np.pi * np.cumsum(tb / 60) / SR) * .035 * np.clip(tb / 40000, 0, 1.5)
    s = np.convolve(st, np.ones(800) / 800, "same"); w = np.cumsum(rpm / 60 * 144) / SR; y += s * (np.sin(2 * np.pi * w) * .28 + np.sin(4 * np.pi * w) * .14 + band(400, 2600) / 5 * .25)                    # стартеры: зубья венца 144
    return y * vol


def fade(y, a=.12): k = int(a * SR); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k); return y


FC = np.load(SIM + "/kin.npz")["fire"]; FIRST = {}; NM = ["R%d" % i for i in range(1, 7)] + ["L%d" % i for i in range(1, 7)]
for e in json.load(open(SIM + "/events.json"))["events"]:
    if "cyl" in e: FIRST.setdefault(e["cyl"], e["turn"])
BED = float(T[Z["phase"] == 4][-1]) - 16.0; KS = pulse([(38, 1.0, .3), (77, .5, .9), (150, .18, .4), (520, .05, 0)], [.16, .10, .06, .02], int(.6 * SR)); KS[:200] *= np.linspace(0, 1, 200)


def thumps(s, q, n):
    """Замедленные сцены: глухой удар в тот миг, когда на экране цилиндр проходит угол своей вспышки (синхронно с кадром)."""
    y = np.zeros(n + len(KS)); tn = np.array([f["turn"] for f in s["frames"]], float)
    for c in range(12):
        if "only" in q and c != q["only"]: continue
        k = np.floor((tn - FC[c] - 4) / 720)
        for i in np.nonzero(np.diff(k) > 0)[0]:
            if q.get("first") and tn[i + 1] < FIRST[NM[c]]: continue
            a = int((i + 1) / 25 * SR); y[a:a + len(KS)] += KS * (.62 if "only" not in q else .95)
    return y[:n]


tot = sum(len(s["frames"]) for s in shots); Y = np.zeros(int(tot / 25 * SR) + SR); at = 0
for s in shots:
    d = len(s["frames"]) / 25; q = s.get("snd", {}); y = np.zeros(int(d * SR))
    if q.get("t0") is not None: y = engine(q["t0"], d, q.get("vol", 1))[:len(y)]
    elif "t0" not in q: y = thumps(s, q, len(y)) + (0 if q else engine(BED, d, .10)[:len(y)])
    if q.get("pump"): t = np.arange(len(y)) / SR; y += q["pump"] * (np.sin(2 * np.pi * 98 * t) + .5 * np.sin(2 * np.pi * 196 * t) + .25 * np.sin(2 * np.pi * 392 * t)) * .1
    if len(y) > SR // 2: y = fade(y)
    Y[at:at + len(y)] += y; at += int(d * SR); print(s["name"], round(float(np.sqrt((y ** 2).mean())), 3), end="; ")
Y = np.tanh(Y / 1.6) * .86; w = wave.open(OUT, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((Y[:int(tot / 25 * SR)] * 32000).astype("<i2").tobytes()); w.close(); print("звук %.1f с, пик %.2f" % (tot / 25, abs(Y).max()))
