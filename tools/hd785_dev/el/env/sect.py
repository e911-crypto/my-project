"""Разрез двигателя поперёк оси: sect.py x0 L|R ymin ymax zmin zmax [dx=12] — символьная карта (строки y сверху вниз, шаг 10 мм) и список деталей по буквам"""
import sys; from envq import *; sys.path.insert(0,(__import__("os").path.abspath(__file__+"/../../../../..")+"/tools/blender")); import hd785_engine_pose as EP
x0=float(sys.argv[1]); s=1 if sys.argv[2]=="L" else -1; ya,yb,za,zb=map(float,sys.argv[3:7]); dx=float(sys.argv[7]) if len(sys.argv)>7 else 12; h=10.0
c=np.array(EP.pt(x0/1000,(ya+yb)/2000,s*(za+zb)/2000)); z=np.load(D+"env.npz",mmap_mode="r"); P=z["p"]; J=z["i"]; q=np.abs(P*H-c); m=(q[:,0]<(zb-za)/1500+.02)&(q[:,1]<(yb-ya)/1500+.1)&(q[:,2]<.12); P=P[m]*H; J=J[m]
dy,dz=P[:,1]-EP.Y0,P[:,2]-EP.Z0; xe=(-dy*EP._S-dz*EP._C)*1000; ye=(dy*EP._C-dz*EP._S)*1000; ze=P[:,0]*s*1000; m=(np.abs(xe-x0)<dx); ye,ze,J=ye[m],ze[m],J[m]
nz=int((zb-za)/h); ny=int((yb-ya)/h); G=[["."]*nz for _ in range(ny)]; L={}; A="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
import collections; C=collections.Counter(J.tolist())
for k,(j,_) in enumerate(C.most_common(60)): L[j]=A[k]
for y,w,j in zip(ye,ze,J):
    a,b=int((yb-y)/h),int((w-za)/h)
    if 0<=a<ny and 0<=b<nz: G[a][b]=L.get(j,"#")
print("z от",za,"до",zb); [print("%5d %s"%(yb-h*(i+.5),"".join(g))) for i,g in enumerate(G)]
us={c for g in G for c in g}; [print(v,NAMES[k][:60]) for k,v in L.items() if v in us]
