import bpy, sys, numpy as np
for src in sys.argv[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(src) as (s,d): d.objects=[n for n in s.objects if 'F3240' in n]; 
    print('==',src.split('/')[-1],len(d.objects))
    for o in sorted(d.objects,key=lambda o:o.name):
        m=np.array(o.matrix_basis); B=np.array([list(c)+[1] for c in o.bound_box])@m.T; mn,mx=B[:,:3].min(0),B[:,:3].max(0)
        print('%-60s z %.3f…%.3f y %.3f…%.3f %d'%(o.name[:60],-mx[1],-mn[1],mn[2],mx[2],len(o.data.polygons)))
