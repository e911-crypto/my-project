# внутренняя поверхность кузова: лучи сверху и вбок, координаты машины (x влево, y вверх, z вперёд), кузов опущен
import bpy, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ['R']+'/v23/game_lt2.blend')
o=bpy.data.objects['body_struct@561-83-88200@T3110-094001.001']; me=o.data; me.calc_loop_triangles(); M=o.matrix_world
B=BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles])
hit=lambda p,d:(lambda r:None if r[0] is None else r[0])(B.ray_cast(Vector((p[0],-p[2],p[1])),Vector((d[0],-d[2],d[1]))))
print('пол: y по x при разных z')
xs=[-2.6,-2.4,-2.2,-2,-1.5,-1,-.5,0,.5,1,1.5,2,2.2,2.4,2.6]
print('   z   ',' '.join('%6.2f'%x for x in xs))
for z in np.arange(-5.2,4.5,0.5): print('%6.2f '%z,' '.join('%6.2f'%(h.z) if (h:=hit((x,9,z),(0,-1,0))) else '  --  ' for x in xs))
print('борта: x изнутри на высотах')
for z in (-5,-4,-3,-2,-1,0,0.8,1.5): print('%5.1f'%z,' '.join('y%.1f:%s'%(y,'%.2f'%h.x if (h:=hit((0,y,z),(1,0,0))) else '--') for y in (2.9,3.2,3.5,3.8,4.1,4.4)))
print('передняя стенка: z на высотах',[(y,round(-h.y,2)) for y in (2.6,2.9,3.2,3.6,4,4.4,4.8) if (h:=hit((0.3,y,-1),(0,0,1)))])
