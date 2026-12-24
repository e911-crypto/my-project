import bpy,bmesh,numpy as np
from mathutils import Vector
import hd785_steer_front as SF, hd785_hyd_lib as HL, hd785_ext_lib as XL
bm=SF.SD.Grid((0,0,0),np.eye(3),(-SF.XB-0.009-SF.GS,SF.H0-0.002-SF.GS,2.566-SF.GS),(SF.XB+0.009,0.232,SF.ZF+0.104),0.0042).mesh_fn(SF.cross_fn)
for v in bm.verts: v.co=Vector(SF.B(v.co.x,SF.Y_LINK+v.co.y,v.co.z))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
print("Т тело вершин",len(bm.verts),"незамкн",sum(not e.is_manifold for e in bm.edges),"V",bm.calc_volume(signed=True)*1e6)
q,w=SF.HYD_BOSS[0]; c=HL.lathe(bmesh.new(),Vector(SF.B(q,SF.Y_LINK+SF.H1+0.026,w)),Vector(SF.B(0,-1,0)),[(0,0),(0.0056,0),(0.0056,0.001),(0.0043,0.0023),(0.0043,0.044),(0,0.044)],32,False)
P=[v.co for v in c.verts]; print("Т резец",len(P),"V",c.calc_volume(signed=True)*1e6,"X",min(p.x for p in P),max(p.x for p in P),"Z",min(p.z for p in P),max(p.z for p in P),"незамкн",sum(not e.is_manifold for e in c.edges))
n=[v.co for v in bm.verts if (v.co.x-q)**2+(v.co.y+w)**2<0.013**2]; print("Т верх бобышки z",max(p.z for p in n))
XL.boolean(bm,c); print("Т после",len(bm.verts),bm.calc_volume(signed=True)*1e6)
