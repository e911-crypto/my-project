"""R.H.: точки кабеля датчика по рис. 346 (px основного вида) → оси машины при принятой глубине z; зазоры до рамы и деталей стойки."""
import sys,os,numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import CubicSpline
sys.path.insert(0,'tools/hd785_dev/frame'); import isofit as I
w=(1.77981417,-186.66367572,-469.59601182); bk=lambda u,v:((u-w[1])/w[0],(v-w[2])/w[0])
R=os.environ['R']; Z=np.load(R+'/tx/fnd/near.npz'); names=[str(n) for n in Z['names']]
cap=Z['v%d'%[i for i,n in enumerate(names) if n.startswith('cap@09415-03614@F4400-029007')][0]]; orr=Z['v%d'%[i for i,n in enumerate(names) if n.startswith('oring@07002-51823@F4400-029008')][0]]
c0=orr.mean(0); D=cap.mean(0)-c0; D/=np.linalg.norm(D); print('ось датчика',np.round(c0,4),np.round(D,3))
s=np.dot(cap-c0,D).max(); E0=c0+D*(s+.002); E1=c0+D*(s+.012); print('выход из колпачка',np.round(E0,4),'на рисунке',np.round(np.asarray(I.proj(E0[None]))[0]*w[0]+np.array(w[1:]),1))
CL=np.array([-1.249,2.702,2.926])
for n,(u,v,z) in dict(a=(287,470,3.000),b=(289.5,465,2.995),c=(294,457.5,2.985),d=(301,450,2.970),e=(309,445,2.955),f=(319,443.3,2.940),петля=(328.5,443.5,2.932),g=(337,448.5,2.936),h=(341.5,445,2.940),i=(346.5,438.5,2.943),j=(351.5,437,2.945),k=(357,440,2.946),l=(366,446,2.948)).items(): print(n,np.round(I.solve(bk(u,v),z=z),4))
