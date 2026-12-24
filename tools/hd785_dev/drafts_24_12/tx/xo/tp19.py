import bpy,bmesh,os,glob,time,numpy as np
import hd785_frame_v3 as F, hd785_frame_dims as D
C=os.environ["V3_CACHE"]
real=F.cached
def cached(tag,mk):
    f=sorted(glob.glob(C+"/%s_1f3c4b5ca618.npz"%tag))[-1]; d=np.load(f); V=d["V"]; Q=d["F"]; bm=bmesh.new(); vs=[bm.verts.new(p) for p in V.tolist()]
    for q in Q.tolist(): bm.faces.new([vs[i] for i in q if i>=0])
    bm.normal_update(); return bm
F.cached=cached
op=F.put
def put(bm,body,sx,tag,want=None,drill=(),spot=()):
    t=time.time()
    try: op(bm,body,sx,tag,want,drill,spot)
    except AssertionError as e: print("ОТКАЗ",e)
    print(tag,sx,round(time.time()-t,1),"c")
F.put=put
names=[n for n in dir(F)]
b=bmesh.new()
try: F.weldment(b)
except Exception as e: import traceback; traceback.print_exc()
