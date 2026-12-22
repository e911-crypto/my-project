import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import sys, json, math; pass
import bpy
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath="full.blend"); J={}; mem={}
mc=lambda v:Vector((v.x,v.z,-v.y))
for o in bpy.data.objects:
    if o.get("node"): mem.setdefault(o["node"],[]).append(o)
    if o.get("joint"): j=json.loads(o["joint"]); J[j["node"]]=j
def nm(d):
    s=[]
    for v,p,m in ((d.x,"влево","вправо"),(d.y,"вверх","вниз"),(d.z,"вперёд","назад")):
        if abs(v)>0.25*d.length: s.append("%s%.0f"%(p if v>0 else m,abs(v)*1000))
    return " ".join(s)
seen=set()
for n,j in J.items():
    key="".join(c for c in n if not c.isdigit())
    if key in seen and ("vent" in n or "grille" in n or "radio_p" in n): continue
    seen.add(key)
    P=[mc(o.matrix_world@v.co) for o in mem[n] for v in o.data.vertices]; a=Vector(j["axis"]); c=Vector(j["pivot"])
    out=[]
    for v in (j["min"],j["max"]):
        if not v: continue
        if j["kind"]=="lin": out.append("%g: %s"%(v,nm(a*v)))
        else:
            r=[(p-c)-a*(p-c).dot(a) for p in P]; f=max(range(len(P)),key=lambda i:r[i].length) ; q=r[f]; R=Matrix.Rotation(math.radians(v if abs(v)<100 else math.copysign(30,v)),3,a); out.append("%g: [%s] → %s"%(v,nm(q),nm(R@q-q)))
    print("%-26s %s | %s"%(n," ; ".join(out),j["func"][:70]))
