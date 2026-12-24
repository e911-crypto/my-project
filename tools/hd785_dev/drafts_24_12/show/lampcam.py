import io,contextlib,sys,numpy as np
src=open('/tmp/claude-0/s/980377828174/scratchpad/w520/frame/cam1612.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src)
P=[p for p in P1612 if not (abs(abs(p[0][0])-2.688)<1e-6)]
v,C,e=fit(P); print('камера: f %.0f C %s, ср. %.1f пкс, точек %d'%(v[6],np.round(C,2),np.sqrt((e**2).sum(1).mean()),len(P)))
for p,q in zip(P,e): print('  ',p[0],np.round(q).astype(int))
M={'рабочая фара (стекло)':(2.450,2.786,4.721),'LED наружная':(2.459,2.536,4.60),'LED внутренняя':(2.335,2.536,4.60),'красный':(2.611,2.543,4.624),'угол щитка низ':(2.685,2.40,4.68),'угол щитка верх':(2.685,3.03,4.55)}
for s,t in ((1,'L.H.'),(-1,'R.H.')):
    for k,q in M.items(): print(t,k.ljust(24),np.round(prj(v,np.array([[s*q[0],q[1],q[2]]]))[0]).astype(int))
