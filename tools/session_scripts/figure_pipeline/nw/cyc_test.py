import bpy, time
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "nw/head1.blend")
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
sc.render.resolution_x = 900; sc.render.resolution_y = 1100
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -0.8, -0.02); cam.rotation_euler = (1.5708, 0, 0); cam.data.lens = 85
w = bpy.data.worlds.new("w"); sc.world = w
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", 'SUN')); sc.collection.objects.link(sun); sun.rotation_euler = (1.0, 0, 0.5); sun.data.energy = 3
t = time.time(); sc.render.filepath = S + "nw/cyc_test.png"; bpy.ops.render.render(write_still=True); print("cycles ok %.1fs" % (time.time() - t), bpy.context.preferences.system.__class__)
