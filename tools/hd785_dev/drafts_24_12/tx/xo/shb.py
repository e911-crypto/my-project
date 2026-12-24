import bpy, os, numpy as np
R=os.environ["R"]
for f in ("/tx/fx/rad.blend","/show/show_v15.blend"):
    with bpy.data.libraries.load(R+f) as (a,b): b.objects=[n for n in a.objects if n.startswith("shroud@561-03-81411") or n.startswith("net@561-03-841")]
    for o in b.objects:
        v=np.array([(o.matrix_basis@q.co)[:] for q in o.data.vertices]); print(f[-14:],o.name[:32],v.min(0).round(3),v.max(0).round(3))
