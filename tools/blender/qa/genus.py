import bpy, bmesh, os
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.startswith("exhaust_manifold"): continue
    bm=bmesh.new(); bm.from_mesh(o.data)
    V,E,F=len(bm.verts),len(bm.edges),len(bm.faces)
    # компоненты
    seen=set(); comps=0
    for f in bm.faces:
        if f.index in seen: continue
        comps+=1; st=[f]; seen.add(f.index)
        while st:
            g=st.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
    nb=sum(1 for e in bm.edges if e.is_boundary); nm=sum(1 for e in bm.edges if not e.is_manifold)
    chi=V-E+F
    print("G", o.name, "comps",comps,"chi",chi,"genus_if1",(2*comps-chi)/2,"bnd",nb,"nonman",nm)
