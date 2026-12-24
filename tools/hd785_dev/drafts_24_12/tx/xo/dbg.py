import bpy, os, mlib, traceback
import hd785_ext_lib as X, hd785_radiator as RD
old = RD._sheet
def f(bm, o, eu, ev, poly, t, holes=()):
    try: return old(bm, o, eu, ev, poly, t, holes)
    except AssertionError as e:
        fr = traceback.extract_stack()[-3]
        print("ОШ", e, "строка", fr.lineno, "отверстий", len(holes), "контур", [tuple(round(q, 4) for q in p) for p in poly][:12]); print("   отв.", [[(round(min(p[0] for p in h), 4), round(max(p[0] for p in h), 4), round(min(p[1] for p in h), 4), round(max(p[1] for p in h), 4)) for h in holes]])
        RD._prism_uv(bm, o, eu, ev, RD.Vector(eu).cross(RD.Vector(ev)).normalized(), poly, t, holes)
RD._sheet = f
M = dict(X.mats(mlib.std_mats())); M["ext_yellow"] = M["yellow"]
c = bpy.data.collections.new("cooling"); bpy.context.scene.collection.children.link(c); RD.build_radiator(c, M, chargeair=False)
