"""Стенд узла + соседние детали настоящей сцены (по облаку точек ближе R) → файл для точной проверки: mix.py узел.blend выход.blend [R=0.008] [skip-regex]; детали сцены — с приставкой SC_."""
import sys,os; sys.argv=[sys.argv[0]]+sys.argv[1:]; ARG=sys.argv[1:]; a=ARG; R=a[2] if len(a)>2 else "0.008"; sk=a[3] if len(a)>3 else "$^"
import io,contextlib; sys.argv=["clash",a[0],R,sk]; os.environ["TOP"]="0"; exec(open((__import__("os").environ.get("HD785_EL",__import__("os").environ["HD785_WORK"]+"/el")+"/env/clash.py")).read())
nm=[NAMES[j] for j in best if not re.search(sk,NAMES[j])]; print("соседей",len(nm)); S=(__import__("os").environ["HD785_WORK"]+"/show/show_eng.blend")
with bpy.data.libraries.load(S) as (f,t): t.objects=[n for n in f.objects if n in set(nm)]
C=bpy.data.collections.new("SC"); bpy.context.scene.collection.children.link(C)
for o in t.objects:
    if o: C.objects.link(o)
if os.environ.get("FR"):
    n0=len(t.objects); TO=list(t.objects)
    with bpy.data.libraries.load((__import__("os").environ["HD785_WORK"]+"/frame/frame_v3.blend")) as (f,t2): t2.objects=list(f.objects)
    for o in t2.objects:
        if o and o.type=="MESH": C.objects.link(o); TO.append(o)
else: TO=list(t.objects)
bpy.context.view_layer.update()
for o in TO:
    if o: o.name="SC_"+o.name
bpy.ops.wm.save_as_mainfile(filepath=ARG[1])
