extends SceneTree
## Удаление предметов из готовой комнаты без пересчёта света: --script … -- <комната> <вырезы.json>
## json: {"cut": [[имя, [x0,y0,z0], [x1,y1,z1]], …], "keep": [те же рамки — эти предметы остаются], "floor": высота пола}. Рамки — по rooms_items.py.
func _init() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	await process_frame
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a[1]))
	var p: String = "res://assets/rooms/%s.scn" % a[0]
	var r: Node3D = (load(p) as PackedScene).instantiate()
	var cut: Array = _boxes(d.cut)
	var keep: Array = _boxes(d.keep)
	var fl: float = d.floor
	var cnt: Dictionary = {}
	for g: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
		var m: ArrayMesh = g.mesh as ArrayMesh
		if m == null:
			continue
		var bb: AABB = m.get_aabb()
		var near: bool = false
		for c: Array in cut:
			near = near or bb.intersects(c[1])
		if not near:
			continue
		var im: ImporterMesh = ImporterMesh.new()
		var gone: int = 0
		for i: int in m.get_surface_count():
			var A: Array = m.surface_get_arrays(i)
			var V: PackedVector3Array = A[Mesh.ARRAY_VERTEX]
			var I: PackedInt32Array = A[Mesh.ARRAY_INDEX]
			var J: PackedInt32Array = PackedInt32Array()
			for k: int in range(0, I.size(), 3):
				var v0: Vector3 = V[I[k]]
				var v1: Vector3 = V[I[k + 1]]
				var v2: Vector3 = V[I[k + 2]]
				var hit: String = ""
				if maxf(v0.y, maxf(v1.y, v2.y)) > fl + 0.004:
					for c: Array in cut:
						if (c[1] as AABB).has_point(v0) and (c[1] as AABB).has_point(v1) and (c[1] as AABB).has_point(v2):
							hit = c[0]
							break
				if hit != "":
					for c: Array in keep:
						if (c[1] as AABB).has_point(v0) and (c[1] as AABB).has_point(v1) and (c[1] as AABB).has_point(v2):
							hit = ""
							break
				if hit == "":
					J.append(I[k])
					J.append(I[k + 1])
					J.append(I[k + 2])
				else:
					cnt[hit] = int(cnt.get(hit, 0)) + 1
					gone += 1
			if J.is_empty():
				continue
			var fmt: int = m.surface_get_format(i) & (((1 << 12) - 1) << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
			im.add_surface(Mesh.PRIMITIVE_TRIANGLES, _pack(A, J), [], {}, m.surface_get_material(i), m.surface_get_name(i), fmt)
		if gone == 0:
			continue
		if str(g.name).contains("ме"):
			im.generate_lods(25.0, 60.0, [])
		if im.get_surface_count() == 0:
			g.free()
		else:
			g.mesh = im.get_mesh()
	print("ВЫРЕЗАНО граней: ", cnt)
	var ps: PackedScene = PackedScene.new()
	ps.pack(r)
	var tmp: String = "res://assets/rooms/%s.new.scn" % a[0]
	print("запись ", ResourceSaver.save(ps, tmp, ResourceSaver.FLAG_COMPRESS))
	DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp), ProjectSettings.globalize_path(p))
	quit()

func _boxes(l: Array) -> Array:
	var o: Array = []
	for q: Array in l:
		var lo: Vector3 = Vector3(q[1][0], q[1][1], q[1][2]) - Vector3.ONE * 0.003
		o.append([q[0], AABB(lo, Vector3(q[2][0], q[2][1], q[2][2]) + Vector3.ONE * 0.003 - lo)])
	return o

func _pack(A: Array, J: PackedInt32Array) -> Array:
	var n: int = (A[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var mp: PackedInt32Array = PackedInt32Array()
	mp.resize(n)
	mp.fill(-1)
	var ord: PackedInt32Array = PackedInt32Array()
	var K2: PackedInt32Array = PackedInt32Array()
	for j: int in J:
		if mp[j] < 0:
			mp[j] = ord.size()
			ord.append(j)
		K2.append(mp[j])
	var B: Array = []
	B.resize(Mesh.ARRAY_MAX)
	for t: int in Mesh.ARRAY_MAX:
		if A[t] == null or t == Mesh.ARRAY_INDEX:
			continue
		var st: int = A[t].size() / n
		var q: Variant = A[t].duplicate()
		q.resize(ord.size() * st)
		for i: int in ord.size():
			for s: int in st:
				q[i * st + s] = A[t][ord[i] * st + s]
		B[t] = q
	B[Mesh.ARRAY_INDEX] = K2
	return B
