import bpy,re,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/w520/show/chas.blend')
fr=bpy.data.objects['frame_weldment']; me=fr.data; V=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); T=BVHTree.FromPolygons(V.tolist(),[tuple(p.vertices) for p in me.polygons])
seen={}
for o in bpy.data.objects:
    if o.type!='MESH' or not re.search(r'D0100-016007|H0100-011029A|H0100-011001B|D0100-016001A',o.name): continue
    b=[o.matrix_world@v.co for v in o.data.vertices]; b=b[::max(1,len(b)//400)]; d=min(T.find_nearest(p)[3] for p in b); lo=[min(p[i] for p in b) for i in range(3)]; hi=[max(p[i] for p in b) for i in range(3)]
    if re.search('bracket|bolt_through|cushion|^hydtank@|^fueltank@|trunn|cradle|block',o.name): print(o.name[:62].ljust(62),'зазор до рамы %.1f'%(d*1e3),'x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f'%(lo[0],hi[0],lo[2],hi[2],-hi[1],-lo[1]))
