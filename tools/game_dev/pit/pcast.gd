static func run(m, _a) -> void:
	var o: Array = []; var tot := 0
	for e: Array in ShotCull.L:
		if not is_instance_valid(e[0]): continue
		var g: GeometryInstance3D = e[0]
		if g.layers & ShotCull.PCAST == 0 or not g.is_visible_in_tree(): continue
		var me: Mesh = g.mesh if g is MeshInstance3D else g.multimesh.mesh if g is MultiMeshInstance3D and g.multimesh != null else null; var v := 0; var t := 0; var sh := {}
		if me != null:
			for s in me.get_surface_count():
				var a: int = me.surface_get_array_len(s) if me is ArrayMesh else 0; var ix: int = me.surface_get_array_index_len(s) if me is ArrayMesh else 0; v += a; t += (ix if ix > 0 else a) / 3
				var mt: Material = g.get_active_material(s) if g is MeshInstance3D else (g.material_override if g.material_override != null else me.surface_get_material(s))
				sh[(mt.shader.resource_path.get_file() if mt is ShaderMaterial and mt.shader != null else ("std" + (" вырез" if mt is BaseMaterial3D and mt.transparency != 0 else "")))] = 1
		var k: int = 1; if g is MultiMeshInstance3D: k = g.multimesh.visible_instance_count if g.multimesh.visible_instance_count >= 0 else g.multimesh.instance_count
		tot += t * k; o.append([t * k, v, k, g.cast_shadow, str(sh.keys()), str(g.get_path()).right(90)])
	o.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	print("ТЕНЬ ЗОНДА: предметов ", o.size(), ", граней ", tot); for i in mini(45, o.size()): print("ТЗ ", o[i])
