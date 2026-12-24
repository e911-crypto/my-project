# удлинить 2 бобышки головы стойки в готовой раме (так же, как в модуле): наружный торец на 10 мм назад
import bpy,os,math,bmesh,numpy as np
import hd785_frame_dims as D
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/frame_b15/frame_v3.blend"); bpy.context.preferences.filepaths.save_version=0
o=bpy.data.objects["frame_v3"]; me=o.data; vol=lambda: (lambda b:(b.from_mesh(me),b.calc_volume(),b.free())[1])(bmesh.new()); v0=vol(); n=0; zs=set()
M=o.matrix_world
for v in me.vertices:
    p=M@v.co
    for x,y in D.HEAD_CLIPS:
        if math.hypot(p.x-x,p.z-y)<0.0102 and 4.262<-p.y<4.279: v.co=M.inverted()@(p+type(p)((0,0.010,0))); n+=1; zs.add(round(-p.y,4))
me.update(); v1=vol(); print("ИТОГ вершин",n,"торец был",sorted(zs),"объём +%.2f см3, ожидалось %.2f"%((v1-v0)*1e6,2*math.pi*(1.0**2-0.42**2)*1.0))
bpy.ops.wm.save_as_mainfile(filepath=R+"/frame_b15/frame_v3b.blend",compress=True)
