"""Разбор записей звука игры: громкость (RMS, пик, перегрузка), спектр по полосам, пульсации (сигнал заднего хода)."""
import sys, wave, numpy as np
for fn in sys.argv[1:]:
    try:
        w = wave.open(fn); n = w.getnframes(); sr = w.getframerate(); ch = w.getnchannels()
        a = np.frombuffer(w.readframes(n), np.int16).astype(np.float32) / 32768.0
    except Exception as e:
        print(fn, "ошибка", e); continue
    if ch > 1: a = a.reshape(-1, ch).mean(1)
    if len(a) == 0: print(fn, "пусто"); continue
    rms = np.sqrt(np.mean(a**2)); pk = np.max(np.abs(a)); clip = np.mean(np.abs(a) > 0.99)
    sp = np.abs(np.fft.rfft(a * np.hanning(len(a)))); f = np.fft.rfftfreq(len(a), 1/sr)
    tot = sp.sum() + 1e-12
    bands = [(0, 150), (150, 600), (600, 2000), (2000, 6000), (6000, sr/2)]
    be = [sp[(f >= lo) & (f < hi)].sum() / tot * 100 for lo, hi in bands]
    cen = (sp * f).sum() / tot
    # огибающая по 20 мс — пульсации (сигнал заднего хода ~1–2 Гц, гайковёрт)
    hop = int(sr * 0.02); env = np.array([np.sqrt(np.mean(a[i:i+hop]**2)) for i in range(0, len(a)-hop, hop)])
    es = np.abs(np.fft.rfft(env - env.mean())); ef = np.fft.rfftfreq(len(env), 0.02)
    m = (ef > 0.5) & (ef < 8); puls = ef[m][np.argmax(es[m])] if m.any() else 0
    sec = [20*np.log10(np.sqrt(np.mean(a[i:i+sr]**2))+1e-9) for i in range(0, len(a)-sr, sr)]
    print(f"{fn.split('/')[-1]}: {len(a)/sr:.1f} с · RMS {20*np.log10(rms+1e-9):.1f} дБFS · пик {20*np.log10(pk+1e-9):.1f} дБFS · перегрузка {clip*100:.2f} %")
    print(f"   спектр: <150 Гц {be[0]:.0f} % · 150–600 {be[1]:.0f} % · 0,6–2 кГц {be[2]:.0f} % · 2–6 кГц {be[3]:.0f} % · >6 кГц {be[4]:.0f} % · центроид {cen:.0f} Гц · пульсация {puls:.1f} Гц")
    print("   по секундам, дБFS:", " ".join(f"{x:.0f}" for x in sec))
