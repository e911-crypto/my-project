extends RefCounted
## Выгрузка геометрии для расчёта мест, с которых капает вода (drips.py): по одной машине каждого вида и все постройки.
## Файл <вид>.bin — треугольники float32 (9 чисел) в осях машины; <вид>.json — подвижные узлы и границы их кусков.
const SKIP: Array[String] = ["shade", "far1", "far2", "load", "stones", "LoadRocks", "fall", "SoilCake"]

static func tris(mi: MeshInstance3D, to: Transform3D, out: PackedVector3Array) -> void:
	if mi.mesh == null:
		return
	for i: int in mi.mesh.get_surface_count():
		if mi.mesh is ArrayMesh and (mi.mesh as ArrayMesh).surface_get_primitive_type(i) != Mesh.PRIMITIVE_TRIANGLES:
			continue
		var m: Material = mi.get_active_material(i)
		var a: Array = mi.mesh.surface_get_arrays(i)
		if m is BaseMaterial3D and (m as BaseMaterial3D).billboard_mode != BaseMaterial3D.BILLBOARD_DISABLED:
			continue
		var v: PackedVector3Array = to * (a[Mesh.ARRAY_VERTEX] as PackedVector3Array)
		if a[Mesh.ARRAY_INDEX] == null or (a[Mesh.ARRAY_INDEX] as PackedInt32Array).is_empty():
			out.append_array(v)
			continue
		var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var q: PackedVector3Array = PackedVector3Array()
		q.resize(ix.size())
		for k: int in ix.size():
			q[k] = v[ix[k]]
		out.append_array(q)

## Подвижные узлы машины — переменные её скрипта, в которых лежит Node3D
static func movers(v: Node3D) -> Dictionary:
	var d: Dictionary = {}
	for p: Dictionary in v.get_property_list():
		if (int(p.usage) & PROPERTY_USAGE_SCRIPT_VARIABLE) == 0:
			continue
		var q: Variant = v.get(p.name)
		if q is Node3D and is_instance_valid(q) and v.is_ancestor_of(q) and not (q is MeshInstance3D) and not (q is MultiMeshInstance3D) and not (q is Light3D):
			if not d.values().has(q):
				d[p.name] = q
	return d

static func save(dir: String, nm: String, parts: Dictionary, extra: Dictionary) -> void:
	var f: FileAccess = FileAccess.open(dir + "/" + nm + ".bin", FileAccess.WRITE)
	var j: Dictionary = {"parts": [], "extra": extra}
	var at: int = 0
	for k: String in parts:
		var a: PackedVector3Array = parts[k].v
		f.store_buffer(a.to_byte_array())
		var t: Transform3D = parts[k].t
		j.parts.append({"name": k, "from": at, "n": a.size() / 3, "x": [t.basis.x.x, t.basis.x.y, t.basis.x.z, t.basis.y.x, t.basis.y.y, t.basis.y.z, t.basis.z.x, t.basis.z.y, t.basis.z.z, t.origin.x, t.origin.y, t.origin.z]})
		at += a.size() / 3
	f.close()
	FileAccess.open(dir + "/" + nm + ".json", FileAccess.WRITE).store_string(JSON.stringify(j))
	print("ВЫГРУЗКА ", nm, " граней ", at, " узлов ", parts.keys())

static func run(m: Node, a: PackedStringArray) -> void:
	var dir: String = a[0]
	var seen: Dictionary = {}
	for v: Node in m.vehicles:
		if not (v is Node3D):
			continue
		var kind: String = str(v.get("kind")) if v.get("kind") != null else v.get_script().get_global_name()
		var key: String = kind + ("_" + str(v.get("model_name")).validate_filename().replace(" ", "_") if v.get("model_name") != null else "")
		if seen.has(key):
			continue
		seen[key] = true
		var inv: Transform3D = (v as Node3D).global_transform.affine_inverse()
		var mv: Dictionary = movers(v)
		var parts: Dictionary = {"": {"v": PackedVector3Array(), "t": Transform3D.IDENTITY}}
		for k: String in mv:
			parts[k] = {"v": PackedVector3Array(), "t": inv * (mv[k] as Node3D).global_transform}
		for mi: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
			if SKIP.has(str(mi.name)) or not mi.is_visible_in_tree():
				continue
			var own: String = ""
			var p: Node = mi
			var wheel: bool = false
			while p != null and p != v:
				if p is VehicleWheel3D:
					wheel = true
				for k: String in mv:
					if mv[k] == p and own == "":
						own = k
				p = p.get_parent()
			if not wheel:
				tris(mi, inv * mi.global_transform, parts[own].v)
		save(dir, key, parts, {"script": v.get_script().resource_path})
	print("МИР ", m.name)
	for c: Node in G.world.get_children():
		var n: int = 0
		for mi: MeshInstance3D in c.find_children("*", "MeshInstance3D", true, false):
			if mi.mesh is ArrayMesh:
				for i: int in mi.mesh.get_surface_count():
					n += (mi.mesh as ArrayMesh).surface_get_array_index_len(i) / 3
		print("  УЗЕЛ ", c.name, " ", c.get_class(), " сеток ", c.find_children("*", "MeshInstance3D", true, false).size(), " мульти ", c.find_children("*", "MultiMeshInstance3D", true, false).size(), " граней ", n)
