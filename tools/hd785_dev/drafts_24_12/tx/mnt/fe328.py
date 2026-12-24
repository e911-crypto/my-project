import bpy, os, math, sys
import hd785_engine_pose as EP
R=os.environ["R"]
def go(tag,f,T):
    bpy.ops.wm.open_mainfile(filepath=f); sc=bpy.context.scene; bpy.context.view_layer.update()
    if T is not None:
        for o in sc.objects:
            if o.type=="MESH": o.matrix_world=T@o.matrix_world
    c=bpy.data.cameras.new("c"); c.type="ORTHO"; c.clip_end=30; co=bpy.data.objects.new("c",c); sc.collection.objects.link(co); sc.camera=co
    sc.render.engine="CYCLES"; sc.cycles.samples=1; sc.cycles.use_denoising=False; sc.cycles.max_bounces=0; sc.render.threads_mode="FIXED"; sc.render.threads=3
    m=bpy.data.materials.new("n"); m.use_nodes=True; N=m.node_tree; N.nodes.clear(); g=N.nodes.new("ShaderNodeNewGeometry"); a=N.nodes.new("ShaderNodeVectorMath"); a.operation="MULTIPLY_ADD"; a.inputs[1].default_value=(.5,.5,.5); a.inputs[2].default_value=(.5,.5,.5)
    e=N.nodes.new("ShaderNodeEmission"); o_=N.nodes.new("ShaderNodeOutputMaterial"); N.links.new(g.outputs["True Normal"],a.inputs[0]); N.links.new(a.outputs[0],e.inputs[0]); N.links.new(e.outputs[0],o_.inputs[0]); m.cycles.emission_sampling="NONE"
    sc.view_layers[0].material_override=m; sc.world=bpy.data.worlds.new("w"); sc.world.use_nodes=False; sc.world.color=(0,0,0); sc.render.filter_size=0.01; sc.view_settings.view_transform="Raw"
    # L: центр (y −3,0; z 2,0) 4000×2600 мм; B: центр (x 0; z 2,0)
    for nm,l,r in (("L",(10,-3.0,2.0),(math.pi/2,0,math.pi/2)),("B",(0,10,2.0),(math.pi/2,0,math.pi))):
        co.location=l; co.rotation_euler=r; c.ortho_scale=4.0; sc.render.resolution_x=4000; sc.render.resolution_y=2600; sc.render.filepath=R+"/tx/mnt/m328%s_%s.png"%(nm,tag); bpy.ops.render.render(write_still=True)
if sys.argv[1]=="f": go("f",R+"/frame_b11/frame_v3.blend",None)
else: go("e",R+"/sim/st/eng_ac.blend",EP.matrix())
