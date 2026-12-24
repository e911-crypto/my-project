"""v21 одним открытием: список имён, вырез у верха правой стойки, масса рамы."""
import bpy,os,time
from mathutils import Vector
R=os.environ['R']; t=time.time(); bpy.ops.wm.open_mainfile(filepath=R+'/show/show_v21.blend'); M=[o for o in bpy.data.objects if o.type=='MESH']
open(R+'/show/names_v21.txt','w').write('\n'.join(sorted(o.name for o in M))+'\n'); print('имён',len(M),'%.0f с'%(time.time()-t))
lo,hi=(-1.62,-3.15,2.30),(-0.98,-2.55,3.05)      # Blender: X, -Z, Y
def near(o):
    q=[o.matrix_world@Vector(c) for c in o.bound_box]; return all(min(p[k] for p in q)<hi[k] and max(p[k] for p in q)>lo[k] for k in range(3))
K=[o for o in M if near(o)]; f=[o for o in M if o.name.startswith('frame_weldment')][0]; print('рядом',len(K),'рама',f.name,f['mass'],f.get('clip_pad_r'),f.get('fender_tab'))
S=set(K)|{f}; bpy.data.batch_remove([o for o in bpy.data.objects if o not in S]); bpy.data.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=R+'/tx/clip/cut.blend',compress=False); print('%.0f с'%(time.time()-t)); print(*sorted(o.name for o in K),sep='\n')
