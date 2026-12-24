cd /home/user/my-project
python3 $R/tx/inner/build.py > $R/tx/case/inner5.log 2>&1 &
python3 $R/tx/tc/scr/vharn.py $R/tx/tc/tc.blend $R/tx/tc/tc2.blend > $R/tx/case/tc5.log 2>&1 &
(cd $R/tx/mnt; python3 mt.py > $R/tx/case/mt5.log 2>&1) &
wait
python3 - > $R/tx/case/all5.log 2>&1 <<'P'
import bpy, os
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/unit4.blend")
for nm,f in (("inner","/tx/inner/inner.blend"),("ctrl","/tx/ctrl/c4.blend"),("tc","/tx/tc/tc2.blend"),("mount","/tx/mnt/mt.blend")):
    c=bpy.data.collections.new(nm); bpy.context.scene.collection.children.link(c)
    with bpy.data.libraries.load(R+f) as (s,d): d.objects=list(s.objects)
    n=0
    for o in d.objects:
        if o and o.type=="MESH": c.objects.link(o); n+=1
    print(nm,n)
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/case/all5.blend",compress=True)
P
export BLEND=$R/tx/case/all5.blend DEPTH=0.3; Q=tools/blender/qa/overlap.py
A=tc B=tx,inner,ctrl,mount TOP=80 python3 $Q > $R/tx/case/ov5_tc.txt 2>&1
A=ctrl B=ctrl,mount TOP=60 python3 $Q > $R/tx/case/ov5_ct.txt 2>&1
A=mount B=mount,tx,inner TOP=60 python3 $Q > $R/tx/case/ov5_mt.txt 2>&1
echo ГОТОВО
