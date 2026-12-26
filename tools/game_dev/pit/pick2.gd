extends RefCounted
## run pit/pick2.gd <вид DemoFleet через запятую> u,v … — вид от машины: что над камерой, что в точках кадра, кто заслоняет Солнце, вода
const SP := preload("/tmp/claude-0/s/718508550657/scratchpad/m48/pit/sunpick.gd")
static func run(m, a: PackedStringArray) -> void:
	var dv: Array = DemoFleet.view(m, a[0].split(",")); var cam: Camera3D = m.rig.cam; cam.global_transform = dv[0]; cam.fov = float(a[0].split(",")[8]) if a[0].split(",").size() > 8 else cam.fov; cam.force_update_transform()
	var o0 := cam.global_position; print("КАМЕРА ", o0, " рельеф под ней ", m.terrain.height_at(o0.x, o0.z), " fov ", cam.fov)
	var ds := cam.get_world_3d().direct_space_state; var q := PhysicsRayQueryParameters3D.create(o0, o0 + Vector3(0, 15, 0)); var r := ds.intersect_ray(q); print("НАД КАМЕРОЙ 15 м: ", r.get("collider", null), " ", r.get("position", null))
	q = PhysicsRayQueryParameters3D.create(o0, o0 + Vector3(0, 400, 0)); r = ds.intersect_ray(q); print("НАД КАМЕРОЙ 400 м: ", r.get("collider", null), " ", r.get("position", null), " ", (r.collider as Node).get_path() if r.has("collider") else "")
	var sd: Vector3 = m.env_ctrl.sun.global_basis.z.normalized(); print("СОЛНЦЕ высота ", rad_to_deg(asin(sd.y)), " ", sd, " энергия ", m.env_ctrl.sun.light_energy, " тень ", m.env_ctrl.sun.shadow_enabled)
	var L: Array = m.find_children("*", "GeometryInstance3D", true, false); var vs := Vector2(m.get_viewport().get_visible_rect().size)
	for i in range(1, a.size()):
		var w := a[i].split(","); var p := Vector2(float(w[0]), float(w[1])) * vs / Vector2(2560, 1440); var o := cam.project_ray_origin(p); var d := cam.project_ray_normal(p); var H: Array = []
		for g: GeometryInstance3D in L:
			if not g.is_visible_in_tree() or g is Label3D or g is GPUParticles3D or g is MultiMeshInstance3D: continue
			var h: float = SP.tri(g, o, d, INF); if h < INF: H.append([h, g])
		H.sort_custom(func(u, v): return u[0] < v[0]); print("ТОЧКА ", a[i])
		for h: Array in H.slice(0, 4):
			var P: Vector3 = o + d * float(h[0]); var g: GeometryInstance3D = h[1]; var mt: Material = g.material_override; if mt == null and g is MeshInstance3D: mt = g.get_active_material(0)
			print("   %.2f м  %s  (%.1f, %.2f, %.1f) рельеф %.2f  %s" % [h[0], str(m.get_path_to(g)).right(60), P.x, P.y, P.z, m.terrain.height_at(P.x, P.z), mt.shader.resource_path.get_file() if mt is ShaderMaterial and mt.shader else str(mt)])
		if H.is_empty(): continue
		var P0: Vector3 = o + d * float(H[0][0]); if GroundState.get_me() != null: print("   вода ", GroundState.get_me().depth(P0.x, P0.z), " влажность ", GroundState.get_me().wet(P0.x, P0.z))
		var C: Array = []
		for g: GeometryInstance3D in L:
			if g is Label3D or g is GPUParticles3D or g is MultiMeshInstance3D or g.cast_shadow == 0 or not g.is_inside_tree(): continue
			var h: float = SP.tri(g, P0 + sd * 0.3, sd, INF); if h < INF: C.append([h, "%.1f м  %s  вид %s тень %d" % [h, str(m.get_path_to(g)).right(70), g.is_visible_in_tree(), g.cast_shadow]])
		C.sort_custom(func(u, v): return u[0] < v[0]); for h: Array in C.slice(0, 4): print("      к солнцу: ", h[1])
		if C.is_empty(): print("      к солнцу: свободно")
