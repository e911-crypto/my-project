extends RefCounted
static func run(m: Node, _a: Array) -> void:
	var seen: Dictionary = {}
	_w(m, seen)
	for k: String in seen:
		print("ЛИСТВА ", k, " ", seen[k])
	print("СЛОЁВ ", RayScene.me._img.size())
static func _w(n: Node, seen: Dictionary) -> void:
	var g: GeometryInstance3D = n as GeometryInstance3D
	var ms: Mesh = null
	if n is MeshInstance3D:
		ms = (n as MeshInstance3D).mesh
	elif n is MultiMeshInstance3D and (n as MultiMeshInstance3D).multimesh != null:
		ms = (n as MultiMeshInstance3D).multimesh.mesh
	if ms != null:
		for s: int in ms.get_surface_count():
			var a: Material = g.material_override if g.material_override != null else ms.surface_get_material(s)
			if n is MeshInstance3D and g.material_override == null:
				a = (n as MeshInstance3D).get_active_material(s)
			if a is ShaderMaterial and (a as ShaderMaterial).shader != null:
				var f: String = (a as ShaderMaterial).shader.resource_path.get_file()
				if f in ["plant.gdshader", "scrub.gdshader", "chainlink.gdshader", "town_leaf.gdshader", "cloth.gdshader"]:
					var A: Array = ms.surface_get_arrays(s)
					var ix: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
					var t: Texture2D = (a as ShaderMaterial).get_shader_parameter("tx_d") as Texture2D
					var k: String = "%s %s v%d t%d" % [f, ms.get_rid().get_id(), (A[Mesh.ARRAY_VERTEX] as PackedVector3Array).size(), ix.size() / 3]
					if not seen.has(k):
						seen[k] = [0, str(n.get_path()).right(60), ms.get_aabb().size.snapped(Vector3.ONE * 0.1), t.resource_path.get_file() if t != null else "-", RayScene.me._layer.get(t, -9), g.visibility_range_begin, g.visibility_range_end, n.has_meta("rt")]
					seen[k][0] += 1 if n is MeshInstance3D else (n as MultiMeshInstance3D).multimesh.instance_count
	for c: Node in n.get_children():
		_w(c, seen)
