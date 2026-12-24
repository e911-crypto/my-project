import bpy,os,sys,re,collections,time
import numpy as np, bmesh
sys.path.insert(0,'/home/user/my-project/tools/blender'); os.environ['NORENDER']='1'
R=os.environ['R']; t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
import hd785_fenders as FE, hd785_deck as DK, hd785_frame_v3 as FV, mlib
C={n:bpy.data.collections.new(n) for n in ('guards','deck','tab')}
for c in C.values(): bpy.context.scene.collection.children.link(c)
M=mlib.std_mats() if hasattr(mlib,'std_mats') else {}
import hd785_ext_lib as X; X.mats(M)
for s in (1,-1): FE.build(C['guards'],M,s)
DK.rear_supports(C['deck'],M)
bm=bmesh.new(); FV.arm_tabs(bm); me=bpy.data.meshes.new('frame_tabs'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('frame_tabs',me); C['tab'].objects.link(o)
bpy.context.view_layer.update(); n=0; bad=0; cnt=collections.Counter()
for cn,c in C.items():
    for o in c.objects:
        if o.type!='MESH': continue
        o['coll']=cn; b=bmesh.new(); b.from_mesh(o.data); e=sum(len(q.link_faces)!=2 for q in b.edges); v=b.calc_volume(); b.free(); p=o.name.split('@'); cnt[(re.sub(r'\.\d+$','',p[2]) if len(p)>2 else '', p[1] if len(p)>1 else p[0])]+=1; n+=1
        if e or v<=0: bad+=1; print('ДЕФЕКТ',o.name,'рёбер',e,'объём',v)
        if not re.search('bolt|wash|nut|clip|cap@|band|stud',o.name):
            q=np.array([(o.matrix_world@w.co)[:] for w in o.data.vertices]); q=np.c_[q[:,0],q[:,2],-q[:,1]]; print('%-46s x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f  %.1f кг'%((o.name[:46],)+tuple(np.c_[q.min(0),q.max(0)].ravel())+(o.get('mass',0),)))
for k in sorted(cnt): 
    if 'M3210' in k[0]: print(k,cnt[k])
print('ДЕТАЛЕЙ',n,'ДЕФЕКТНЫХ',bad,'%.0f с'%(time.time()-t0)); bpy.ops.wm.save_as_mainfile(filepath=R+'/tx/fnd/fnd.blend')
