import sys; sys.argv=[sys.argv[0],"/dev/null"]
src=open("paz_salon.py").read().replace("k.export(sys.argv[1])","")
exec(src)
for m,g in k.N["trim"].items():
    V=np.concatenate([v for v,_,_ in g]); print(m, V.min(0).round(3), V.max(0).round(3))
    if V[:,0].max()>1.13:
        for i,(v,n,f) in enumerate(g):
            if v[:,0].max()>1.13: print("   кусок",i,v.min(0).round(3),v.max(0).round(3))
