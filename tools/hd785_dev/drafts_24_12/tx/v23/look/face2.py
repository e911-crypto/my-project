import bpy,os,numpy as np
R=os.environ['R']
for f in ('show/show_v23.blend','v23/upl.blend','v23/game_lt.blend'):
    with bpy.data.libraries.load(R+'/'+f) as (s,d): d.objects=[o for o in s.objects if '561-54-86625@J3220-101012.001' in o]
    for o in d.objects:
        me=o.data; me.calc_loop_triangles(); T=np.array([t.vertices[:] for t in me.loop_triangles]); V=np.array([o.matrix_basis@v.co for v in me.vertices]); a=V[T]; n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); A=np.linalg.norm(n,axis=1)/2; z=a[:,:,1].mean(1)
        vol=np.einsum('ij,ij->i',a[:,0],np.cross(a[:,1],a[:,2])).sum()/6
        k=np.abs(n[:,1])/np.maximum(2*A,1e-12)>.95; print(f,len(T),'объём %.5f'%vol,'площадь к перёду %.4f, назад %.4f'%(A[k&(n[:,1]<0)].sum(),A[k&(n[:,1]>0)].sum()), 'полигоны >4 углов',sum(len(p.vertices)>4 for p in me.polygons),'det',round(o.matrix_basis.determinant(),2))
        if 'show' in f or 1:
            j=np.argsort(-A)[:6]; print([(round(A[i],3),a[i].round(3).tolist(),(n[i]/2/A[i]).round(2).tolist()) for i in j])
