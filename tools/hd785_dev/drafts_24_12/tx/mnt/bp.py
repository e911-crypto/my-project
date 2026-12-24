import bpy, os, math, numpy as np
import hd785_tx_case as C, hd785_tx_inner as I
R=os.environ["R"]
def app(f,pat):
    with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=[n for n in a.objects if any(p in n for p in pat)]
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update(); return b.objects
def ctr(o): 
    P=np.array([o.matrix_world@v.co for v in o.data.vertices])*1e3; lo,hi=P.min(0),P.max(0); m=(lo+hi)/2; return lo[0],hi[0],m[2],-m[1]   # u0,u1,v,w
H=sorted([(math.degrees(math.atan2(w,v))%360,math.hypot(v,w),u0,u1) for u0,u1,v,w in (ctr(o) for o in app(R+"/tx/tc/tc.blend",["01010-61655"]))])
F=sorted([(a%360,r) for r,a in C.F_BOLT]); FI=sorted([(f%360,r) for r,f in I.F_BOLT])
for h in H:
    c=min(F,key=lambda q:abs((q[0]-h[0]+180)%360-180)); i=min(FI,key=lambda q:abs((q[0]-h[0]+180)%360-180))
    d=math.dist((h[1]*math.cos(math.radians(h[0])),h[1]*math.sin(math.radians(h[0]))),(c[1]*math.cos(math.radians(c[0])),c[1]*math.sin(math.radians(c[0]))))
    print("ГТР %6.1f° R %.1f u %.1f…%.1f | корпус КПП %6.1f° R %.1f | плита %6.1f° R %.1f | расхождение %.1f"%(*h,*c,*i,d))
for o in app(R+"/tx/case/all3.blend",["6144-11-5630","01010-81055@F3300-008025"]): print(o.name,"u %.1f…%.1f v %.1f w %.1f"%ctr(o))
