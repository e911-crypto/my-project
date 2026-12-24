import bpy,bmesh,numpy as np,mlib; bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.data.collections.new("tx"); bpy.context.scene.collection.children.link(c)
import hd785_tx_out as O, hd785_eng_lib as L, hd785_tx_case as C
k=L.K(c,mlib.std_mats(),O.FIG); O.parts267(k); n=0
for o in c.objects:
    b=bmesh.new(); b.from_mesh(o.data); e=sum(not x.is_manifold for x in b.edges); vol=b.calc_volume(); b.free(); n+=1
    if e or vol<=0: print("ПЛОХО",o.name,e,vol)
print("деталей",n,"масса %.2f"%sum(o.get("mass",0) for o in c.objects))
f=lambda P:C.case_field(np.array(P,float))
a=np.radians(np.arange(0,360,20))
print("стенка канала в перегородке u 280 / 304 / 292:",[[round(float(f([[u,v,w]])[0]),1) for u in (280,304,292)] for v,w in [(230,-46),(230,55),(-95,230)]])
for nm,v0,w0,r,u in (("кольцо 22 сзади",-164,315,27,829),("порт 17",0,-288,8,20),("порт 17 у u 45",0,-288,7,45),("болт 24",-20,309,8,20),("болт 24 дно",-20,309,8,38)): print(nm,"наибольшее поле %.1f"%f([[u,v0+r*np.cos(q),w0+r*np.sin(q)] for q in a]).max())
for nm,v0,w0,r,u in (("штифт 11",186,238.2,7,20),("штифт 11 дно",186,238.2,7,34),("болт 24 б",51,-286,6,20),("болт 24 б дно",51,-286,6,32),("болт 24 дно",-20,309,6,32),("порт 17 r9",0,-288,9.5,30),("порт 17 r9 дно",0,-288,9.5,51)): print(nm,"наибольшее поле %.1f"%f([[u,v0+r*np.cos(q),w0+r*np.sin(q)] for q in a]).max())
