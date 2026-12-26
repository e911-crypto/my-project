"""Смятая ветошь: ткань падает на пол (расчёт ткани). rag_sim.py <выход.npz>"""
import sys, bpy, numpy as np
from mathutils import noise, Vector
out = {}
for k, (w, h, sd, kx, ky) in enumerate(((.36, .30, 3, .62, .70), (.34, .28, 8, .46, .52))):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; nx, ny = 38, 32; u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing="ij"); P = np.zeros((nx, ny, 3))
    for i in range(nx):
        for j in range(ny):
            q = Vector((u[i, j] * 1.6 + sd * 7.1, v[i, j] * 1.6, sd * 3.3)); a = noise.noise_vector(q); b = noise.noise_vector(q * 2.3)
            P[i, j] = (u[i, j] * w / 2 * kx + a.x * .035 + b.x * .012, v[i, j] * h / 2 * ky + a.y * .035 + b.y * .012, .10 + a.z * .085 + b.z * .035)
    I = np.arange(nx * ny).reshape(nx, ny); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    flat = np.stack([u * w / 2, v * h / 2, 0 * u], -1); me = bpy.data.meshes.new("r"); me.from_pydata(flat.reshape(-1, 3).tolist(), [], F.tolist()); o = bpy.data.objects.new("r", me); s.collection.objects.link(o)
    o.shape_key_add(name="b"); sk = o.shape_key_add(name="c"); sk.data.foreach_set("co", P.reshape(-1).astype("f4")); o.data.shape_keys.key_blocks["c"].value = 1.0
    bpy.context.view_layer.objects.active = o; m = o.modifiers.new("cl", "CLOTH"); c = m.settings; c.quality = 4; c.mass = .12; c.tension_stiffness = 22; c.compression_stiffness = 22; c.shear_stiffness = 6; c.bending_stiffness = .06; c.air_damping = 1.2; c.rest_shape_key = o.data.shape_keys.key_blocks["b"]; cc = m.collision_settings; cc.use_self_collision = True; cc.self_distance_min = .0045; cc.distance_min = .0018; cc.collision_quality = 1; cc.friction = 18
    bpy.ops.mesh.primitive_plane_add(size=3); pl = bpy.context.object; pl.modifiers.new("co", "COLLISION"); pl.collision.cloth_friction = 40; pl.collision.thickness_outer = .001; s.frame_end = 45; m.point_cache.frame_end = 45
    for f in range(1, 46): (s.frame_set(f), f % 15 == 0 and print('шаг', f, flush=True))
    sb = o.modifiers.new("ss", "SUBSURF"); sb.levels = 1; sb.render_levels = 1
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; V = np.empty(len(e.vertices) * 3, "f4"); e.vertices.foreach_get("co", V); V = V.reshape(-1, 3); print("ткань", k, V.min(0), V.max(0), flush=True); F = np.empty(len(e.loops), "i4"); e.loops.foreach_get("vertex_index", F); F = F.reshape(-1, 4)
    out["V%d" % k] = V; out["F%d" % k] = F
np.savez(sys.argv[1], **out)
