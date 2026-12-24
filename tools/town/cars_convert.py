# Машины парковки: приведение к метрам и осям игры (перед — +Z), одна сетка на машину, краска кузова отдельным материалом PAINT
import bpy,sys,os,math,numpy as np
from mathutils import Matrix,Vector
S=os.environ['S']+'/cars/'; OUT=S+'out/'; os.makedirs(OUT,exist_ok=True)
LEN=dict(damas=3.485,nexia=4.48,cruze=4.597,malibu=4.933,logan=4.25,logan2=4.288,duster=4.315,tucson=4.475,sportage=4.44,cx5=4.555,pajero=4.035,passat=4.703,niva=3.74,vaz2106=4.166,octavia=4.659)
for n in sys.argv[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=S+f'src/{n}.glb'); sc=bpy.context.scene; bpy.context.view_layer.update()
    obs=[o for o in sc.objects if o.type=='MESH' and len(o.data.polygons)]
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.make_single_user(object=True,obdata=True); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; me=o.data
    for a in [a.name for a in me.color_attributes]: me.color_attributes.remove(me.color_attributes[a])
    V=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); lo,hi=V.min(0),V.max(0); d=hi-lo; ax=0 if d[0]>d[1] else 1; k=LEN[n]/d[ax]
    M=Matrix.Rotation(math.pi/2 if ax==0 else 0,4,'Z')@Matrix.Scale(k,4)@Matrix.Translation(Vector((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2]))); me.transform(M); me.update()
    tr=sum(len(p.vertices)-2 for p in me.polygons)
    if tr>95000:
        m=o.modifiers.new('d','DECIMATE'); m.ratio=90000/tr; bpy.ops.object.modifier_apply(modifier='d')
    ar={}; 
    for p in me.polygons: ar[p.material_index]=ar.get(p.material_index,0)+p.area
    inf=[]
    for i,mt in enumerate(me.materials):
        if mt is None: continue
        b=next((q for q in mt.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None) if mt.node_tree else None
        c=[round(float(v),2) for v in b.inputs['Base Color'].default_value[:3]] if b else None; tx=bool(b and b.inputs['Base Color'].links); al=round(float(b.inputs['Alpha'].default_value),2) if b else 1
        inf.append((round(ar.get(i,0),1),mt.name[:22],c,'T' if tx else '',al))
    inf.sort(reverse=True)
    for im in bpy.data.images:
        if im.size[0]>2048: im.scale(2048,int(2048*im.size[1]/im.size[0]))
    dims=[round(float(v),2) for v in np.ptp(np.array([v.co for v in me.vertices]),axis=0)]
    print('МАШИНА',n,'граней',tr,'→',len(me.polygons),'размеры',dims,'\n   ',inf[:9],flush=True)
    o.name=n; bpy.ops.export_scene.gltf(filepath=OUT+n+'.glb',use_selection=True,export_format='GLB',export_image_format='AUTO',export_yup=True,export_tangents=False)
