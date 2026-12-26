extends RefCounted
## проба: отсев заслонённого (Embree) по глухой геометрии мира. run cull.gd [лучей на поток]
static var occ: Array = []
static func run(m, a: PackedStringArray) -> void:
	var t0 := Time.get_ticks_msec(); var vp: Viewport = m.get_viewport(); var cam: Camera3D = m.rig.cam; var n := 0; var tr := 0; var P := cam.global_position
	for o in occ: o.queue_free()
	occ.clear()
	for g: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		if not g.is_visible_in_tree() or g.mesh == null or g.skeleton != NodePath("") and g.get_node_or_null(g.skeleton) is Skeleton3D: continue
		var bb: AABB = g.global_transform * g.get_aabb(); if bb.size.length() < 1.5 or _d(bb, P) > 400.0: continue
		var V := PackedVector3Array(); var I := PackedInt32Array()
		for s in g.mesh.get_surface_count():
			var mt: Material = g.get_active_material(s); if not _solid(mt): continue
			if not g.mesh is ArrayMesh or (g.mesh as ArrayMesh).surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES: continue
			var A := g.mesh.surface_get_arrays(s); var v: PackedVector3Array = A[0]; var ix = A[12]; if ix == null or (ix as PackedInt32Array).is_empty(): ix = PackedInt32Array(range(v.size()))
			for t in range(0, ix.size(), 3):
				var p := v[ix[t]]; var q := v[ix[t + 1]]; var r := v[ix[t + 2]]
				if (q - p).cross(r - p).length() < 0.06: continue      # грань меньше 3 дм² ничего заметного не закрывает
				var b := V.size(); V.append(p); V.append(q); V.append(r); I.append(b); I.append(b + 1); I.append(b + 2)
		if I.is_empty(): continue
		var ao := ArrayOccluder3D.new(); ao.set_arrays(V, I); var oi := OccluderInstance3D.new(); oi.occluder = ao; m.add_child(oi); oi.global_transform = g.global_transform; occ.append(oi); n += 1; tr += I.size() / 3
	RenderingServer.viewport_set_occlusion_rays_per_thread(int(a[0]) if a.size() > 0 else 40000); vp.use_occlusion_culling = true
	print("ЗАСЛОНКИ ", n, " граней ", tr, " за ", Time.get_ticks_msec() - t0, " мс")
static func _d(b: AABB, p: Vector3) -> float: return (p - p.clamp(b.position, b.end)).length()
static func _solid(mt: Material) -> bool:
	if mt == null: return true
	if mt is BaseMaterial3D: return mt.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED
	if mt is ShaderMaterial and mt.shader != null:
		var c: String = mt.shader.code; return not (c.contains("ALPHA") or c.contains("discard") or c.contains("blend_"))
	return false
