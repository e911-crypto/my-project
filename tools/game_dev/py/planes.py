# planes.py <glb> <ось 0|1|2> <от> <до> — плоскости, перпендикулярные оси: место, площадь, материал, рамка
import bpy, sys, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1]); ax=int(sys.argv[2]); a,b=float(sys.argv[3]),float(sys.argv[4]); D={}
for o in bpy.context.scene.objects:
    if o.type!="MESH": continue
    me=o.data; n=len(me.vertices); V=np.empty(n*3); me.vertices.foreach_get("co",V); V=V.reshape(-1,3); M=np.array(o.matrix_world); V=V@M[:3,:3].T+M[:3,3]; V=np.stack([V[:,0],V[:,2],-V[:,1]],1); me.calc_loop_triangles()
    for t in me.loop_triangles:
        p=V[list(t.vertices)]; q=p[:,ax]
        if np.ptp(q)>.002 or not a<=q.mean()<=b: continue
        c=np.cross(p[1]-p[0],p[2]-p[0])[ax]/2; k=(round(q.mean(),3),"+" if c>0 else "-",me.materials[t.material_index].name if me.materials else "-"); e=D.setdefault(k,[0,p.min(0),p.max(0)]); e[0]+=abs(c); e[1]=np.minimum(e[1],p.min(0)); e[2]=np.maximum(e[2],p.max(0))
for k,e in sorted(D.items(),key=lambda x:-x[1][0])[:25]: print(k,"%.1f м²"%e[0],e[1].round(2),e[2].round(2))
