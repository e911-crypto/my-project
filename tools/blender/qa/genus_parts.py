"""Род поверхности произвольных деталей: BLEND=файл.blend PREFIX=ступица,крышка python3 genus_parts.py
Для каждого меша с именем на PREFIX: компоненты связности, род (2·компонент − χ)/2 для замкнутой поверхности, граничные и non-manifold рёбра.
Сравнивать с ожидаемым по таблице размеров (сквозные отверстия + каналы; глухие отверстия род не меняют)."""
import bpy, bmesh, os
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
PF = tuple(p for p in os.environ.get("PREFIX", "").split(",") if p)
for o in bpy.data.objects:
    if o.type != 'MESH' or (PF and not o.name.startswith(PF)): continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    V, E, F = len(bm.verts), len(bm.edges), len(bm.faces)
    seen = set(); comps = 0
    for f in bm.faces:
        if f.index in seen: continue
        comps += 1; st = [f]; seen.add(f.index)
        while st:
            g = st.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
    nb = sum(1 for e in bm.edges if e.is_boundary); nm = sum(1 for e in bm.edges if not e.is_manifold)
    print("G", o.name[:40], "comps", comps, "chi", V - E + F, "genus", (2 * comps - (V - E + F)) / 2, "bnd", nb, "nonman", nm)
    bm.free()
