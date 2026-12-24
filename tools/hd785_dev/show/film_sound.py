"""Звук к ролику разгрузки — по ходу физики (clipN.csv из dump_film.gd): обороты дизеля, давление и поток гидравлики, удары и сход камней.
Синтез, не запись: python3 film_sound.py clip1.csv clip1.wav"""
import csv, sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000; r = np.random.default_rng(785)
D = [{k: float(v) for k, v in q.items()} for q in csv.DictReader(open(sys.argv[1]), delimiter=";")]
t = np.array([q["t"] for q in D]); n = int(round((t[-1] + t[1]) * SR)); T = np.arange(n) / SR
I = lambda k: np.interp(T, t, [q[k] for q in D])
bp = lambda x, a, b: sosfilt(butter(2, [a, b], "bandpass", fs=SR, output="sos"), x)
lp = lambda x, a: sosfilt(butter(2, a, "lowpass", fs=SR, output="sos"), x)
nz = lambda: r.standard_normal(n)

rpm = lp(I("rpm") - I("rpm")[0], 2.0) + I("rpm")[0]; ph = 2 * np.pi * np.cumsum(rpm / 60) / SR          # угол коленвала
load = np.clip(I("p_mpa") / 20 + np.abs(I("speed")) / 8, 0.15, 1.0)
e = np.zeros(n); jit = 1 + 0.10 * lp(nz(), 25) / 0.03 * 0.03
for k in range(1, 40):                                                                                 # 12 цилиндров, 4 такта: 6 вспышек на оборот, половинные порядки — неравномерность
    o = k * 0.5; a = (1.0 if o % 6 == 0 else 0.30 if o % 3 == 0 else 0.10) / (1 + (o / 9) ** 1.4); e += a * np.sin(o * ph + r.uniform(0, 6.28))
fire = np.maximum(0, np.sin(6 * ph)) ** 6
eng = 0.40 * lp(np.tanh(1.3 * e * jit), 900) + 0.25 * bp(nz(), 90, 700) * (0.35 + fire) + 0.05 * bp(nz(), 1500, 5200) * (0.3 + 0.7 * fire)
eng += 0.010 * np.sin(2 * np.pi * np.cumsum(rpm * 2.9) / SR) + 0.05 * bp(nz(), 250, 1600)               # турбина, вентилятор
eng *= 0.45 + 0.55 * load
v = np.abs(lp(I("valve"), 6)); hyd = v * (0.05 * np.sin(2 * np.pi * np.cumsum(rpm / 60 * 11) / SR) + 0.10 * bp(nz(), 500, 2600))
flow = np.maximum(0, -np.gradient(np.array([q["in_body_kg"] for q in D]), t)); flow = np.interp(T, t, np.convolve(flow, np.ones(7) / 7, "same"))
sl = np.clip(flow / 9000, 0, 1.6); rum = lp(nz(), 30); gr = 0.55 * bp(nz(), 60, 420) + 0.30 * bp(nz(), 420, 2400) * (0.6 + 6 * np.abs(rum))
rock = sl ** 0.7 * gr
for q, a in zip(D, t):                                                                                 # отдельные удары: тяжёлый — ниже и громче
    for _ in range(int(min(q["hit_n"], 14))):
        m = q["hit_kg"] / max(1, q["hit_n"]); m *= r.lognormal(0, 0.5); i0 = int((a + r.uniform(0, 1 / 24)) * SR); L = int(SR * (0.05 + 0.10 * min(1, m / 200)))
        if i0 + L >= n: continue
        f0 = 900 / (1 + (m / 12) ** 0.42) + 70; x = np.arange(L) / SR; g = (np.sin(2 * np.pi * f0 * x) * 0.5 + r.standard_normal(L) * 0.45) * np.exp(-x * (28 + 60 / (1 + m / 30))); rock[i0:i0 + L] += min(0.55, 0.035 * m ** 0.42) * g
wind = 0.03 * bp(nz(), 80, 500) * (1 + 3 * lp(nz(), 0.6) * 40)
mix = 0.55 * eng + hyd + rock + wind; w = int(SR * 0.011); L_, R_ = mix, 0.75 * mix + 0.25 * np.r_[np.zeros(w), mix[:-w]]
out = np.stack([L_, R_], 1); fd = int(SR * 0.01); out[:fd] *= np.linspace(0, 1, fd)[:, None]; out[-fd:] *= np.linspace(1, 0, fd)[:, None]; out = np.tanh(out * 1.1) * 0.85
with wave.open(sys.argv[2], "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((out * 32767).astype("<i2").tobytes())
print("звук", round(n / SR, 2), "с, пик", round(float(np.abs(out).max()), 2), "ср.кв.", round(float(np.sqrt((out ** 2).mean())), 3))
