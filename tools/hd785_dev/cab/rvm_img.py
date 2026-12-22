"""Картинка монитора заднего вида: снимок камерой модели (hd785_rear_panel) на задние колёса и грунт, зеркально, 770 × 462."""
import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import bpy,math
from mathutils import Matrix,Vector as V
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
with bpy.data.libraries.load(_os.path.join(_R, "assets_src/hd785_scene/part_27_wheels.blend")) as (a,b): b.objects=[n for n in a.objects if n.split("@")[0] in("wheel_tire","wheel_rim")]
sc=bpy.context.scene
for o in b.objects: sc.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    if -(o.matrix_world@o.data.vertices[0].co).y>0.5: o.hide_render=True
def mat(n,c,r): m=bpy.data.materials.new(n); m.use_nodes=True; p=m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value=(*c,1); p.inputs["Roughness"].default_value=r; return m
T,R=mat("t",(.018,.018,.019),.75),mat("r",(.62,.325,.01),.5)
for o in b.objects:
    o.data.materials.clear(); o.data.materials.append(T if "tire" in o.name else R)
me=bpy.data.meshes.new("g"); me.from_pydata([(-60,-3,0),(60,-3,0),(60,120,0),(-60,120,0)],[],[(0,1,2,3)]); g=bpy.data.objects.new("g",me); sc.collection.objects.link(g); m=mat("g",(.3,.27,.24),.95); me.materials.append(m); n=m.node_tree; p=n.nodes["Principled BSDF"]; tc=n.nodes.new("ShaderNodeTexCoord")
v=n.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value=42; w=n.nodes.new("ShaderNodeTexNoise"); w.inputs["Scale"].default_value=1.1; w.inputs["Detail"].default_value=8; ra=n.nodes.new("ShaderNodeValToRGB"); ra.color_ramp.elements[0].color=(.16,.145,.13,1); ra.color_ramp.elements[1].color=(.50,.46,.41,1); mx=n.nodes.new("ShaderNodeMath"); mx.operation="MULTIPLY_ADD"; mx.inputs[1].default_value=.55
bp=n.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=.9; bp.inputs["Distance"].default_value=.02
for q in (v,w): n.links.new(tc.outputs["Object"],q.inputs["Vector"])
n.links.new(v.outputs["Distance"],mx.inputs[0]); n.links.new(w.outputs[0],mx.inputs[2]); n.links.new(mx.outputs[0],ra.inputs[0]); n.links.new(ra.outputs[0],p.inputs["Base Color"]); n.links.new(v.outputs["Distance"],bp.inputs["Height"]); n.links.new(bp.outputs[0],p.inputs["Normal"])
cd=bpy.data.cameras.new("c"); c=bpy.data.objects.new("c",cd); sc.collection.objects.link(c); sc.camera=c; cd.sensor_width=36; cd.lens=18/math.tan(math.radians(59)); cd.clip_start=.01
c.location=V((0.012,2.520,2.358)); c.rotation_euler=V((0,math.cos(math.radians(50)),-math.sin(math.radians(50)))).to_track_quat('-Z','Y').to_euler()
s=bpy.data.objects.new("s",bpy.data.lights.new("s","SUN")); s.data.energy=3.2; s.data.angle=.02; s.rotation_euler=(math.radians(-38),math.radians(28),0); sc.collection.objects.link(s)
wo=bpy.data.worlds.new("w"); sc.world=wo; wo.use_nodes=True; wo.node_tree.nodes["Background"].inputs[0].default_value=(.75,.82,.92,1); wo.node_tree.nodes["Background"].inputs[1].default_value=.9
sc.render.engine="CYCLES"; sc.cycles.samples=40; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=770,462; sc.view_settings.view_transform="Standard"; sc.render.filepath="rvm.png"; bpy.ops.render.render(write_still=True)
