import bpy,mlib,bmesh,sys
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/w520/show/f_body.blend')
import hd785_exterior as E, hd785_ext_lib as X
M=X.mats(mlib.std_mats()); c=bpy.data.collections['body']; o=E.tail_pad(c,M)[0]
bm=bmesh.new(); bm.from_mesh(o.data); print('ковш: масса %.1f кг, открытых рёбер %d, граней %d'%(o['mass'],sum(len(e.link_faces)!=2 for e in bm.edges),len(bm.faces)))
b=[q for q in c.objects if q.name.startswith('body_struct')][0]; bm=bmesh.new(); bm.from_mesh(b.data); print('кузов: открытых рёбер',sum(len(e.link_faces)!=2 for e in bm.edges))
bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/w520/show/t_pad.blend')
