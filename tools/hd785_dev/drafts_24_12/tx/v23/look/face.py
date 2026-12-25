import sys,os; exec(open(os.environ['R']+'/v23/glbray.py').read().split("for y in np.arange")[0])
def cast(d,cull):
    o=Vector(cam); far=0
    for i in range(12):
        h=t.ray_cast(o,d)
        if h[0] is None: return None
        tr=V.reshape(-1,3,3)[h[2]]; n=np.cross(tr[1]-tr[0],tr[2]-tr[0]); f=np.dot(n,np.array(d))<0
        if f or not cull: return h[2],f
        o=h[0]+d*1e-4
for y in np.arange(3.06,2.76,-.02):
    r=''
    for x in np.arange(-1.70,-.86,.02):
        d=Vector(np.array((x,y,5.0))-cam).normalized(); a=cast(d,False); b=cast(d,True)
        r+='.' if a is None else ('Y' if a[0]==(b or [None])[0] and C[a[0]][2][0]>.4 else 'k' if a[0]==(b or [None])[0] else '#')
    print('%.2f'%y,r)
