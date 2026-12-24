import bpy, os, hd785_tx_mount as MN
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/mt.blend"); T=MN.to_machine()
def app(f,name,mv,only=None):
    with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=[n for n in a.objects if not only or only(n)]
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    for o in b.objects:
        if o.type=="MESH": c.objects.link(o)
    bpy.context.view_layer.update()
    if mv:
        for me in {o.data for o in c.objects}: pass
        for o in c.objects: o.matrix_world=T@o.matrix_world
    print(name,len(c.objects))
app(R+"/tx/mnt/br.blend","fb",False); app(R+"/tx/case/all3.blend","unit",True,lambda n:"tx_rear_case" in n or "F3300-008018" in n and "bolt" in n); app(R+"/tx/tc/tc.blend","tc",True); app(R+"/tx/tc/valve.blend","valve",True)
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/mnt/jn.blend",compress=False)
