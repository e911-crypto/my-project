import bpy, bmesh, sys, time
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
import mlib; M=mlib.std_mats(); import hd785_hyd_accum as A, hd785_hyd_lib as H, hd785_frame_dims as FD
nh = "nohose" in sys.argv; out=sys.argv[1]
if nh: A.hoses_R=lambda *a,**k: []
for nm,f in (("hyd_accum_L",A.build_accum_L),("hyd_accum_R",A.build_accum_R)):
    if nm[-1] not in sys.argv[2]: continue
    C=bpy.data.collections.new(nm); bpy.context.scene.collection.children.link(C); t=time.time(); f(C,M); bpy.context.view_layer.update()
    print(nm,len(C.objects),"%.0f c"%(time.time()-t),"масса %.0f"%sum(o.get("mass",0) for o in C.objects),flush=True)
    for o in C.objects:
        b=bmesh.new(); b.from_mesh(o.data); bd=sum(e.is_boundary for e in b.edges); nmn=sum(not e.is_manifold for e in b.edges); v=b.calc_volume(signed=True); b.free()
        if bd or nmn or v<=0: print("  СЕТКА",o.name,"края",bd,"немногообр",nmn,"объём %.1f см3"%(v*1e6))
    for o in C.objects:
        if any(k in o.name for k in ("bracket@","cover@","tube@","charge","block@","joint")) or "accum" in o.name:
            c=[o.matrix_world@v.co for v in o.data.vertices]; r=[(min(p[i] for p in c),max(p[i] for p in c)) for i in range(3)]
            print("  %-44s x %.3f…%.3f  z %.3f…%.3f  y %.3f…%.3f"%(o.name[:44],r[0][0],r[0][1],-r[1][1],-r[1][0],r[2][0],r[2][1]))
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
