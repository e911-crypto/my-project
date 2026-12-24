import math, numpy as np
import bpy
import hd785_tx_case as C, hd785_tx_dims as D, hd785_tx_out as O, hd785_tc_case as T, hd785_eng_lib as L
pol=lambda r,a:(r*math.cos(math.radians(a)),r*math.sin(math.radians(a)))
def ringmin(f,p,u,r,n=24):   # наибольшее значение поля по окружности r: < 0 — металл
    P=np.array([(u,p[0]+r*math.cos(t),p[1]+r*math.sin(t)) for t in np.linspace(0,2*math.pi,n,False)]); q=f(P); return float(q.max())
print("штифты 2 в корпус КПП:")
for q in D.PIN2:
    p=pol(*q); print("  (%.1f; %.1f)"%p,[round(ringmin(C.case_field,p,u,7.0),1) for u in (16,20,25,30,35,38)])
print("канавки в торце КПП (край + 2 мм):")
for p,r in (((266,120),19.9),((-94,279),23.0),((0,-288),12.5),((-305.2,0),30.7)): print("  ",p,[round(ringmin(C.case_field,p,u,r+2),1) for u in (15.5,18,20)])
print("болты к КПП в 83111 по местам корпуса КПП: опора шайбы r 15 на u −11, отверстие r 8.75 на u −6; прежние места")
for (r,a) in C.F_BOLT:
    p=pol(r,a); old=min(T.KPP_B,key=lambda q:math.dist((q[1],-q[0]),p)); po=(old[1],-old[0])
    print("  %6.1f° (%.0f; %.0f)  новое: %.1f %.1f | прежнее (%.0f; %.0f): %.1f %.1f"%(a,*p,ringmin(T.rear_field,p,-11,15),ringmin(T.rear_field,p,-6,11),*po,ringmin(T.rear_field,po,-11,15),ringmin(T.rear_field,po,-6,11)))
