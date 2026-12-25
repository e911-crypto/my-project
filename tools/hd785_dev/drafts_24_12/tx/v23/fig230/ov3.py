import bpy,os,sys,cv2,numpy as np,bmesh; sys.path.insert(0,os.environ['R']+'/fig230'); from iso230 import proj
R=os.environ['R'];S=os.environ['S']; bpy.ops.wm.open_mainfile(filepath=R+'/fig230/all.blend')
a=cv2.imread(S+'/cat/fig_230.png',0); k=4; c=cv2.cvtColor(cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC),cv2.COLOR_GRAY2BGR); c=(c*.55+115).astype(np.uint8)
s7=float(os.environ.get('S7','.968')); SH={'561-06-8A650':.901,'561-06-82660':.901,'561-06-82642':.626,'561-84-83510':.715,'561-06-82673':s7}
col={'561-06-8A650':(0,0,255),'561-06-82660':(0,140,0),'561-06-82642':(255,0,0),'561-84-83510':(200,0,200),'561-06-82673':(0,120,255)}
for o in bpy.data.objects:
    pn=o.name.split('@')[1] if '@' in o.name else ''
    if pn not in col: continue
    b=bmesh.new(); b.from_mesh(o.data); Q=np.array([proj((v.co.x-SH[pn],v.co.z,-v.co.y)) for v in o.data.vertices]); print(pn,Q.min(0).round(),Q.max(0).round())
    for e in b.edges:
        if e.calc_face_angle(0)>0.5:
            q=[(int((x[0]+.5)*k),int((x[1]+.5)*k)) for x in (Q[v.index] for v in e.verts)]; cv2.line(c,q[0],q[1],col[pn],1,cv2.LINE_AA)
cv2.imwrite(R+'/fig230/ov3a.png',c[345*k:660*k,455*k:835*k]); cv2.imwrite(R+'/fig230/ov3b.png',c[590*k:745*k,755*k:1110*k])
