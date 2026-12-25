# вал КПП → главная передача: что стоит у оси x≈0 между z −0,2 и −1,7, полная сцена и игровая копия
import bpy, os, sys, numpy as np
src=sys.argv[1]
with bpy.data.libraries.load(src) as (s,d): d.objects=[n for n in s.objects if any(k in n.lower() for k in ('shaft','yoke','spider','coupling','propel','cardan','flange','tube@','joint'))]
for o in d.objects:
    if o is None or o.type!='MESH': continue
    m=np.array(o.matrix_world) if o.parent is None else np.array(o.matrix_basis); B=np.array([list(c)+[1] for c in o.bound_box])@m.T; mn,mx=B[:,:3].min(0),B[:,:3].max(0); z0,z1=-mx[1],-mn[1]
    if abs((mn[0]+mx[0])/2)<0.12 and z0<0.3 and z1>-1.9 and z1<0.9 and mx[2]<1.9 and (mx[0]-mn[0])<0.6: print('%-52s z %.3f…%.3f y %.3f…%.3f Ø %.3f скрыта %s'%(o.name[:52],z0,z1,mn[2],mx[2],mx[0]-mn[0],o.hide_render))
