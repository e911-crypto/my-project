"""Карта наружной поверхности двигателя: наибольший |z| по сетке (x, y) в осях двигателя, мм. emap.py L|R [skip]"""
import sys; from envq import *; sys.path.insert(0,(__import__("os").path.abspath(__file__+"/../../../../..")+"/tools/blender")); import hd785_engine_pose as EP
z=np.load(D+"env.npz"); P=z["p"].astype(np.float32)*H; J=z["i"]; s=1 if sys.argv[1]=="L" else -1; rx=re.compile(sys.argv[2]) if len(sys.argv)>2 else None
bad=re.compile(r"frame|J3100|_H[0-9]|H0100|H3|D0100|J3|K0|K3|M3|L3|T3|J4|F3|E0|W3|J2|C0110|rad_|cowl|hood|guard|A13|A1510")
ok=np.array([not bad.search(n) and not (rx and rx.search(n)) for n in NAMES]); m=ok[J]&(np.abs(P[:,0])<.75)&(P[:,2]>2.2)&(P[:,2]<4.1); P,J=P[m],J[m]
dy,dz=P[:,1]-EP.Y0,P[:,2]-EP.Z0; xe=-dy*EP._S-dz*EP._C; ye=dy*EP._C-dz*EP._S; ze=P[:,0]*s
xs=np.arange(-700,640,80); print("y\\x "+" ".join("%5d"%x for x in xs)); nm={}
for y in range(520,-160,-40):
    row=[]
    for x in xs:
        q=(np.abs(xe*1000-x)<40)&(np.abs(ye*1000-y)<20)&(ze>.05)
        if q.any(): i=np.argmax(np.where(q,ze,-9)); row.append("%5d"%(ze[i]*1000)); nm[(y,int(x))]=NAMES[J[i]]
        else: row.append("    .")
    print("%4d"%y," ".join(row))
if len(sys.argv)>3:
    for k,v in nm.items(): print(k,v[:50])
