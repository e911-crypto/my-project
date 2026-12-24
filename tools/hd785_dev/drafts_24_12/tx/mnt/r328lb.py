# вид справа всего двигателя (Workbench, контуры), ортокамера вдоль −Y осей двигателя → карта x,z
import bpy, os, sys, math
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/sim/st/eng_ac.blend"); sc=bpy.context.scene
for o in sc.objects:
    if o.type=="MESH":
        c=(0.8,0.8,0.8,1)
        if o.name.startswith("wp_"): c=(0.95,0.35,0.3,1)
        o.color=c
c=bpy.data.cameras.new("c"); c.type="ORTHO"; c.ortho_scale=2.4; co=bpy.data.objects.new("c",c); sc.collection.objects.link(co); sc.camera=co; c.clip_end=20
sc.render.engine="CYCLES"; sc.cycles.samples=1; sc.cycles.use_denoising=False; sc.cycles.max_bounces=0; sc.render.threads_mode="FIXED"; sc.render.threads=3
m=bpy.data.materials.new("n"); m.use_nodes=True; N=m.node_tree; N.nodes.clear(); g=N.nodes.new("ShaderNodeNewGeometry"); a=N.nodes.new("ShaderNodeVectorMath"); a.operation="MULTIPLY_ADD"; a.inputs[1].default_value=(.5,.5,.5); a.inputs[2].default_value=(.5,.5,.5)
e=N.nodes.new("ShaderNodeEmission"); o_=N.nodes.new("ShaderNodeOutputMaterial"); N.links.new(g.outputs["True Normal"],a.inputs[0]); N.links.new(a.outputs[0],e.inputs[0]); N.links.new(e.outputs[0],o_.inputs[0]); m.cycles.emission_sampling="NONE"
sc.view_layers[0].material_override=m; sc.world=bpy.data.worlds.new("w"); sc.world.use_nodes=False; sc.world.color=(0,0,0)
sc.render.resolution_x=2400; sc.render.resolution_y=2000; sc.render.filter_size=0.01; sc.view_settings.view_transform="Raw"; 
for nm,l,r in (("L",(0,-5,0.2),(math.pi/2,0,0)),("B",(5,0,0.2),(math.pi/2,0,math.pi/2))):
    co.location=l; co.rotation_euler=r; sc.render.filepath=R+"/tx/mnt/r328"+nm+".png"; bpy.ops.render.render(write_still=True)
