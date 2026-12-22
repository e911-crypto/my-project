"""Komatsu HD785-7 — жгуты, провода и кабели по готовым трассам (22.12.2026). Трассы, места скоб и опорные поверхности посчитаны заранее трассировщиком по облаку точек
сцены (зазор до деталей ≥ 6 мм, прижатие к корпусам) и лежат в tools/blender/data/el_routes.json; здесь только построение деталей.

Группа в файле: {pn, fig, name, clip: серия скоб, nets: {имя: {R, p: [ось, м, оси машины], clips: [{c, t, n, sd, h, on}], end: вид разъёма, d: ось разъёма}}}.
Скоба ставится на прилив (бобышку) опорной детали: высота = расстояние до поверхности; прилив входит в опору на 6 мм (точность облака ± 4 мм) и помечен «(прилив)» —
в каталоге это резьбовые бобышки самих корпусов. Список приливов для переноса в опорные детали — функция bosses().
Строение жгута: гофрированная трубка, внутри пучок проводов; у одиночного провода — жила и изоляция."""
import json
import math
import os
import sys

from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_lib as E  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
from hd785_el_lib import new, obj  # noqa: E402
from hd785_ext_lib import circ, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "el_routes.json")
SER = {"600-051": ([6, 8, 10, 12, 14, 16, 18, 20], "600-051-2%02d0", 0.0012), "04434": ([5, 6, 8, 10, 12, 14, 16, 17, 21, 23, 27, 32], "04434-5%02d10", 0.0012)}


def load(g=None):
    d = json.load(open(DATA, encoding="utf-8")); return d if g is None else d[g]


def clip_pn(ser, r):
    """Номер скобы по диаметру жгута: ближайший больший Ø серии (600-051-2DD0 — DD мм, 04434-5DDbb — DD мм, bb — болт)."""
    D, f, _ = SER[ser]; d = 2000.0 * r; k = next((q for q in D if q >= d - 0.6), D[-1]); return f % k, max(r, k / 2000.0)


def place(c, r):
    """Опорная точка лапки, направление петли и высота прилива по записи скобы."""
    n, t = V(c["n"]).normalized(), V(c["t"]).normalized(); t = (t - n * t.dot(n)).normalized(); e = n.cross(t) * c["sd"]; p = V(c["c"]) - e * (r + E.TCL + 0.0112) - n * (r + E.TCL); return p, n, t, max(0.0, c["h"] - (r + E.TCL))


def plug(coll, M, fig, pn, p, d, kind, up=None):
    """Ответный разъём датчика: p — плоскость стыка, d — наружу (к жгуту). Виды: s2, s3 — герметичная колодка с защёлкой; dt2…dt12 — Deutsch DT; ring — кольцевая клемма."""
    d = V(d).normalized()
    if kind == "ring":
        return []
    if kind.startswith("dt"):
        return E.connector(coll, M, fig, pn, V(p) + d * 0.033, -d, up or (E.EY if abs(d.y) < 0.9 else E.EX), int(kind[2:]), True, "el_grey", "harness_connector")[0]
    n = int(kind[1:]); u, v = E.basis(d, up); w, h = (0.0200, 0.0155) if n == 2 else (0.0230, 0.0170); bm = new()
    X.plate(bm, V(p) + d * 0.0002, u, v, d, rpoly(rect(-w / 2, -h / 2, w / 2, h / 2), 0.004, 4), 0.0220, r=0.0008); X.plate(bm, V(p) + d * 0.0220, u, v, d, rpoly(rect(-w * 0.40, -h * 0.38, w * 0.40, h * 0.38), 0.003, 4), 0.0120, r=0.0010)
    X.plate(bm, V(p) + d * 0.0010 + v * (h / 2 - 0.0002), u, d, v, rpoly(rect(-0.0045, 0.0, 0.0045, 0.0200), 0.0015, 2), 0.0028, r=0.0004); o = obj(coll, M, "sensor_plug", pn, fig, bm, "el_blk", 1300.0); o["pins"] = n; bm = new()
    X.plate(bm, V(p) + d * 0.0060, u, v, d, rpoly(rect(-w / 2 - 0.0008, -h / 2 - 0.0008, w / 2 + 0.0008, h / 2 - 0.0012), 0.0045, 4), 0.0030, [rpoly(rect(-w / 2 + 0.0001, -h / 2 + 0.0001, w / 2 - 0.0001, h / 2 - 0.0020), 0.004, 4)], r=0.0004); return [o, obj(coll, M, "sensor_plug_lock", pn, fig, bm, "el_red", 1300.0)]


def build_group(coll, M, g):
    """Все жгуты группы: оболочка, провода, разъёмы, скобы с болтами и приливы."""
    E.mats(M); G = load(g); fig, pn = G["fig"], G["pn"]; n0 = len(coll.objects); ser = G.get("clip", "04434")
    for name, N in G["nets"].items():
        r = N["R"]; P = [V(p) for p in N["p"]]; col = N.get("color", "el_blk"); npn, nfig = N.get("pn", pn), N.get("fig", fig); a, b = N.get("cut", (0.0, 0.0)); a = max(a, N.get("tee", 0.0))
        if a or b:
            P = E.cut_ends(P, a, b)
        if N.get("mm2"):                                                 # силовой кабель или одиночный провод
            o = E.wire(coll, M, nfig, npn, P, N["mm2"], col, N.get("tag", "cable"))
        else:
            o = E.harness(coll, M, nfig, npn, P, r, tag=N.get("tag", "harness"), color=col, pitch=0.0030 if r < 0.006 else 0.0045 if r < 0.012 else 0.0070, seg=10 if r < 0.006 else 12) or []
        for q in list(coll.objects)[-len(o) if o else 0:] if o else []:
            q["net"] = name
        if N.get("end") and N.get("d"):
            for q in plug(coll, M, nfig, npn, N["p"][-1], N["d"], N["end"]):
                q["electrical"] = name
        for c in N.get("clips", []):
            if not c.get("n"):
                continue
            cpn, rc = clip_pn(ser, r); p, n, t, hb = place(c, rc); L = 0.016; E.clip(coll, M, N.get("cfig", nfig), cpn, p + n * 0.0001, n, t, rc, c["sd"], ("01010-810%02d" % (L * 1000), "01643-31032"), 0.010, L, lining=ser == "04434")
            hn = c["on"].split("@"); bm = new(); sk = c.get("sink", max(0.0060, 0.0135 - hb)); E.boss(bm, p - n * (hb + sk), n, hb + sk, 0.0095, 0.010, depth=min(hb + sk - 0.0010, 0.0160)); o = obj(coll, M, "clip_boss", "(прилив) " + (hn[1] if len(hn) > 1 else hn[0])[:40], nfig, bm, "el_gunmetal", 7200.0); o["host"] = c["on"]
    return list(coll.objects)[n0:]


def bosses(g):
    """Приливы под скобы: (опорная деталь, центр лица прилива, нормаль, высота над поверхностью), м — для переноса в опорные детали."""
    G = load(g); return [(c["on"],) + tuple(place(c, clip_pn(G.get("clip", "04434"), N["R"])[1])[i] for i in (0, 1, 3)) for N in G["nets"].values() for c in N.get("clips", []) if c.get("n")]


def missing(g):
    """Скобы, для которых опоры рядом нет (трасса висит на участке): (жгут, точка)."""
    return [(k, c["c"]) for k, N in load(g)["nets"].items() for c in N.get("clips", []) if not c.get("n")]


def build_eng_L(coll, M):
    return build_group(coll, M, "A6810_L")


def build_eng_R(coll, M):
    return build_group(coll, M, "A6810_R")
