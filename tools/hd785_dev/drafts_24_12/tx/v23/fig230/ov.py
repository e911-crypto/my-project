import bpy,os,cv2,numpy as np,math,sys
R=os.environ['R'];S=os.environ['S']; bpy.ops.wm.open_mainfile(filepath=R+'/fig230/box.blend')
a=cv2.imread(S+'/cat/fig_230.png',0); k=12; u0,v0,u1,v1=122,480,204,600
def pr(p,o): x,y,z=p; dz=2.5-z; dx=x-1.0302; return np.array([o[0]+125.6*dz-125.6*dx, o[1]+72.5*dz+72.5*dx-145*(y-2.765)])
def draw(name,o,win,out):
    u0,v0,u1,v1=win; c=cv2.cvtColor(cv2.resize(a[v0:v1,u0:u1],None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST),cv2.COLOR_GRAY2BGR); c=(c*.5+127).astype(np.uint8)
    ob=bpy.data.objects[name]; me=ob.data; V=[(v.co.x,v.co.z,-v.co.y) for v in me.vertices]; import bmesh; b=bmesh.new(); b.from_mesh(me)
    for e in b.edges:
        if e.calc_face_angle(0)>0.5:
            p=[pr(V[v.index],o) for v in e.verts]; q=[(int((x[0]+.5-u0)*k),int((x[1]+.5-v0)*k)) for x in p]; cv2.line(c,q[0],q[1],(0,0,255),2)
    return c
A=draw('harness_bracket_tower@561-06-82811@E0200-012003',(162.7,518.3),(122,480,204,600),None)
# крышка: сдвиг по выноске подбирается по левому верхнему углу (72;557.5) = (x 1.2212, y 2.787, z 2.573)
q=pr((1.2212,2.787,2.573),(0,0)); B=draw('harness_bracket_cover@561-06-82890@E0200-012003',(72-q[0],557.5-q[1]),(62,545,135,665),None)
o=np.full((max(A.shape[0],B.shape[0]),A.shape[1]+B.shape[1]+10,3),255,np.uint8); o[:A.shape[0],:A.shape[1]]=A; o[:B.shape[0],A.shape[1]+10:]=B; cv2.imwrite(R+'/fig230/ov.png',o)
