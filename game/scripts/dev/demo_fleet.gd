class_name DemoFleet
extends RefCounted
## Отладка: вспомогательные машины в заданных местах и позах — для съёмки и сверки с оригиналом.
## Строка: вид,x,z,курс°;…  dozer — нож опущен, dozer2 — нож и рыхлитель подняты; loader — перевозка, loader2 — разгрузка на полном вылете, рамы сложены; grader — нож под 40° у земли, grader2 — транспортное положение
static var list: Array = []
static func put(w: Node3D, spec: String) -> void:
	for ds in spec.split(";", false):
		var q := ds.split(","); var kd := q[0].trim_suffix("2"); var hit := {}; var up := q[0].ends_with("2")
		for f: Dictionary in Fleet.LIST: if f.kind == kd and (hit.is_empty() or up): hit = f
		var a: Node3D
		if kd == "excavator":      # excavator — ковш опущен на землю, excavator2 — груженый ковш поднят, платформа повёрнута
			var x := Excavator.create(Fleet.spec(hit)); a = x; w.add_child(x); x.face = {"material": "ore"}; x._load_mat(); x.global_position = Vector3(float(q[1]), G.world.ground_at(float(q[1]), float(q[2])), float(q[2])); x.rotation.y = deg_to_rad(float(q[3]))
			x.st = Vector3(9.4, 7.6, -156.0) if up else Vector3(8.6, 2.78, -92.0); Pc1250.reach(x, Vector2(x.st.x, x.st.y), x.st.z); if up: x._fill(1.0, 1.0); x.upper.rotation.y = -0.9
		elif kd == "haul": var t := HaulTruck.create(Fleet.spec(hit)); a = t; w.add_child(t); t.freeze = true; t.set_process(false); t.set_physics_process(false); t.global_position = Vector3(float(q[1]), 0, float(q[2])); t.rotation.y = deg_to_rad(float(q[3]))
		else: a = DrillRig.make("БС-1") if kd == "drill" else AuxVehicle.create(Fleet.spec(hit)); w.add_child(a); a.set_process(false); a.place(Vector3(float(q[1]), 0, float(q[2])), deg_to_rad(float(q[3])))
		list.append(a)
		match kd:
			"dozer": (a.parts["blade"] as Node3D).rotation.x = -0.09 if up else 0.0; Sd32.rip(a, 0.42 if up else 0.0)
			"drill": if up: (a as DrillRig).mast.rotation.x = 0.0; (a as DrillRig)._follow_parts(true)
			"loader": if up: Zl50.pose(a, 83.4, -45.0); Zl50.fold(a, 0.45)
			"grader": if not up: Sdm25.dozer(a, 0.12); Sdm25.blade(a, 0.0, deg_to_rad(40.0))
		for c in a.cyls: c.update()
		if w.get("args") == null or not (w.get("args") as Dictionary).has("nodirt"): Effects.apply_dirt(a, kd)
		var bb := AABB(); var tri := 0
		for m: MeshInstance3D in a.find_children("*", "MeshInstance3D", true, false):
			if m.mesh == null: continue
			var b := a.global_transform.affine_inverse() * m.global_transform * m.get_aabb(); bb = b if bb.size == Vector3.ZERO else bb.merge(b); tri += int(m.mesh.get_faces().size() / 3.0)
		if w.has_method("arg") and w.arg("parts") != "":      # --parts=1: самые тяжёлые сетки машины
			var H := {}
			for m: MeshInstance3D in a.find_children("*", "MeshInstance3D", true, false): if m.mesh != null: H[String(m.name)] = int(H.get(String(m.name), 0)) + int(m.mesh.get_faces().size() / 3.0)
			var K := H.keys(); K.sort_custom(func(x, y): return H[x] > H[y]); for x in K.slice(0, 12): print("   ", x, " ", H[x])
			for m: MeshInstance3D in a.find_children("*", "MeshInstance3D", true, false):
				if m.mesh == null or m.mesh.get_faces().size() < 90000: continue
				for sf in m.mesh.get_surface_count(): var mt: Material = m.get_active_material(sf); print("      ", m.name, " / ", mt.resource_name if mt != null else "—", " ", int((m.mesh as ArrayMesh).surface_get_array_len(sf)) if m.mesh is ArrayMesh else 0)
		print("МАШИНА ", list.size() - 1, " ", q[0], " №", a.number, " место ", a.global_position, " габарит x ", snappedf(bb.position.x, 0.01), "…", snappedf(bb.end.x, 0.01), " y ", snappedf(bb.position.y, 0.01), "…", snappedf(bb.end.y, 0.01), " z ", snappedf(bb.position.z, 0.01), "…", snappedf(bb.end.z, 0.01), " граней ", tri)
## Машина по обозначению: число — из этого списка, d0… — буровой станок, t0… — самосвал
static func unit(w: Node, id: String) -> Node3D:
	if id.begins_with("#"):      # бортовой номер машины карьера
		for v: Variant in w.get("vehicles"):
			if is_instance_valid(v) and str(v.get("number")) == id.substr(1):
				return v
		return null
	if id.is_valid_int(): return list[int(id)]
	var n := int(id.substr(1)); for c in w.get_children(): if (id[0] == "d" and c is DrillRig) or (id[0] == "t" and c is HaulTruck) or (id[0] == "x" and c is Excavator):
		if n == 0: return c
		n -= 1
	return null
## Камера: «eye,машина,поворот°,наклон°,угол» — глаза машиниста; «@,машина,dx,dy,dz,поворот°,наклон°,расстояние[,угол]» — точка и направление в осях машины. Возвращает [поза камеры, угол обзора, ближняя плоскость]
static func view(w: Node, c: PackedStringArray) -> Array:
	var u := unit(w, c[1])
	if c[0] == "eye":
		var E := (u.find_children("Eye", "Marker3D", true, false)[0] as Marker3D).global_transform.orthonormalized(); return [E * Transform3D(Basis.from_euler(Vector3(deg_to_rad(float(c[3])), deg_to_rad(float(c[2])), 0)), Vector3.ZERO), float(c[4]), 0.04]
	var X := Transform3D(Basis(Vector3.UP, atan2(u.global_transform.basis.z.x, u.global_transform.basis.z.z)), u.global_position); var t := X * Vector3(float(c[2]), float(c[3]), float(c[4])); var ya := deg_to_rad(float(c[5])); var pi_ := deg_to_rad(float(c[6]))
	var p := t + X.basis * Vector3(sin(ya) * cos(pi_), sin(pi_), cos(ya) * cos(pi_)) * float(c[7]); return [Transform3D(Basis.looking_at(t - p), p), float(c[8]) if c.size() > 8 else 45.0, 0.15]
