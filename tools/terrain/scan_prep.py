# namaqualand_cliff_02 → шесть кусков в натуральную величину; торцы уходят внутрь откоса (UV+8 — признак торца: красится по осям мира); три подробности
import bpy,bmesh,os,json,sys,numpy as np,mathutils as mu
OUT=os.environ['S']+'/merge/game/assets/scan'; a='namaqualand_cliff_02'; info={}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'src/{a}/{a}.gltf'); o=[q for q in bpy.data.objects if q.type=='MESH'][0]
bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); o.data.materials.clear()
P=np.array([v.co for v in o.data.vertices]); lo,hi=P.min(0),P.max(0); print('РАЗМЕР',lo.round(2),hi.round(2),flush=True)
for k,(u0,u1) in enumerate([(0,.30),(.24,.52),(.50,.78),(.72,1),(.12,.50),(.46,.90)]):
    me=o.data.copy(); bm=bmesh.new(); bm.from_mesh(me)
    for co,no in (((lo[0]+(hi[0]-lo[0])*u0-0.01,0,0),(-1,0,0)),((lo[0]+(hi[0]-lo[0])*u1+0.01,0,0),(1,0,0))): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=no,clear_outer=True)
    # мелкие отдельные лоскуты убрать
    seen=set(); isl=[]
    for f in bm.faces:
        if f in seen: continue
        st=[f]; seen.add(f); g=[]
        while st:
            q=st.pop(); g.append(q)
            for e in q.edges:
                for w in e.link_faces:
                    if w not in seen: seen.add(w); st.append(w)
        isl.append(g)
    big=max(len(g) for g in isl); bmesh.ops.delete(bm,geom=[f for g in isl if len(g)<big*0.02 for f in g],context='FACES')
    ar=sum(f.calc_area() for f in bm.faces); nm=mu.Vector((0,0,0)); ce=mu.Vector((0,0,0))
    for f in bm.faces: w=f.calc_area(); nm+=f.normal*w; ce+=f.calc_center_median()*w
    nm/=ar; ce/=ar; nn=nm.normalized(); uv=bm.loops.layers.uv.active; bd=[e for e in bm.edges if e.is_boundary]
    r=bmesh.ops.extrude_edge_only(bm,edges=bd); bmesh.ops.translate(bm,verts=[v for v in r['geom'] if isinstance(v,bmesh.types.BMVert)],vec=-nn*3.2)
    for f in [q for q in r['geom'] if isinstance(q,bmesh.types.BMFace)]:
        for l in f.loops: l[uv].uv=(8.5,0.5)
    bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free(); me.transform(mu.Matrix.Translation(-ce))
    base=bpy.data.objects.new(f'cliff_{k}',me); bpy.context.collection.objects.link(base); t=len(me.polygons); g=lambda v:[round(float(v[0]),3),round(float(v[2]),3),round(-float(v[1]),3)]
    V=np.array([v.co for v in me.vertices]); front=V[(V@np.array(nn))>-2.0]; info[f'cliff_{k}']={'n':g(nn),'lo':g(front.min(0)),'hi':g(front.max(0)),'area':round(ar,1),'tris':[]}
    for lv,n in enumerate((42000,7000,1100)):
        q=base.copy(); q.data=me.copy(); q.name=f'cliff_{k}_l{lv}'; bpy.context.collection.objects.link(q); bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); bpy.context.view_layer.objects.active=q
        if t>n: m=q.modifiers.new('d','DECIMATE'); m.ratio=n/t; bpy.ops.object.modifier_apply(modifier='d')
        info[f'cliff_{k}']['tris'].append(len(q.data.polygons)); bpy.ops.export_scene.gltf(filepath=f'{OUT}/cliff_{k}_l{lv}.glb',use_selection=True,export_format='GLB',export_materials='NONE',export_yup=True)
    print('СКАН',k,info[f'cliff_{k}'],flush=True)
json.dump(info,open('info4.json','w'),indent=1)
