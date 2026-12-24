import bpy, os, sys, collections
import mlib, hd785_eng_lib as L, hd785_tx_mount as MN
R=os.environ["R"]; bpy.ops.wm.read_factory_settings(use_empty=True); co=bpy.data.collections.new("txm"); bpy.context.scene.collection.children.link(co)
print("полка %.2f, отверстия %s, головка %s"%(MN.HS,MN.RB,MN.FRONT_GAP))
O=MN.build_mount(co,mlib.std_mats(),('front','trunnion')); T=MN.to_machine(); import bmesh
cat={"561-16-82180":1,"569-14-41130":2,"565-54-12841":2,"01643-31645":28,"01010-81630":2,"04020-01842":2,"561-16-62131":2,"561-16-82150":1,"01010-81655":14,"561-16-82111":1,"515-50-11731":2,"07020-00000":1,"566-14-41140":16,"01010-81690":8,"566-14-41190":4,"561-16-82120":2,"01010-81680":4}
n=collections.Counter(o.name.split("@")[1] for o in O); print("не как в каталоге:",{q:(n[q],cat.get(q)) for q in set(n)|set(cat) if n[q]!=cat.get(q)})
for o in O:
    b=bmesh.new(); b.from_mesh(o.data); e=L.open_edges(b); v=b.calc_volume()*1e6; b.free()
    if e or v<=0: print("ОТКРЫТО",o.name,e,v)
    if o.name.split("@")[0] in("tx_pin","tx_bracket","trunnion","head_pin","nut_bracket","tap_plate","cushion_rubber","head_rubber"): print("%-34s %8.0f см³ %.1f кг"%(o.name,v,o.get("mass",0)))
    o.data.transform(T)
bpy.ops.wm.save_as_mainfile(filepath=R+"/v22/mt.blend",compress=True)
