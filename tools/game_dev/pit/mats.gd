extends RefCounted
## какими шейдерами нарисованы предметы кадра и сколько у них граней (видимые и бросающие тень)
static func _tris(me: Mesh, i: int) -> int:
	var a: int = me.surface_get_array_index_len(i)
	return (a if a > 0 else me.surface_get_array_len(i)) / 3
static func run(_m, _a: PackedStringArray) -> void:
	var G := {}; var O: Array = []
	for e in ShotCull.L:
		var g: GeometryInstance3D = e[0]
		if not is_instance_valid(g): continue
		var c: bool = (g.layers & (1 << 25)) != 0; var s: bool = (g.layers & (1 << 26)) != 0; var l: bool = (g.layers & (1 << 29)) != 0
		if not (c or s or l): continue
		var me: Mesh = null; var n := 1
		if g is MeshInstance3D: me = g.mesh
		elif g is MultiMeshInstance3D and g.multimesh != null:
			me = g.multimesh.mesh; n = g.multimesh.instance_count if g.multimesh.visible_instance_count < 0 else g.multimesh.visible_instance_count
		if me == null: continue
		var tot := 0
		for i in me.get_surface_count():
			var mt: Material = g.material_override
			if mt == null and g is MeshInstance3D: mt = g.get_active_material(i)
			if mt == null: mt = me.surface_get_material(i)
			var nm := "нет"
			if mt is ShaderMaterial: nm = mt.shader.resource_path.get_file() if mt.shader != null and mt.shader.resource_path != "" else "шейдер в коде"
			elif mt != null: nm = mt.get_class() + ("" if mt.transparency == 0 else " прозр")
			var t: int = _tris(me, i) * n; tot += t
			var k: Array = G.get(nm, [0, 0, 0, 0]); k[0] += 1; k[1] += t if c else 0; k[2] += t if s else 0; k[3] += t if l else 0; G[nm] = k
			var ld := 0
			if me is ArrayMesh and me.has_method("surface_get_lods"): ld = -1
			O.append([t, nm, str(g.name), str(g.get_parent().name), c, s, l, n])
	var K: Array = G.keys(); K.sort_custom(func(a, b): return G[a][1] + G[a][2] + G[a][3] > G[b][1] + G[b][2] + G[b][3])
	for k in K.slice(0, 24): print("МАТ ", k, " частей ", G[k][0], " граней: кадр ", G[k][1], " солнце ", G[k][2], " лампы ", G[k][3])
	O.sort_custom(func(a, b): return a[0] > b[0])
	for o in O.slice(0, 40): print("ПРЕДМ ", o)
