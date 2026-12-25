"""Атлас табличек, экранов и бумаг помещения: общие таблички и упаковка (HTML → PNG 4096×4096, Chromium)."""
import json, subprocess
L = []
def add(k, w, h, ppm, html, bg="#fff", css=""): L.append((k, w, h, round(w * ppm), round(h * ppm), html, bg, css))
G = "#0a7a3c"; B = "#1558b0"
run = '<svg viewBox="0 0 100 100" style="height:.6em;width:.6em;flex:none"><g fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"><circle cx="58" cy="17" r="6" fill="#fff"/><path d="M52 33 L42 56 L58 66 L52 88 M42 56 L32 72 L14 72 M50 36 L32 38 L24 50 M54 36 L66 48 L78 44"/></g></svg>'
hand = '<svg viewBox="0 0 100 100" style="height:88%"><circle cx="50" cy="50" r="48" fill="#fff"/><g fill="#1558b0"><path d="M22 58 C34 50 46 50 58 56 L78 50 C84 50 84 57 78 60 L58 70 C44 76 32 74 22 72z"/><path d="M50 18 C56 28 58 32 58 37 a8 8 0 0 1 -16 0 C42 32 44 28 50 18z"/><circle cx="68" cy="34" r="5"/><circle cx="34" cy="38" r="5"/></g></svg>'
pl = lambda t, fs, bg=B: dict(html=f'<div style="display:flex;align-items:center;justify-content:center;height:100%;text-align:center">{t}</div>', bg=bg, css=f"color:#fff;font-weight:700;font-size:{fs}px;line-height:1.12;letter-spacing:1px")
def common():
    add("exit", .3, .15, 1700, f'<div style="display:flex;align-items:center;justify-content:center;gap:3%;height:100%;width:100%">{run}<span style="font-size:.285em">ВЫХОД</span></div>', G, "color:#fff;font-size:255px;font-weight:700")
    add("f04", .15, .15, 1700, '<svg viewBox="0 0 100 100" style="width:100%"><g fill="#fff"><rect x="42" y="30" width="22" height="54" rx="7"/><rect x="48" y="20" width="10" height="9"/><path d="M36 22 h26 v-5 h-26z"/></g><path d="M44 24 C26 26 26 44 28 62" stroke="#fff" stroke-width="5" fill="none"/><path d="M80 84 C70 74 84 66 78 52 C92 62 92 78 80 84" fill="#fff"/></svg>', "#c4161c")
    add("hands", .34, .15, 1500, f'<div style="display:flex;align-items:center;gap:5%;height:100%;padding:0 4%">{hand}<span>Для мытья<br>рук персонала</span></div>', B, "color:#fff;font-size:44px;font-weight:700;line-height:1.15")
    add("clean", .22, .09, 2200, **pl("Уборочный<br>инвентарь", 66, "#2f5d50"))
    add("ext_label", .165, .19, 2000, '<div style="text-align:center;padding:14px 10px;font-size:15px;line-height:1.3"><b style="font-size:46px;display:block">ОП-5(з)</b><b>ОГНЕТУШИТЕЛЬ ПОРОШКОВЫЙ</b><div style="display:flex;justify-content:center;gap:10px;margin:10px 0"><b style="border:3px solid #111;padding:2px 12px;font-size:28px">A</b><b style="border:3px solid #111;padding:2px 12px;font-size:28px">B</b><b style="border:3px solid #111;padding:2px 12px;font-size:28px">C</b><b style="border:3px solid #111;padding:2px 12px;font-size:28px">E</b></div>1. Сорвать пломбу, выдернуть чеку<br>2. Направить раструб на огонь<br>3. Нажать рычаг<br><b>До 1000 В · −40…+50 °C</b><br>Проверен: 11.2026</div>', "#f7f5ee", "color:#111")
    add("volt", .14, .14, 1700, '<svg viewBox="0 0 100 100" style="width:100%"><path d="M50 10 L92 86 H8z" fill="#f7c600" stroke="#111" stroke-width="6" stroke-linejoin="round"/><path d="M54 30 L40 58 H52 L46 78 L64 50 H52z" fill="#111"/></svg>', "#f0f0ee")
def render(out, W=4096, HT=4096, doc=False):
    def fit(order):
        """Укладка по линии горизонта: (x, ширина, занятая высота)."""
        pos, sky = {}, [(0, W, 0)]
        for it in order:
            w, h = it[3] + 8, it[4] + 8; best = None
            for (x0, _, _) in sky:
                if x0 + w > W: break
                top = max(t for (x, k, t) in sky if x < x0 + w and x + k > x0); waste = sum((min(x + k, x0 + w) - max(x, x0)) * (top - t) for (x, k, t) in sky if x < x0 + w and x + k > x0)
                if best is None or (top + h, waste) < best[:2]: best = (top + h, waste, top, x0)
            _, _, y0, x0 = best; pos[it[0]] = (x0 + 4, y0 + 4); new = []
            for (x, k, t) in sky:
                if x < x0: new.append((x, min(k, x0 - x), t))
                if x + k > x0 + w: new.append((max(x, x0 + w), x + k - max(x, x0 + w), t))
            sky = sorted(new + [(x0, w, y0 + h)])
        return max(t for _, _, t in sky), pos
    import random; best = None; R = random.Random(1); K = [lambda a: (-a[4], -a[3]), lambda a: (-a[3], -a[4]), lambda a: -a[3] * a[4], lambda a: -max(a[3], a[4])]
    for i in range(240):
        f = K[i % 4]; o = sorted(L, key=lambda a: (f(a)[0] if isinstance(f(a), tuple) else f(a)) * (R.uniform(.75, 1.25) if i > 3 else 1)); r = fit(o)
        if best is None or r[0] < best[0]: best = r
    y, pos = best; row = 0
    H = y + row + 8; print("высота атласа", H, "табличек", len(L)); assert H <= HT, H
    html = ('<!DOCTYPE html>' if doc else '') + f'<style>*{{margin:0}}body{{width:{W}px;height:{HT}px}}</style>' + ('<style>body{background:#9a9a9a;position:relative;font-family:"DejaVu Sans","Liberation Sans",sans-serif}.s{position:absolute;overflow:hidden}</style>' + "".join(f'<div class="s" style="left:{pos[k][0]-4}px;top:{pos[k][1]-4}px;width:{w+8}px;height:{h+8}px;background:{bg}"></div><div class="s" style="left:{pos[k][0]}px;top:{pos[k][1]}px;width:{w}px;height:{h}px;background:{bg};{css}">{hm}</div>' for (k, _, _, w, h, hm, bg, css) in L))
    open(out + "/signs.html", "w").write(html)
    json.dump({k: [pos[k][0] / W, pos[k][1] / HT, (pos[k][0] + w) / W, (pos[k][1] + h) / HT, a, b] for (k, a, b, w, h, *_) in L}, open(out + "/signs.json", "w"))
    open(out + "/s.js", "w").write("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:WWW,height:HHH}});await p.goto('file://'+process.argv[2]+'/signs.html');await p.evaluate(()=>document.fonts.ready);const o=await p.evaluate(()=>[...document.querySelectorAll('.s')].filter(e=>e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2).map(e=>e.innerText.slice(0,30)+' '+e.scrollWidth+'x'+e.scrollHeight+' > '+e.clientWidth+'x'+e.clientHeight));console.log('не помещаются:',o);await p.screenshot({path:process.argv[2]+'/signs.png'});await b.close()})()".replace("WWW", str(W)).replace("HHH", str(HT)))
    subprocess.run(["node", out + "/s.js", out], check=True)
def pit_svg(SRC):
    import numpy as np
    from contourpy import contour_generator
    h = np.fromfile(SRC + "/h.bin", '<f4').reshape(501, 501); o = []; W = 1200; SC = 1542.0; X = lambda x: (x + 960) / SC * W; Z = lambda z: (z + 1000) / SC * W; HH = W * 900 / 1018      # поле 0,617×0,545 м, масштаб 1:2500
    ax = np.linspace(-1000, 1000, 501); cg = contour_generator(ax, ax, h)
    for lv in range(-96, 48, 4):
        maj = lv % 12 == 0; d = ""
        for ln in cg.lines(lv + 0.02):
            if len(ln) < 14: continue
            q = ln[::2]; d += "M" + " ".join(f"{X(a):.1f} {Z(b):.1f}" for a, b in q)
        if d: o.append(f'<path d="{d}" fill="none" stroke="#9a6b3c" stroke-width="{1.5 if maj else .55}" opacity="{.95 if maj else .7}"/>')
    for e in json.load(open(SRC + "/roads.json")): p = e["p"]; w = 7 if e["t"] == "haul" else 3.5; q = " ".join(f"{X(a):.1f},{Z(b):.1f}" for a, b in p); o.append(f'<polyline points="{q}" fill="none" stroke="#333" stroke-width="{w}" stroke-linejoin="round"/><polyline points="{q}" fill="none" stroke="#fff" stroke-width="{w-1.6}" stroke-linejoin="round"/>')
    for x, z, t in ((-420, -180, "КАРЬЕР"), (-455, -850, "ОТВАЛ"), (250, -205, "РУДНЫЙ СКЛАД"), (225, 215, "ВАХТОВЫЙ ПОСЁЛОК")): o.append(f'<text x="{X(x):.0f}" y="{Z(z):.0f}" font-size="21" font-weight="700" text-anchor="middle" fill="#123" stroke="#fdfdf8" stroke-width="5" paint-order="stroke">{t}</text>')
    o.append(f'<rect x="{X(193)}" y="{Z(161)}" width="{11}" height="{10}" fill="#c4161c"/>')
    for k in range(9): v = -800 + k * 200; o.append(f'<path d="M{X(v):.0f} 0V{HH:.0f}M0 {Z(v):.0f}H{W}" stroke="#4a86b8" stroke-width=".5" opacity=".6"/>')
    return f'<svg viewBox="0 0 {W} {HH:.0f}" preserveAspectRatio="xMidYMid slice" style="width:100%;height:100%">{"".join(o)}</svg>'
