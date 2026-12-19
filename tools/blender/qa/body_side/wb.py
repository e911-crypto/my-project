import bpy, sys, math
from mathutils import Vector
blend, outp = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='SINGLE'; sh.single_color=(0.85,0.7,0.2)
sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_object_outline=True; sh.show_shadows=False
sc.display.render_aa='8'; sc.world=bpy.data.worlds.new('w'); sc.world.color=(0.75,0.8,0.85)
sc.render.image_settings.file_format='PNG'
def shot(name, loc, tgt, ortho=None, lens=35, res=(1400,900)):
    cam=bpy.data.cameras.new(name); co=bpy.data.objects.new(name,cam); sc.collection.objects.link(co); sc.camera=co
    co.location=loc; d=Vector(tgt)-Vector(loc); co.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    if ortho: cam.type='ORTHO'; cam.ortho_scale=ortho
    else: cam.lens=lens
    cam.clip_end=200; sc.render.resolution_x,sc.render.resolution_y=res; sc.render.resolution_percentage=100
    sc.render.filepath=outp+'_'+name+'.png'; bpy.ops.render.render(write_still=True)
# Blender: X=x, Y=-z, Z=y
shot('front',(0,-40,3.6),(0,0,3.6),ortho=8.0)
shot('fl_low',(7.5,-9.5,1.6),(0.3,-1.6,3.9),lens=32)      # как IMG_2542: спереди-слева-снизу
shot('right',(-40,-0.6,3.6),(0,-0.6,3.6),ortho=10.6,res=(1600,640))
shot('rear_l',(6,14,4.8),(1.8,3.5,3.6),lens=50)
