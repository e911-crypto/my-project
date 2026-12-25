"""Шум карты света по материалам: lm_mat.py <папка расчёта> <эл .npy> <небо .npy>"""
import sys,os,pickle,numpy as np,cv2; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); B=sys.argv[1]
G=pickle.load(open(B+'/geo.pkl','rb')); lm=G['G']['lm']; names=G['G']['names']; F,U,M=lm['F'],lm['U2'],lm['M']; raw=[np.load(B+'/%s.npy'%k).mean(-1).astype('f4') for k in('el_t','sky_t')]; den=[np.load(f).astype('f4').mean(-1) for f in sys.argv[2:4]]; RES=raw[0].shape[0]
for i,k in enumerate(names):
    s=M==i
    if not s.any(): continue
    m=np.zeros((RES,RES),'u1')
    for t in U[F[s]]: cv2.fillConvexPoly(m,np.round((t*RES-.5)*16).astype('i4'),1,shift=4)
    kk=cv2.erode(m,np.ones((3,3),'u1'))>0; mf=m.astype('f4')
    if kk.sum()<4000: continue
    out=[]
    for r,d in zip(raw,den): g=cv2.GaussianBlur(d*mf,(0,0),3)/np.maximum(cv2.GaussianBlur(mf,(0,0),3),1e-6); q=(np.abs(d-g)/(g+1e-3))[kk]; out.append('шум %4.1f%% (90%%: %5.1f%%) среднее %.4f было %.4f'%(100*np.median(q),100*np.percentile(q,90),d[m>0].mean(),r[m>0].mean()))
    print(k.ljust(14),'%7d'%kk.sum(),'| лампы',out[0],'| небо',out[1])
