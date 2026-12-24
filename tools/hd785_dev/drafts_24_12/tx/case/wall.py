import bpy, numpy as np, hd785_tx_case as C
f=lambda P: C.case_field(np.array(P,float),ch=False); a=np.radians(np.arange(0,360,15))
def ring(u,v,w,r,e=(0,1,1)): return [(u,v+r*np.cos(q),w+r*np.sin(q)) for q in a]
def rep(n,L):
    for lab,P in L:
        q=f(P); i=int(np.argmax(q)); bad=q>-4
        if bad.any(): print(n,lab,"тонко: %d из %d, наибольшее %.1f у (u,v,w) %s"%(bad.sum(),len(q),q[i],np.round(P[i],1)))
print("проверка стенки каналов (поле тела без каналов на поверхности канала, норма ≤ −4 мм)")
v0,w0,_,r0=C.GCH[:4]; rep("передний",[("u %d"%u,ring(u,v0,w0,r0)) for u in range(16,300,8)])
gv,gw,_,gr=C.GAL; rep("задний",[("u %d"%u,ring(u,gv,gw,gr)) for u in range(385,832,8)])
for (u1,v1,w1,r1),(u2,v2,w2,r2) in zip(C.GAL_IN[:-1],C.GAL_IN[1:]): rep("вход",[("u %.0f"%(u1+s*(u2-u1)),ring(u1+s*(u2-u1),v1+s*(v2-v1),w1+s*(w2-w1),r1+s*(r2-r1))) for s in np.linspace(0,1,9)])
for (vc,wc),rr,dp in C.PORTS_F: rep("порт (%.0f,%.0f)"%(vc,wc),[("u %.0f"%u,ring(u,vc,wc,rr)) for u in np.arange(18,14.6+dp,5)])
