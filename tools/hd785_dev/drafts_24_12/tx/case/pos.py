import bpy,numpy as np,math
import hd785_tx_case as C, hd785_tx_out as T
# что режет расточка посадки: металл внутри r 280 на u 418…436,5 до вырезов
u=np.arange(418.2,436.6,1.0); r=np.arange(150,280.1,2.0); f=np.radians(np.arange(0,360,1.0)); U_,R_,F_=np.meshgrid(u,r,f,indexing="ij")
P=np.stack([U_.ravel(),(R_*np.cos(F_)).ravel(),(R_*np.sin(F_)).ravel()],1); v=C.case_field(P).reshape(U_.shape); m=v<0
print("металл внутри r 280: доля %.4f, наименьший r %s, глубина до %.2f мм"%(m.mean(),R_[m].min() if m.any() else "-",-v.min()))
if m.any():
    k=R_[m]; print("по r:",{int(a):int(((k>=a)&(k<a+10)).sum()) for a in range(150,281,10)}, "углы у r<270:",sorted(set(np.degrees(F_[m&(R_<270)]).round().astype(int).tolist()))[:40])
# крышка: лепестки
for a in (39,75,90,105,113,150): print(a, "крышка %.1f"%T.cover_field(np.array([[1050.0,131.6*math.cos(math.radians(a)),131.6*math.sin(math.radians(a))]]))[0], "корпус %.1f"%C.rear_field(np.array([[1015.0,131.6*math.cos(math.radians(a)),131.6*math.sin(math.radians(a))]]))[0])
