import bpy, sys, math
from mathutils import Vector, Euler
blend, out, side = sys.argv[-3], sys.argv[-2], int(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=blend)
sc=bpy.context.scene
Z0,Z1,Y0,Y1=-5.6,2.4,2.0,5.25
S=250
sc.render.resolution_x=int((Z1-Z0)*S); sc.render.resolution_y=int((Y1-Y0)*S); sc.render.resolution_percentage=100
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=(Z1-Z0)
co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
zc,yc=(Z0+Z1)/2,(Y0+Y1)/2
# Blender: X=x, Y=-z, Z=y. Вид на борт side (+1 левый: камера на +X смотрит в -X)
co.location=(side*20, -zc, yc)
co.rotation_euler=Euler((math.radians(90),0,math.radians(90*side)),'XYZ')
cam.clip_end=100
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='SINGLE'; sh.single_color=(0.85,0.7,0.2)
sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_object_outline=True; sh.show_shadows=False
sc.display.render_aa='8'
sc.render.film_transparent=False
sc.world=bpy.data.worlds.new('w'); sc.world.color=(0.75,0.8,0.85)
sc.render.filepath=out; sc.render.image_settings.file_format='PNG'
bpy.ops.render.render(write_still=True)
