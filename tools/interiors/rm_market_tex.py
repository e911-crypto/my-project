"""Магазин: атласы упаковок (цвет, рельеф, шероховатость) из перечня rm_market_sku.py.
python3 rm_market_tex.py <картинки> <папка вывода> <game/assets/rooms/tex> [--px 1.45]  →  market_g1/g2_{d,n,q}.png и goods.json {ключ/часть: [атлас, u0, v0, u1, v1]}"""
import sys, os, json, math, base64, random, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import ImageFont
import rm_market_sku as K
FN = dict(inter=("Inter", 800, "", "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"), ital=("Inter", 900, "italic", "/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf"), serif=("FreeSerif", 700, "italic", "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf"), reg=("Inter", 500, "", "/usr/share/fonts/opentype/inter/Inter-Medium.otf"))
_f = {k: ImageFont.truetype(v[3], 200) for k, v in FN.items()}
def width(s, f): return _f[f].getlength(s) / 200
def T(s, x, y, size, col, f="inter", mw=None, an="middle", st=None, sw=0, ls=0, rot=0, op=1):
    """Строка, вписанная в ширину mw; y — базовая линия."""
    w = width(s, f) + ls * len(s) / max(size, .01)
    if mw and w * size > mw: size = mw / w
    q = FN[f]; s = s.replace("&", "&amp;"); return f'<text x="{x:.2f}" y="{y:.2f}" font-family="{q[0]}" font-weight="{q[1]}" font-style="{q[2] or "normal"}" font-size="{size:.2f}" text-anchor="{an}" fill="{col}" opacity="{op}"' + (f' letter-spacing="{ls}"' if ls else "") + (f' stroke="{st}" stroke-width="{sw}" stroke-linejoin="round" paint-order="stroke"' if st else "") + (f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else "") + f'>{s}</text>'
PD = None; _pic = {}; uid = [0]
def ID(): uid[0] += 1; return "i%d" % uid[0]
def pic(n):
    if n not in _pic: _pic[n] = "data:image/png;base64," + base64.b64encode(open(PD[1] + "/" + n + ".png" if n.startswith("pic_") else PD[0] + "/" + n + ".png", "rb").read()).decode()
    return _pic[n]
def im(n, x, y, w, h=None, sl=False, tr=""): return f'<image href="{pic(n)}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h or w:.2f}" preserveAspectRatio="xMidYMid {"slice" if sl else "meet"}" {tr}/>'
def rect(x, y, w, h, c, r=0, op=1): return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{c}" opacity="{op}"/>'
def hexc(c): return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
def mix(a, b, k): q = hexc(a) * (1 - k) + hexc(b) * k; return "#%02x%02x%02x" % tuple(int(v) for v in np.clip(q, 0, 255))
def grad(c1, c2, W, H, ang=90): i = ID(); a = math.radians(ang); x, y = math.cos(a), math.sin(a); return f'<defs><linearGradient id="{i}" x1="{.5-x/2}" y1="{.5-y/2}" x2="{.5+x/2}" y2="{.5+y/2}"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>' + rect(0, 0, W, H, f"url(#{i})")
def glow(x, y, r, c, op=.8): i = ID(); return f'<defs><radialGradient id="{i}"><stop offset="0" stop-color="{c}" stop-opacity="{op}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient></defs><circle cx="{x}" cy="{y}" r="{r}" fill="url(#{i})"/>'
def horn(x, y, s, c, w=.12):
    """Орнамент «қошқар мүйіз»: пара завитков."""
    p = lambda k: f'M0 {.95} C{k*.05} {.2} {k*.9} {.35} {k*.82} {-.28} C{k*.75} {-.75} {k*.2} {-.72} {k*.25} {-.32} C{k*.28} {-.08} {k*.55} {-.1} {k*.52} {-.3}'
    return f'<g transform="translate({x:.2f} {y:.2f}) scale({s:.3f})" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round"><path d="{p(1)}"/><path d="{p(-1)}"/><path d="M0 -.55 L.12 -.32 L0 -.1 L-.12 -.32z" fill="{c}" stroke="none"/></g>'
def border(W, y, s, c): n = max(1, round(W / (s * 2.1))); return "".join(horn(W * (i + .5) / n, y, s, c, .16) for i in range(n))
def ear(x, y, s, c, rot=0): return f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot}) scale({s:.3f})" fill="{c}"><path d="M-.02 1.6 h.04 V0 h-.04z"/>' + "".join(f'<ellipse cx="{k*.11}" cy="{-.05-j*.17+.6}" rx=".075" ry=".15" transform="rotate({k*28} {k*.11} {-.05-j*.17+.6})"/>' for j in range(6) for k in (-1, 1)) + '<ellipse cx="0" cy="-.5" rx=".07" ry=".16"/></g>'
def leafs(x, y, s, c="#4f9a3a"): return f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})"><path d="M0 0 C-.9 -.1 -1.1 -.7 -1.2 -1.1 C-.6 -1.05 -.05 -.8 0 0z" fill="{c}"/><path d="M0 0 C.9 -.1 1.1 -.7 1.2 -1.1 C.6 -1.05 .05 -.8 0 0z" fill="{mix(c, "#ffffff", .18)}"/><path d="M0 0 C-.35 -.6 -.25 -1.2 0 -1.7 C.25 -1.2 .35 -.6 0 0z" fill="{mix(c, "#0a3008", .25)}"/><path d="M0 .5V-1.5M0 0L-1 -.95M0 0L1 -.95" stroke="#e9f2c8" stroke-width=".03"/></g>'
def fish(x, y, s): i = ID(); return f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f}) rotate(-8)"><defs><linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d3f58"/><stop offset=".42" stop-color="#6f9ab0"/><stop offset=".55" stop-color="#e9f1f3"/><stop offset="1" stop-color="#b8c8cf"/></linearGradient></defs><path d="M-1.2 0 C-.8 -.42 .3 -.42 .85 -.05 L1.25 -.34 L1.15 .02 L1.28 .36 L.85 .08 C.3 .42 -.8 .38 -1.2 0z" fill="url(#{i})" stroke="#16303f" stroke-width=".02"/><path d="M-.1 -.31 L.25 -.52 L.4 -.24zM-.2 .3 L.05 .46 L.12 .28z" fill="#27506a"/><circle cx="-.95" cy="-.05" r=".055" fill="#fff"/><circle cx="-.95" cy="-.05" r=".032" fill="#111"/><path d="M-.72 -.24 Q-.62 0 -.74 .2" fill="none" stroke="#16303f" stroke-width=".025"/></g>'
def sunfl(x, y, s): return f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})">' + "".join(f'<ellipse cx="0" cy="-.72" rx=".17" ry=".42" fill="{("#f7b80f", "#ffd13a")[i % 2]}" stroke="#d98a06" stroke-width=".015" transform="rotate({i*18})"/>' for i in range(20)) + '<circle r=".46" fill="#4a2a10"/>' + "".join(f'<circle cx="{.052*math.sqrt(i)*math.cos(i*2.4):.3f}" cy="{.052*math.sqrt(i)*math.sin(i*2.4):.3f}" r=".026" fill="{("#8a5a20", "#2e1808")[i % 2]}"/>' for i in range(70)) + '</g>'
def chocs(x, y, s, rot=-14): return f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot}) scale({s:.3f})">' + "".join(f'<g transform="translate({(i-1)*.52} {(j-.5)*.4})"><rect x="-.25" y="-.19" width=".5" height=".38" fill="#4a2413"/><path d="M-.25 -.19H.25L.18 -.12H-.18V.12L-.25 .19z" fill="#8a5130"/><rect x="-.18" y="-.12" width=".36" height=".24" fill="#643319"/></g>' for i in range(3) for j in range(2)) + '</g>'
def chili(x, y, s): return "".join(f'<g transform="translate({x+k*s*.3:.1f} {y:.1f}) rotate({k*24}) scale({s:.3f})"><path d="M-.2 -.6 C-.3 0 -.1 .6 .25 .95 C.3 .4 .3 0 .2 -.6z" fill="{c}"/><path d="M-.1 -.45 C-.18 0 -.05 .4 .1 .6" stroke="#ff9a7a" stroke-width=".06" fill="none"/><path d="M-.22 -.55 Q0 -.8 .22 -.55 Q.1 -.68 .12 -1 L.03 -1 Q0 -.7 -.22 -.55z" fill="#3e7d25"/></g>' for k, c in ((-1, "#b0140c"), (1, "#d42416")))
def comb(x, y, s): return f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})">' + "".join(f'<path transform="translate({(a+(b%2)*.5)*.36:.2f} {b*.31:.2f})" d="M0 -.2L.173 -.1V.1L0 .2L-.173 .1V-.1z" fill="{("#e9a21a", "#f6bd3a", "#d98e0c")[(a*2+b) % 3]}" stroke="#ffe39a" stroke-width=".03"/>' for a in range(-2, 3) for b in range(-2, 3)) + '</g>'
def art(p, x, y, s):
    """Картинка раздела с серединой (x, y) и размахом s."""
    if p is None: return ""
    if p == "leaf": return leafs(x, y + s * .3, s * .38)
    if p == "wheat": return "".join(ear(x + k * s * .14, y - s * .05 + abs(k) * s * .05, s * .42, "#c98f22", k * 16) for k in (-2, -1, 0, 1, 2))
    if p == "fish": return fish(x, y, s * .42)
    if p == "sunfl": return sunfl(x, y, s * .42)
    if p == "choc": return chocs(x, y, s * .52)
    if p == "chili": return chili(x, y, s * .42)
    if p == "comb": return comb(x, y, s * .5)
    if p == "spice": return im("rice", x - s * .4, y - s * .28, s * .8, s * .5, True, 'opacity=".9"') + chili(x + s * .2, y, s * .22) + leafs(x - s * .22, y + s * .1, s * .15)
    if p in ("cow", "horse"): return leafs(x - s * .34, y + s * .20, s * .13) + im("meat", x - s * .5, y - s * .55, s, s)
    return im(p, x - s / 2, y - s / 2, s, s)
FULL = {"buck", "rice", "peas", "millet", "lentil", "penne", "fusil", "shell", "spag", "nuts", "chees", "lav", "crumb", "noodle"}
def window(p, W, y0, y1, shape, edge):
    i = ID(); h = y1 - y0; w = W * .74
    d = {0: f'<rect x="{(W-w)/2:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{w*.08:.1f}"/>', 1: f'<ellipse cx="{W/2:.1f}" cy="{(y0+y1)/2:.1f}" rx="{w/2:.1f}" ry="{h/2:.1f}"/>', 2: f'<path d="M{(W-w)/2:.1f} {y1:.1f}V{y0+w*.4:.1f}C{(W-w)/2:.1f} {y0:.1f} {(W+w)/2:.1f} {y0:.1f} {(W+w)/2:.1f} {y0+w*.4:.1f}V{y1:.1f}z"/>'}[shape]
    a = max(w, h); return f'<defs><clipPath id="{i}">{d}</clipPath></defs><g clip-path="url(#{i})">' + im(p, W / 2 - a / 2, (y0 + y1) / 2 - a / 2, a, a, True) + f'<path d="M{(W-w)/2+w*.08:.1f} {y1}L{(W-w)/2+w*.3:.1f} {y0}H{(W-w)/2+w*.42:.1f}L{(W-w)/2+w*.2:.1f} {y1}z" fill="#fff" opacity=".16"/></g><g fill="none" stroke="{edge}" stroke-width="{W*.014:.2f}">{d}</g>'
def pill(t, x, y, h, bg, col): w = width(t, "inter") * h * .62 + h * .8; return rect(x - w / 2, y - h / 2, w, h, bg, h / 2) + T(t, x, y + h * .22, h * .62, col)
def burst(x, y, r1, r2, n, c): return '<path d="M' + "L".join(f'{x+(r1 if i % 2 else r2)*math.cos(i*math.pi/n):.1f} {y+(r1 if i % 2 else r2)*math.sin(i*math.pi/n):.1f}' for i in range(2 * n)) + f'z" fill="{c}"/>'
def front(s, W, H, key):
    l = s["lab"]; c1, c2, ct, f, p = l["c1"], l["c2"], l["ct"], l["f"], l["pic"]; h = sum(map(ord, key)); m = min(W, H * .8); cx = W / 2; wide = W > H * 1.35; t = l["tpl"]; dk = hexc(ct).sum() < 330; so = "#ffffff" if dk else "#1a0a08"
    if wide:                                   # лежачие упаковки: слева текст, справа картинка
        k = .60 if p else .88; tx = W * (k / 2 + .02); o = grad(c1, mix(c1, c2 if t in ("burst", "wave") else "#000000", .25), W, H, 0)
        if t == "burst": o += burst(tx, H * .5, H * .9, H * .55, 11, mix(c1, c2, .35))
        elif t == "stripe": o += rect(0, 0, W, H * .16, c2) + rect(0, H * .84, W, H * .16, c2)
        elif t == "tea": o += border(W, H * .12, H * .07, c2) + border(W, H * .88, H * .07, c2)
        elif t in ("wave", "milk"): o += f'<path d="M0 {H*.90:.1f}C{W*.3:.1f} {H*.74:.1f} {W*.6:.1f} {H*1.02:.1f} {W} {H*.76:.1f}V{H}H0z" fill="{c2}"/>'
        else: o += f'<path d="M{W*k:.1f} 0C{W*(k-.1):.1f} {H*.4:.1f} {W*(k+.06):.1f} {H*.6:.1f} {W*(k-.03):.1f} {H}H{W}V0z" fill="{c2}"/>'
        if p: o += glow(W * .8, H * .5, H * .6, "#ffffff", .55) + art(p, W * .8, H * .5, min(H * .95, W * .42))
        if l["brand"] != l["name"]: o += T(l["brand"], tx, H * .30, H * .15, ct, f, W * k * .84) + T(l["name"].upper(), tx, H * .62, H * .30, ct, f, W * k * .88, st=("#ffffff" if dk else mix(c1, "#000000", .35)) if t == "burst" else None, sw=H * .03)
        else: o += T(l["name"].upper(), tx, H * .66, H * .46, ct, f, W * k * .94, st=mix(c1, "#000000", .4), sw=H * .06)
        if H > 30: o += T(l["sub"], tx, H * .77, H * .085, ct, "reg", W * k * .85)
        if l["wt"] and H > 24: o += T(l["wt"], W * .97, H * .93, H * .10, ("#ffffff" if t in ("wave", "milk") else ct) if not p else ("#222222" if hexc(c2).sum() > 330 else "#ffffff"), an="end")
        return o
    B = lambda y, z, c=ct, ff=None, q=.86: T(l["brand"], cx, y, z, c, ff or f, W * q)
    if t == "win":
        o = grad(c1, c2, W, H) + glow(cx, H * .2, W * .7, "#ffffff", .22) + window(p, W, H * .47, H * .885, h % 3, ct) + border(W, H * .435, m * .030, mix(c1, ct, .55)) + B(H * .15, m * (.105 if H > W * 1.35 else .09)) + rect(cx - W * .2, H * .172, W * .4, m * .008, ct, 0, .7) + T(l["name"].upper(), cx, H * .30, m * (.235 if H > W * 1.35 else .18), ct, "inter" if f == "inter" else f, W * .86) + T(l["sub"], cx, H * .365, m * .062, ct, "reg", W * .8) + T(l["wt"], cx, H * .955, m * .075, ct)
    elif t == "pho":
        o = grad(mix(c1, "#ffffff", .10), mix(c1, "#000000", .10), W, H) + f'<ellipse cx="{cx}" cy="{H*1.05:.1f}" rx="{W*.95:.1f}" ry="{H*.47:.1f}" fill="{c2}"/><ellipse cx="{cx}" cy="{H*1.07:.1f}" rx="{W*.95:.1f}" ry="{H*.46:.1f}" fill="{mix(c2, "#ffffff", .28)}"/>' + glow(cx, H * .68, m * .55, "#ffffff", .75) + art(p, cx, H * .69, min(W * .92, H * .52))
        o += (f'<path d="M0 {H*.05:.1f}Q{cx:.1f} {H*.105:.1f} {W} {H*.05:.1f}V{H*.17:.1f}Q{cx:.1f} {H*.225:.1f} 0 {H*.17:.1f}z" fill="{c2}"/>' + B(H * .165, m * .10, c1 if np.abs(hexc(c1) - hexc(c2)).sum() > 200 else ct) if h % 2 else B(H * .15, m * .115)) + T(l["name"].upper(), cx, H * .335, m * .22, ct, f, W * .88) + T(l["sub"], cx, H * .395, m * .064, ct, "reg", W * .82) + pill(l["wt"], cx, H * .945, m * .11, mix(c2, "#000000", .25), "#ffffff")
    elif t == "burst":
        o = grad(c1, mix(c1, "#000000", .35), W, H) + burst(cx, H * .40, max(W, H) * 1.0, m * .15, 16, mix(c1, "#ffffff", .13)) + burst(cx, H * .37, m * .56, m * .44, 15, c2) + burst(cx, H * .37, m * .52, m * .41, 15, mix(c1, "#000000", .12))
        same = l["brand"] == l["name"]; o += (f'<g transform="rotate(-7 {cx:.1f} {H*.4:.1f})">' + (T(l["brand"], cx, H * .42, m * .34, ct, "ital", W * .94, st=so, sw=m * .035) if same else T(l["brand"], cx, H * .32, m * .16, ct if dk else c2, "ital", W * .86, st=so, sw=m * .02) + T(l["name"].upper(), cx, H * .445, m * .26, ct, "ital", W * .92, st=so, sw=m * .032)) + '</g>') + T(l["sub"], cx, H * .60, m * .068, ct, "reg", W * .84)
        o += (art(p, cx, H * .76, min(W * .85, H * .38)) if p else "".join(f'<circle cx="{W*(.12+.76*((i*37)%100)/100):.1f}" cy="{H*(.66+.24*((i*53)%100)/100):.1f}" r="{m*(.012+.03*((i*29)%10)/10):.1f}" fill="#ffffff" opacity=".35"/>' for i in range(26))) + (pill(l["wt"], W * .74, H * .93, m * .10, c2, mix(c1, "#000000", .5)) if l["wt"] else "")
    elif t == "wave":
        o = grad(c2, mix(c2, c1, .3), W, H) + f'<path d="M0 {H*.34:.1f}C{W*.3:.1f} {H*.20:.1f} {W*.62:.1f} {H*.46:.1f} {W} {H*.26:.1f}V{H}H0z" fill="{mix(c1, "#ffffff", .45)}"/><path d="M0 {H*.40:.1f}C{W*.35:.1f} {H*.28:.1f} {W*.6:.1f} {H*.52:.1f} {W} {H*.33:.1f}V{H*.92:.1f}C{W*.6:.1f} {H*1.02:.1f} {W*.4:.1f} {H*.84:.1f} 0 {H*.93:.1f}z" fill="{c1}"/>'
        o += f'<path d="M{W*.18:.1f} {H*.31:.1f}L{W*.36:.1f} {H*.10:.1f}L{W*.45:.1f} {H*.2:.1f}L{W*.6:.1f} {H*.05:.1f}L{W*.85:.1f} {H*.31:.1f}z" fill="{mix(c1, "#ffffff", .25)}" opacity=".85"/><path d="M{W*.6:.1f} {H*.05:.1f}L{W*.68:.1f} {H*.135:.1f}L{W*.61:.1f} {H*.125:.1f}L{W*.55:.1f} {H*.15:.1f}L{W*.53:.1f} {H*.13:.1f}z" fill="#fff"/>' if p is None else art(p, cx, H * .22, min(W * .8, H * .42))
        o += (T(l["brand"], cx, H * .66, m * .30, ct, "ital", W * .9) if l["brand"] == l["name"] else B(H * .53, m * .13) + T(l["name"].upper(), cx, H * .72, m * .22, ct, f, W * .88)) + T(l["sub"], cx, H * .80, m * .07, ct, "reg", W * .86) + T(l["wt"], cx, H * .875, m * .075, ct)
    elif t == "milk":
        o = grad("#ffffff", mix(c1, c2, .10), W, H) + f'<path d="M0 {H*.60:.1f}C{W*.2:.1f} {H*.50:.1f} {W*.34:.1f} {H*.70:.1f} {W*.55:.1f} {H*.60:.1f}S{W*.86:.1f} {H*.52:.1f} {W} {H*.62:.1f}V{H}H0z" fill="{c2}"/><path d="M0 {H*.655:.1f}C{W*.2:.1f} {H*.56:.1f} {W*.34:.1f} {H*.75:.1f} {W*.55:.1f} {H*.65:.1f}S{W*.86:.1f} {H*.57:.1f} {W} {H*.67:.1f}" fill="none" stroke="#fff" stroke-width="{W*.02:.1f}" opacity=".7"/>' + border(W, H * .05, m * .035, c2)
        o += T(l["brand"], cx, H * .19, m * .15, c2, "serif", W * .88) + T(l["name"].upper(), cx, H * .345, m * .24, ct, "inter", W * .88) + T(l["sub"], cx, H * .405, m * .068, ct, "reg", W * .84) + T(l["wt"], cx, H * .84, m * .27, "#ffffff", "inter", W * .8) + T("1 л" if s["t"] == "gable" else "ГОСТ", cx, H * .93, m * .07, "#ffffff", "reg") + f'<path d="M{W*.40:.1f} {H*.55:.1f}c{W*.03:.1f} {-H*.05:.1f} {W*.1:.1f} {-H*.08:.1f} {W*.1:.1f} {-H*.08:.1f}s{W*.07:.1f} {H*.03:.1f} {W*.1:.1f} {H*.08:.1f}a{W*.1:.1f} {W*.1:.1f} 0 0 1 {-W*.2:.1f} 0z" fill="#ffffff" stroke="{c2}" stroke-width="{W*.012:.2f}"/>'
    elif t == "stripe":
        o = rect(0, 0, W, H, c1) + "".join(rect(0, H * y, W, H * d, c2, 0, a) for y, d, a in ((0, .075, 1), (.09, .018, .8), (.60, .24, 1), (.855, .018, .8), (.93, .07, 1))) + horn(cx, H * .165, m * .06, c2) + T(l["brand"], cx, H * .30, m * .115, ct, "serif", W * .84) + T(l["name"].upper(), cx, H * .49, m * .27, ct, "inter", W * .86) + T(l["sub"], cx, H * .555, m * .066, ct, "reg", W * .84) + T(l["wt"], cx, H * .765, m * .17, "#ffffff", "inter", W * .8)
        if p: o += art(p, cx, H * .72, min(W, H) * .34)
    elif t == "wheat":
        o = grad(c1, mix(c1, "#c9b48a", .25), W, H) + art("wheat", cx, H * .72, m * .85) + border(W, H * .05, m * .035, c2) + border(W, H * .955, m * .035, c2) + f'<path d="M{W*.08:.1f} {H*.125:.1f}H{W*.92:.1f}V{H*.215:.1f}L{cx:.1f} {H*.245:.1f}L{W*.08:.1f} {H*.215:.1f}z" fill="{c2}"/>' + B(H * .195, m * .105, "#ffffff") + T(l["name"].upper(), cx, H * .385, m * .29, ct, "serif", W * .86) + T(l["sub"], cx, H * .44, m * .066, ct, "reg", W * .84) + pill(l["wt"], cx, H * .895, m * .11, c2, "#ffffff")
    elif t == "sun": o = grad(c1, mix(c1, c2, .45), W, H) + art(p, cx, H * .73, m * .72) + B(H * .20, m * .17, ct, "serif") + T(l["name"].upper(), cx, H * .345, m * .20, ct, "inter", W * .84) + T(l["sub"], cx, H * .405, m * .062, ct, "reg", W * .88) + pill(l["wt"], W * .82, H * .92, m * .10, ct, "#ffffff")
    elif t == "tea":
        e = m * .045; o = grad(mix(c1, "#ffffff", .08), mix(c1, "#000000", .3), W, H) + f'<rect x="{e}" y="{e}" width="{W-2*e}" height="{H-2*e}" fill="none" stroke="{c2}" stroke-width="{m*.012:.2f}"/>' + border(W * .84, 0, 0.01, c2) + f'<g transform="translate({W*.08:.1f} 0)">' + border(W * .84, H * .105, m * .034, c2) + border(W * .84, H * .905, m * .034, c2) + '</g>'
        o += f'<circle cx="{cx}" cy="{H*.67:.1f}" r="{m*.255:.1f}" fill="{mix(c1, c2, .22)}" stroke="{c2}" stroke-width="{m*.012:.2f}"/>' + art(p, cx, H * .67, m * .42) + B(H * .25, m * .15) + T(l["name"].upper(), cx, H * .365, m * .13, c2, "inter", W * .82) + T(l["sub"], cx, H * .42, m * .056, ct, "reg", W * .8)
    elif t == "choc": o = grad(c1, mix(c1, "#000000", .45), W, H, 60) + f'<path d="M0 {H*.60:.1f}L{W} {H*.44:.1f}V{H*.50:.1f}L0 {H*.66:.1f}z" fill="{c2}"/>' + art(p, W * .52, H * .80, W * .82) + border(W, H * .055, W * .035, c2) + T(l["brand"], cx, H * .21, W * .24, ct, "serif", W * .86) + T(l["name"].upper(), cx, H * .30, W * .10, c2, "inter", W * .8) + T(l["sub"], cx, H * .36, W * .075, ct, "reg", W * .84) + T(l["wt"], W * .9, H * .96, W * .07, ct, an="end")
    else:                                       # min
        o = rect(0, 0, W, H, c1) + f'<circle cx="{W*.86:.1f}" cy="{H*.86:.1f}" r="{m*.62:.1f}" fill="{c2}"/><circle cx="{W*.10:.1f}" cy="{H*.95:.1f}" r="{m*.26:.1f}" fill="{mix(c1, c2, .45)}"/>' + T(l["brand"], W * .08, H * .17, m * .19, ct, "inter", W * .84, "start")
        if l["name"] != l["brand"]: o += T(l["name"], W * .08, H * .30, m * .125, ct, "reg", W * .84, "start")
        o += T(l["sub"], W * .08, H * .37, m * .062, ct, "reg", W * .84, "start") + (window(p, W, H * .46, H * .86, 1, "#ffffff") if p in FULL else art(p, W * .60, H * .66, m * .7) if p else "") + T(l["wt"], W * .92, H * .95, m * .085, "#ffffff", an="end")
    return o
def side(s, W, H, key):
    l = s["lab"]; c = l["c1"]; d = hexc(c).sum() > 420; ink = mix(c, "#101010", .78) if d else "#f4efe2"; m = min(W, H * .5); r = random.Random(key); o = rect(0, 0, W, H, mix(c, "#000000", .06)) + T(l["brand"], W / 2, m * .2, m * .13, ink, l["f"], W * .84) + T(l["name"], W / 2, m * .33, m * .10, ink, "inter", W * .8)
    y = m * .45
    for t in ("Пищевая ценность в 100 г:", "белки 10 г, жиры 2 г,", "углеводы 64 г; 1290 кДж", "Срок годности 12 мес.", "Хранить при t не выше", "25 °C и влажности 70 %", "Өндірілген: Қазақстан")[:max(2, int((H * .72 - m * .45) / (m * .085)))]: o += T(t, W * .1, y, m * .066, ink, "reg", W * .8, "start"); y += m * .085
    bw, bh, x, y = W * .7, min(H * .16, W * .45), W * .15, H * .95 - min(H * .16, W * .45); o += rect(x - 1, y - 1, bw + 2, bh + 2, "#ffffff"); q = x + 1
    while q < x + bw - 1.5: a = r.choice((.35, .5, .8, 1.1)) * W / 60; o += rect(q, y, a, bh * .86, "#111111"); q += a + r.choice((.4, .6, 1.0)) * W / 60
    return o
def top(s, W, H): l = s["lab"]; return rect(0, 0, W, H, l["c1"]) + (rect(0, 0, W, H * .12, l["c2"]) + rect(0, H * .88, W, H * .12, l["c2"]) if l["tpl"] in ("stripe", "tea", "wheat") else "") + T(l["brand"], W / 2, H * .5, min(H * .24, W * .16), l["ct"], l["f"], W * .84) + T(l["name"], W / 2, H * .5 + min(H * .24, W * .14), min(H * .16, W * .1), l["ct"], "inter", W * .8)
def parts(k, s):
    """Части развёртки: имя → (ширина, высота, рисунок)."""
    t = s["t"]
    if t in ("box", "tetra", "gable", "brick", "eggs", "roll"): w, h, d = s["dim"]; return dict(f=(w, h, lambda: front(s, w, h, k)), s=(d, h, lambda: side(s, d, h, k)), t=(w, d, lambda: top(s, w, d))) if min(w, h, d) > 14 else dict(f=(w, h, lambda: front(s, w, h, k)))
    if t == "bag": w, h, d = s["dim"]; return dict(f=(w, h, lambda: front(s, w, h, k)))
    r, h = s["dim"]; lh = dict(can=h - 9, slim=h - 16, jar=h * .52, pet=h * .30, petw=h * .26, sauce=h * .52, oil=h * .36, cup=h - 12)[t]; C = 2 * math.pi * r
    return dict(l=(C, lh, lambda: front(s, C / 2, lh, k) + f'<g transform="translate({C/2:.2f} 0)">' + front(s, C / 2, lh, k + "2")[:] + '</g>'))
ROUGH = dict(bag=.30, box=.46, brick=.72, can=.34, slim=.26, jar=.42, pet=.32, petw=.32, sauce=.28, oil=.36, cup=.38, tetra=.40, gable=.40, eggs=.8, roll=.26)
if __name__ == "__main__":
    A = sys.argv; PD = (A[1], A[1] + "/../work"); OUT, TEX = A[2:4]; px = float(A[A.index("--px") + 1]) if "--px" in A else 1.45; os.makedirs(OUT, exist_ok=True); C = []
    for k, s in K.S.items():
        for p, (w, h, fn) in parts(k, s).items(): q = px * (1.35 if w * h < 9000 else 1.0 if w * h < 45000 else .74) * (.62 if p in "st" else 1); C.append((k + "/" + p, w, h, max(8, round(w * q)), max(8, round(h * q)), fn, s, p))
    W = 2048; at_ = [[], []]
    def shelf(items):
        """Укладка полками: → места или None."""
        x = y = row = 0; o = {}
        for c in sorted(items, key=lambda c: (-c[4], -c[3])):
            w, h = c[3] + 6, c[4] + 6
            if x + w > W: x = 0; y += row; row = 0
            if y + h > W: return None
            o[c[0]] = (x + 3, y + 3); x += w; row = max(row, h)
        return o, y + row
    G1 = {"grain", "pasta", "oil", "tea", "sweet", "bread"}; at_ = [[c for c in C if c[6]["gr"] in G1], [c for c in C if c[6]["gr"] not in G1]]; J = {}
    for ai, items in enumerate(at_):
        r = shelf(items); assert r, "не помещается, уменьшить --px"; pos, hh = r; print("атлас", ai + 1, "картинок", len(items), "высота", hh); H = ['<!DOCTYPE html><meta charset="utf-8"><style>*{margin:0}body{width:2048px;height:2048px;background:#8a8a8a;position:relative}svg{position:absolute;display:block}</style>']
        nr = np.zeros((W, W, 3), 'f4'); nr[..., 2] = 1; q = np.zeros((W, W, 3), 'u1'); q[..., 0] = 255; q[..., 1] = 110; rs = np.random.RandomState(7 + ai)
        for (id_, w, h, pw, ph, fn, s, p) in items:
            x, y = pos[id_]; H.append(f'<svg style="left:{x-3}px;top:{y-3}px" width="{pw+6}" height="{ph+6}" viewBox="{-3*w/pw:.3f} {-3*h/ph:.3f} {w+6*w/pw:.3f} {h+6*h/ph:.3f}" preserveAspectRatio="none">' + fn() + '</svg>'); J[id_] = [ai + 1, x / W, y / W, (x + pw) / W, (y + ph) / W]; t = s["t"]
            Hh = np.zeros((ph, pw), 'f4'); yy, xx = np.mgrid[0:ph, 0:pw].astype('f4'); m = pw / w; ro = np.full((ph, pw), ROUGH[t], 'f4')        # рельеф: высота в мм
            if t == "bag" or t == "roll":
                Hh += cv2.resize(cv2.GaussianBlur(rs.randn(max(ph // 3, 4), max(pw // 3, 4)).astype('f4'), (0, 0), 4) * 9, (pw, ph), interpolation=cv2.INTER_CUBIC) * .9
                for _ in range(26):                          # складки от швов и углов
                    sd = rs.randint(4); a = rs.uniform(-.5, .5) + (math.pi / 2 if sd < 2 else 0); cx = rs.uniform(0, pw) if sd < 2 else (0 if sd == 2 else pw); cy = (0 if sd == 0 else ph) if sd < 2 else rs.uniform(0, ph); dx, dy = math.cos(a), math.sin(a); u = (xx - cx) * dx + (yy - cy) * dy; v = -(xx - cx) * dy + (yy - cy) * dx; Hh += rs.uniform(.25, .8) * np.exp(-(v / (rs.uniform(1.2, 3.2) * m)) ** 2) * np.exp(-(u / (rs.uniform(10, 34) * m)) ** 2)
                cr = 9 * m; k_ = np.clip(np.maximum(cr - yy, yy - (ph - cr)) / (2 * m), 0, 1); Hh = Hh * (1 - k_) + k_ * (.32 * np.sin(yy / m * 2 * math.pi / 1.7))
            elif t in ("box", "tetra", "gable", "brick", "eggs"):
                e = np.minimum(np.minimum(xx, pw - 1 - xx), np.minimum(yy, ph - 1 - yy)) / m; Hh -= .9 * np.exp(-e / .8); Hh += cv2.GaussianBlur(rs.randn(ph, pw).astype('f4'), (0, 0), 14 if t != "brick" else 7) * (7 if t != "brick" else 5)
            else: Hh += cv2.GaussianBlur(rs.randn(ph, pw).astype('f4'), (0, 0), 6) * .4
            gx = cv2.Sobel(Hh, cv2.CV_32F, 1, 0, scale=1 / 8) * m; gy = cv2.Sobel(Hh, cv2.CV_32F, 0, 1, scale=1 / 8) * m; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n[..., :2] = np.clip(n[..., :2], -1.2, 1.2); n /= np.linalg.norm(n, axis=-1, keepdims=True); nr[y:y + ph, x:x + pw] = n; q[y:y + ph, x:x + pw, 1] = np.clip(ro * 255 + cv2.GaussianBlur(rs.randn(ph, pw).astype('f4'), (0, 0), 5) * 60, 20, 250)
        assert hh <= W - 3 * 26, hh
        for i, (nm, (cl, rg, mt)) in enumerate(K.SW.items()): x, y = 26 * (i % 78), W - 78 + 26 * (i // 78); H.append(f'<svg style="left:{x}px;top:{y}px" width="26" height="26">' + rect(0, 0, 26, 26, cl) + '</svg>'); q[y:y + 26, x:x + 26] = (255, int(rg * 255), 255 * mt); J["sw%d/%s" % (ai + 1, nm)] = [ai + 1, (x + 8) / W, (y + 8) / W, (x + 18) / W, (y + 18) / W]
        open(OUT + "/g%d.html" % (ai + 1), "w").write("".join(H)); cv2.imwrite(TEX + "/market_g%d_n.png" % (ai + 1), np.clip(nr[..., ::-1] * 127.5 + 127.5, 0, 255).astype('u1')); cv2.imwrite(TEX + "/market_g%d_q.png" % (ai + 1), q[..., ::-1])
    json.dump(J, open(OUT + "/goods.json", "w")); open(OUT + "/s.js", "w").write("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:2048,height:2048}});for(const i of [1,2]){await p.goto('file://%s/g'+i+'.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:'%s/market_g'+i+'_d.png'});}await b.close()})()" % (os.path.abspath(OUT), os.path.abspath(TEX))); subprocess.run(["node", OUT + "/s.js"], check=True); os.system("rm -f %s/g?.html" % OUT)
    rs = np.random.RandomState(9); n = 512; z = np.zeros((n, n), 'f4'); fx = np.fft.fftfreq(n)[:, None]; fy = np.fft.fftfreq(n)[None]      # мясо: волокна и прослойки жира, бесшовно
    def ns(sx, sy): a = np.fft.ifft2(np.fft.fft2(rs.randn(n, n)) * np.exp(-2 * math.pi ** 2 * ((fx * sx) ** 2 + (fy * sy) ** 2))).real; return (a / a.std()).astype('f4')
    fib, big, vein = ns(2, 26), ns(40, 60), ns(16, 34); v = np.clip(1.15 - np.abs(vein + .25 * ns(5, 9)) / .10, 0, 1)[..., None] * (big > .1)[..., None]; c = np.array((168, 38, 34), 'f4') * (1 + .10 * fib + .12 * big)[..., None]; v = cv2.GaussianBlur(np.repeat(v, 3, 2).astype('f4'), (0, 0), 1.6); c = c * (1 - v) + np.array((238, 206, 186), 'f4') * v; cv2.imwrite(TEX + "/market_meat.png", np.clip(c, 0, 255).astype('u1')[..., ::-1])
