# проба частей рамы без отливок: стойки, бампер, фланцы; отверстия, открытые рёбра, габарит
import bpy, bmesh, sys
from mathutils import Vector
import hd785_frame_v3 as F, hd785_frame_dims as D
bpy.ops.wm.read_factory_settings(use_empty=True)
def rep(n,bm):
    o=sum(1 for e in bm.edges if len(e.link_faces)!=2); P=[v.co for v in bm.verts]
    print('%-10s вершин %d открытых %d V %.5f z %.3f…%.3f'%(n,len(bm.verts),o,bm.calc_volume(),min(-p.y for p in P),max(-p.y for p in P)),flush=True)
F._exterior()
for sx in (1,-1):
    m=bmesh.new(); F.post(m,sx); rep('стойка %+d'%sx,m)
m=bmesh.new(); F.tapped(m,F.flanges,F.ARM_TAP); rep('фланцы',m); m2=bmesh.new(); F.flanges(m2); rep('фланцы0',m2)
B=[((x, y, F._exterior().BZ + 0.001), (0, 0, -1), 0.0086, 0.0131) for x, y in D.BUMPER_M16] + [((x, F._exterior().BY0 - 0.001, z), (0, 1, 0), 0.0066, 0.0131) for x, z in D.BUMPER_M12]
m=bmesh.new(); F.tapped(m,F.bumper,B); rep('бампер',m); m2=bmesh.new(); F.bumper(m2); rep('бампер0',m2)
m=bmesh.new(); F.brackets_118002(); print('кронштейны ок')
