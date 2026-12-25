import bpy,os,cv2,numpy as np,bmesh
R=os.environ['R'];S=os.environ['S']; bpy.ops.wm.open_mainfile(filepath=R+'/fig230/all.blend')
a=cv2.imread(S+'/cat/fig_230.png',0); k=3; c=cv2.cvtColor(cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST),cv2.COLOR_GRAY2BGR); c=(c*.6+102).astype(np.uint8)
O=(291,445)
def pr(p): x,y,z=p; dz=2.5-z; dx=x-1.0302; return np.array([O[0]+125.6*dz-125.6*dx, O[1]+72.5*dz+72.5*dx-145*(y-2.765)])
col={'561-06-8A650':(0,0,255),'561-06-82660':(0,140,0),'561-06-82642':(255,0,0),'561-84-83510':(200,0,200),'561-06-82673':(0,120,255)}
for o in bpy.data.objects:
    pn=o.name.split('@')[1] if '@' in o.name else ''
    if pn not in col: continue
    me=o.data; V=[(v.co.x,v.co.z,-v.co.y) for v in me.vertices]; b=bmesh.new(); b.from_mesh(me); Q=np.array([pr(v) for v in V]); print(pn,Q.min(0).round(),Q.max(0).round())
    for e in b.edges:
        if e.calc_face_angle(0)>0.5:
            p=[Q[v.index] for v in e.verts]; q=[(int((x[0]+.5)*k),int((x[1]+.5)*k)) for x in p]; cv2.line(c,q[0],q[1],col[pn],1)
cv2.imwrite(R+'/fig230/ov2.png',c[320*k:920*k,220*k:1140*k])
