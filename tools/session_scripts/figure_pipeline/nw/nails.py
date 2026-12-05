"""Маникюр: френч, мягкий квадрат средней длины. Отдельная пластина на каждый палец, посаженная на тыльную сторону фаланги.
Вход/выход — figure_new.blend (объект nails). Параметры кадра для проверки — nails.json."""
import bpy, bmesh, json, math, os, cv2, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
SRC = os.environ.get("N_SRC", "nw/figure_new.blend"); DST = os.environ.get("N_DST", SRC)
bpy.ops.wm.open_mainfile(filepath=S + SRC)
for o in [o for o in bpy.data.objects if o.name.startswith("nails")]: bpy.data.objects.remove(o)
body = bpy.data.objects["mh_body"]; me = body.data
gn = [g.name for g in body.vertex_groups]
co = np.array([v.co[:] for v in me.vertices])
Wg = {}
for v in me.vertices:
    for g in v.groups:
        if g.weight > 0.5: Wg.setdefault(gn[g.group], []).append(v.index)
dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(body, dg)
ev_me = body.evaluated_get(dg).to_mesh(); NV0 = len(me.vertices)
EV = [tuple(v.co) for v in ev_me.vertices]; EP = [tuple(p.vertices) for p in ev_me.polygons]
Wany = {}
for v in me.vertices:
    for g in v.groups:
        if g.weight > 0.25: Wany.setdefault(gn[g.group], set()).add(v.index)
def finger_bvh(names):
    keep = set().union(*[Wany.get(n, set()) for n in names])
    polys = [p for p in EP if any((i < NV0 and i in keep) for i in p)]
    return BVHTree.FromPolygons(EV, polys)
def nrm(v): return v / np.linalg.norm(v)
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def cast(p, d, dist=0.05):
    h = FB.ray_cast(Vector(p), Vector(d), dist)
    return None if h[0] is None else np.array(h[0])
TH_TILT = float(os.environ.get("N_THUMB", "70"))   # разворот ногтя большого пальца относительно остальных, градусы
V, F, UV = [], [], []
info = {}
for side, sg in (("L", 1), ("R", -1)):
    cen = lambda n: co[Wg[n + "." + side]].mean(0)
    f = nrm(sum(nrm(cen(k + "3") - cen(k + "1")) for k in ("index", "middle", "ring", "pinky")))
    t = cen("index1") - cen("pinky1"); t = nrm(t - f * (t @ f))
    d0 = np.cross(t, f) if side == "L" else np.cross(f, t); d0 = nrm(d0)
    info[side] = {"c": cen("middle2").tolist(), "d": d0.tolist(), "f": f.tolist(), "t": t.tolist(), "thumb": cen("thumb3").tolist()}
    for k in ("index", "middle", "ring", "pinky", "thumb"):
        P3 = co[Wg[k + "3." + side]]; c3 = P3.mean(0); c2 = cen(k + "2")
        FB = finger_bvh([k + "2." + side, k + "3." + side])
        a = nrm(c3 - c2)
        for _ in range(3):                                      # ось фаланги: центры ближней и дальней половин
            pr_ = (P3 - c3) @ a; md = np.median(pr_); a = nrm(P3[pr_ > md].mean(0) - P3[pr_ <= md].mean(0))
        if k == "thumb":
            ang = math.radians(TH_TILT); dd = d0 * math.cos(ang) + t * math.sin(ang)
        else: dd = d0
        d = nrm(dd - a * (dd @ a)); l = np.cross(d, a)
        tip_pt = P3[np.argmax(P3 @ a)]; ref = c3
        if os.environ.get('N_DBG'): print('   init', side, k, 'a', a.round(3), 'proj pct', np.percentile((P3 - c3) @ a, [0, 25, 50, 75, 100]).round(4) * 1e3, 'd', d.round(2))
        def station(sb):                                         # сечение пальца в sb метрах от кончика: центр, верх, низ, ширина
            base = ref + a * ((tip_pt - ref) @ a - sb)
            hl_ = cast(base + l * 0.03, -l); hr_ = cast(base - l * 0.03, l)
            if hl_ is None or hr_ is None:
                print("   station miss", side, k, "sb %.1f mm" % (sb * 1e3), "base off axis %.1f mm" % (np.linalg.norm((base - c3) - a * ((base - c3) @ a)) * 1e3), "tip-c3 %.1f" % (((tip_pt - c3) @ a) * 1e3)); raise SystemExit
            cc = base + l * (((hl_ + hr_) / 2 - base) @ l)
            hu_ = cast(cc + d * 0.03, -d); hd_ = cast(cc - d * 0.03, d)
            return cc, hu_, hd_, float((hl_ - hr_) @ l)
        for _ in range(8):                                       # посадочная система координат ногтя: по спинке фаланги
            cc, hu_, hd_, wd_ = station(0.009); du = 0.30 * wd_
            p1 = cast(cc + l * du + d * 0.03, -d); p2 = cast(cc - l * du + d * 0.03, -d)
            tl = math.atan2((p1 - p2) @ d, (p1 - p2) @ l)        # наклон поперёк -> поворот вокруг оси
            d = nrm(d * math.cos(tl) - l * math.sin(tl)); l = np.cross(d, a)
            cA, uA, _, _ = station(0.0055); cB, uB, _, _ = station(0.0135)
            vt = uA - uB; vc = cA - cB                           # ось: вдоль спинки и по средней линии пальца
            an = nrm(a * (vt @ a) + d * (vt @ d) + l * (vc @ l)); a = nrm(a + 0.6 * (an - a))
            d = nrm(d - a * (d @ a)); l = np.cross(d, a)
            cc, hu_, hd_, wd_ = station(0.009); ref = (hu_ + hd_) / 2
            tp = cast((hu_ + hd_) / 2 + a * 0.04, -a)
            if tp is not None: tip_pt = tp
            if os.environ.get('N_DBG'): print('     it', side, k, 'tip-c3 %.1f mm' % (((tip_pt - c3) @ a) * 1e3), 'tilt %.1f' % math.degrees(tl), 'w %.1f' % (wd_ * 1e3), 'a', a.round(3))
        cc, hu, hd, wF = station(0.009); tF = float((hu - hd) @ d)
        w = 0.76 * wF; Lb = 1.14 * w; Lf = 0.50 * w
        ry = 0.40 * w; rc = 0.17 * w                              # скругление у кутикулы и уголки свободного края
        O = hu + a * ((tip_pt - hu) @ a)                            # s=0 у кончика пальца, u=0 на средней линии, h=0 на спинке
        def hs(s_, u_):
            hp = cast(O + a * s_ + l * u_ + d * 0.03, -d); return np.nan if hp is None else (hp - O) @ d
        # посадочная поверхность: гладкая аппроксимация кожи на ложе
        Sg, Ug = np.meshgrid(np.linspace(-Lb, -0.002, 17), np.linspace(-0.5 * w, 0.5 * w, 13), indexing="ij")
        Hg = np.array([[hs(s_, u_) for s_, u_ in zip(rs, ru)] for rs, ru in zip(Sg, Ug)]); ok = np.isfinite(Hg)
        ok &= ~((Sg > -0.3 * Lb) & (np.abs(Ug) > 0.30 * w))      # у кончика палец скругляется — уголки ногтя там свободны
        sv, uv_, hv = Sg[ok], Ug[ok], Hg[ok]
        def basis(s_, u_, with_ss=True):
            sc_ = np.clip(s_, -Lb, 0.0)
            cols = [np.ones_like(s_), s_, u_, u_ * u_, sc_ * u_, sc_ * u_ * u_, u_ ** 3, u_ ** 4, sc_ * u_ ** 4, sc_ * u_ ** 3, sc_ * sc_ * u_ * u_]
            return np.stack(cols + ([s_ * s_] if with_ss else []), -1)
        cf = np.linalg.lstsq(basis(sv, uv_), hv, rcond=None)[0]; css = float(np.clip(cf[-1], -18.0, 0.0))
        cf = np.linalg.lstsq(basis(sv, uv_, False), hv - css * sv * sv, rcond=None)[0]
        skin_fit = lambda s_, u_: basis(np.asarray(s_, float), np.asarray(u_, float), False) @ cf + css * np.asarray(s_, float) ** 2
        res = skin_fit(sv, uv_) - hv
        # поправка по фактической коже (сглаженная) — чтобы кромки сели точно
        Rg = np.where(ok, Hg - skin_fit(Sg, Ug), 0.0).astype(np.float32); Wg_ = ok.astype(np.float32)
        Rg = cv2.GaussianBlur(Rg, (0, 0), 0.8) / np.maximum(cv2.GaussianBlur(Wg_, (0, 0), 0.8), 1e-3); Rg[cv2.GaussianBlur(Wg_, (0, 0), 0.8) < 0.05] = 0
        def corr(s_, u_):
            fs = np.clip((s_ + Lb) / (Lb - 0.002) * 16, 0, 16); fu = np.clip((u_ + 0.5 * w) / w * 12, 0, 12)
            i0, j0 = min(int(fs), 15), min(int(fu), 11); ts, tu = fs - i0, fu - j0
            r = Rg[i0, j0] * (1 - ts) * (1 - tu) + Rg[i0 + 1, j0] * ts * (1 - tu) + Rg[i0, j0 + 1] * (1 - ts) * tu + Rg[i0 + 1, j0 + 1] * ts * tu
            return float(r) * float(sm((-0.18 * Lb - s_) / (0.14 * Lb)))
        GC, GE = 0.00042, 0.00006                               # купол: центр 0.40 мм над кожей, боковые кромки утоплены на 0.06 мм
        def half_w(s_):
            if s_ < -Lb + ry: hw = 0.5 * w * math.sqrt(max(1 - ((-Lb + ry - s_) / ry) ** 2, 0))
            elif s_ > Lf - rc: hw = 0.5 * w - rc + math.sqrt(max(rc * rc - (s_ - (Lf - rc)) ** 2, 0))
            else: hw = 0.5 * w
            return hw * (1 - 0.035 * sm((s_ + 0.2 * Lb) / (Lf + 0.2 * Lb)))   # едва заметное сужение к свободному краю
        def plate(s_, u_):
            hb = max(half_w(min(s_, Lf - rc)), 1e-6); q = min(abs(u_) / hb, 1.0)
            return float(skin_fit(s_, u_)) + corr(s_, u_) + GE + (GC - GE) * (hb / (0.5 * w)) * (1 - q * q)
        NU = 21; base_i = len(V)
        s_list = np.concatenate([-Lb + ry * (1 - np.cos(np.linspace(0.06, 1, 12) * math.pi / 2)), np.linspace(-Lb + ry, Lf - rc, 26)[1:], Lf - rc + rc * np.sin(np.linspace(0, 1, 12)[1:] * math.pi / 2)])
        NS = len(s_list); gc_, ge_, gall = [], [], []
        for s_ in s_list:
            hw = half_w(s_)
            for i in range(NU):
                xi = -1 + 2 * i / (NU - 1); u_ = hw * xi
                h = plate(s_, u_)
                V.append(O + a * s_ + l * u_ + d * h); UV.append((u_ / (0.5 * w), s_ / w))
                if s_ < -0.3 * Lb:
                    g_ = h - hs(s_, u_)
                    if np.isfinite(g_):
                        gall.append(g_)
                        if s_ > -Lb + ry: (gc_ if abs(xi) < 0.35 else ge_ if abs(xi) > 0.95 else []).append(g_)
        up_ = max(0.0, 0.00005 - min(gall))                      # ни одна точка пластины не уходит под кожу
        for i in range(base_i, len(V)): V[i] = V[i] + d * up_
        gc_ = [g + up_ for g in gc_]; ge_ = [g + up_ for g in ge_]
        flip = np.cross(l, a) @ d < 0
        for j in range(NS - 1):
            for i in range(NU - 1):
                q = [base_i + j * NU + i, base_i + j * NU + i + 1, base_i + (j + 1) * NU + i + 1, base_i + (j + 1) * NU + i]
                F.append(q if not flip else q[::-1])
        info[side][k] = {"O": O.tolist(), "a": a.tolist(), "d": d.tolist(), "l": l.tolist(), "w": w, "Lb": Lb, "Lf": Lf}
        print("%s %-6s палец ш %.1f т %.1f | ноготь ш %.1f ложе %.1f край %.1f мм | посадка: откл. кожи ср %.2f макс %.2f мм; зазор центр %.2f..%.2f, кромка %.2f..%.2f мм, подъём %.2f" % (side, k, wF * 1e3, tF * 1e3, w * 1e3, Lb * 1e3, Lf * 1e3, np.sqrt((res ** 2).mean()) * 1e3, np.abs(res).max() * 1e3, min(gc_) * 1e3, max(gc_) * 1e3, min(ge_) * 1e3, max(ge_) * 1e3, up_ * 1e3))
nm = bpy.data.meshes.new("nails"); nm.from_pydata([tuple(v) for v in V], [], F); nm.update()
uvl = nm.uv_layers.new(name="UVMap")
for lp in nm.loops: uvl.data[lp.index].uv = UV[lp.vertex_index]
for p in nm.polygons: p.use_smooth = True
no = bpy.data.objects.new("nails", nm); bpy.context.scene.collection.objects.link(no)
# нормали наружу (от пальца)
bm = bmesh.new(); bm.from_mesh(nm); bm.normal_update()
so = no.modifiers.new("solid", "SOLIDIFY"); so.thickness = 0.00042; so.offset = -1.0 if True else 1.0
sub = no.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
bm.free()
# материал: розовая основа + белый край с «улыбкой», глянцевое покрытие
m = bpy.data.materials.new("nail_french"); m.use_nodes = True; nt = m.node_tree; nd = nt.nodes; lk = nt.links
bs = nd["Principled BSDF"]
uvn = nd.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"; sep = nd.new("ShaderNodeSeparateXYZ"); lk.new(uvn.outputs[0], sep.inputs[0])
sq = nd.new("ShaderNodeMath"); sq.operation = "MULTIPLY"; lk.new(sep.outputs[0], sq.inputs[0]); lk.new(sep.outputs[0], sq.inputs[1])      # U^2
S0 = float(os.environ.get("N_S0", "0.17")); SD = float(os.environ.get("N_SD", "0.13"))
ma = nd.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; lk.new(sq.outputs[0], ma.inputs[0]); ma.inputs[1].default_value = SD; lk.new(sep.outputs[1], ma.inputs[2])  # V + SD*U^2
mr = nd.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; lk.new(ma.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = S0 - 0.008; mr.inputs[2].default_value = S0 + 0.008
mix = nd.new("ShaderNodeMix"); mix.data_type = "RGBA"; lk.new(mr.outputs[0], mix.inputs[0])
def lin(c): return tuple(((x / 255) / 12.92 if x / 255 < 0.04045 else ((x / 255 + 0.055) / 1.055) ** 2.4) for x in c) + (1,)
PINK = [float(x) for x in os.environ.get("N_PINK", "236,188,180").split(",")]; WHITE = [float(x) for x in os.environ.get("N_WHITE", "246,244,242").split(",")]
mix.inputs[6].default_value = lin(PINK); mix.inputs[7].default_value = lin(WHITE)
lk.new(mix.outputs[2], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.16
for nme, val in (("Coat Weight", 1.0), ("Coat Roughness", 0.04), ("Subsurface Weight", 0.0)):
    if nme in bs.inputs: bs.inputs[nme].default_value = val
nm.materials.append(m)
json.dump(info, open(S + "nw/nails.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=S + DST); print("saved nails ->", DST, "verts", len(V))
