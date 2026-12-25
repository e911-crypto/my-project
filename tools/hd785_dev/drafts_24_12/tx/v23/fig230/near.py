import bpy,os,sys,numpy as np
R=os.environ['R']; bpy.ops.wm.open_mainfile(filepath=R+'/show/show_v22.blend')
def rt(z): return 2.309-.1827*z
Q=[('кроншт 7',(.60,2.02,2.24),(.722,2.66,2.52),None),('стойка 15',(.56,1.85,-.32),(.604,2.32,-.08),None)]
for k in range(-12,11): Q.append(('лоток z %.1f'%(k*.2),None,None,k*.2))
B=[(n,(.545,rt(z)-.25 if z>-1.6 else rt(z)-.16,z),(.6045,rt(z)-.03,z+.2),z) if a is None else (n,a,b,z) for n,a,b,z in Q]+[('нос',(.545,1.86,1.68),(.72,2.09,2.10),None)]
hit={n:[] for n,*_ in B}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    m=np.array(o.matrix_world); C=np.array([c[:] for c in o.bound_box])@m[:3,:3].T+m[:3,3]; P=np.c_[C[:,0],C[:,2],-C[:,1]]; a,b=P.min(0),P.max(0); V=None
    for n,lo,hi,_ in B:
        if (a<=hi).all() and (b>=lo).all():
            if V is None:
                V=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)@m[:3,:3].T+m[:3,3]; V=np.c_[V[:,0],V[:,2],-V[:,1]]
            k=((V>=lo)&(V<=hi)).all(1)
            if k.any(): hit[n].append((o.name[:60],int(k.sum()),V[k].min(0).round(3).tolist(),V[k].max(0).round(3).tolist()))
for n in hit:
    print('==',n)
    for h in sorted(hit[n],key=lambda h:-h[1])[:14]: print('  ',*h)
