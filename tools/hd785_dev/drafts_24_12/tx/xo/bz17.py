import bpy, os
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/cw.blend") as (a,b): b.objects=[n for n in a.objects if "M3110-028001" in n and ("01010-81230" in n or "09415-03614" in n or "81142" in n)]
for o in b.objects:
    v=[(q.co.x,q.co.z,-q.co.y) for q in o.data.vertices]; print("Б17",o.name,[(round(min(p[i] for p in v),3),round(max(p[i] for p in v),3)) for i in range(3)])
