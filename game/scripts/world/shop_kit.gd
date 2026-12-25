class_name ShopKit
extends RefCounted
## Общее для торгового оборудования (автоматы, банкоматы): материал, постановка предмета, шнур с вилкой, розетка,
## вырезание и перенос запечённых предметов в сетках готовых помещений.

const DIR: String = "res://assets/shop/"
const FAR: float = 30.0
static var _mat: Dictionary = {}

static func body_material(atlas: String) -> ShaderMaterial:
	if _mat.has(atlas):
		return _mat[atlas]
	var m: ShaderMaterial = ShaderMaterial.new()
	m.resource_name = atlas
	m.shader = load("res://shaders/shop_item.gdshader")
	m.set_shader_parameter("atlas", load(DIR + atlas + ".png"))
	m.set_shader_parameter("t_n", load(DIR + "shop_n.png"))
	m.set_shader_parameter("t_g", load(DIR + "shop_g.png"))
	_mat[atlas] = m
	return m

static func glass_material() -> ShaderMaterial:
	if _mat.has("glass"):
		return _mat["glass"]
	var m: ShaderMaterial = ShaderMaterial.new()
	m.resource_name = "shop_glass"
	m.shader = load("res://shaders/shop_glass.gdshader")
	m.set_shader_parameter("t_g", load(DIR + "shop_g.png"))
	_mat["glass"] = m
	return m

static func plain(name: String, color: Color, rough: float, metal: float = 0.0) -> StandardMaterial3D:
	if _mat.has(name):
		return _mat[name]
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.resource_name = name
	m.albedo_color = color
	m.roughness = rough
	m.metallic = metal
	_mat[name] = m
	return m

## Предмет из assets/shop/<имя>.res: сетка, стекло, столкновение. Пол y = 0, лицо в +z, начало — середина основания.
static func item(name: String, mat: ShaderMaterial, size: Vector3) -> Node3D:
	var root: Node3D = Node3D.new()
	root.name = name
	var mesh: ArrayMesh = load(DIR + name + ".res")
	var solid: MeshInstance3D = MeshInstance3D.new()
	solid.name = "body"
	solid.mesh = mesh
	for i: int in mesh.get_surface_count():
		solid.set_surface_override_material(i, glass_material() if mesh.surface_get_name(i) == "glass" else mat)
	_far(solid)
	root.add_child(solid)
	var sb: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = size
	cs.shape = bs
	cs.position.y = size.y * 0.5
	sb.add_child(cs)
	root.add_child(sb)
	return root

static func _far(mi: GeometryInstance3D) -> void:
	mi.visibility_range_end = FAR
	mi.visibility_range_end_margin = 2.0
	mi.set_meta("rt", false)

## Мягкая тень под предметом и у стены — там, где её нет в карте света помещения.
static func ground_shadow(root: Node3D, w: float, d: float) -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "shadow"
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(w + 0.7, d + 0.7)
	mi.mesh = pm
	mi.position.y = 0.002
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/shop_shadow.gdshader")
	m.set_shader_parameter("size", Vector2(w, d))
	mi.material_override = m
	_far(mi)
	mi.visibility_range_end = 16.0
	root.add_child(mi)

## Свечение витрины или экрана на полу перед предметом (без теней, гаснет вдали).
static func spill(root: Node3D, at: Vector3, color: Color, energy: float, reach: float) -> void:
	var l: OmniLight3D = OmniLight3D.new()
	l.name = "spill"
	l.set_meta("no_shadow", true)
	l.position = at
	l.light_color = color
	l.light_energy = energy
	l.omni_range = reach
	l.light_specular = 0.0
	l.shadow_enabled = false
	l.distance_fade_enabled = true
	l.distance_fade_begin = 12.0
	l.distance_fade_length = 4.0
	root.add_child(l)

# ---------------------------------------------------------------- шнур, вилка, розетка
static func _smooth(pts: PackedVector3Array, rad: float) -> PackedVector3Array:
	var o: PackedVector3Array = PackedVector3Array([pts[0]])
	for i: int in range(1, pts.size() - 1):
		var u: Vector3 = pts[i - 1] - pts[i]
		var v: Vector3 = pts[i + 1] - pts[i]
		var r: float = minf(rad, minf(u.length(), v.length()) * 0.45)
		var p: Vector3 = pts[i] + u.normalized() * r
		var q: Vector3 = pts[i] + v.normalized() * r
		for k: int in 7:
			o.append(p.lerp(pts[i], k / 6.0).lerp(pts[i].lerp(q, k / 6.0), k / 6.0))
	o.append(pts[pts.size() - 1])
	return o

static func _tube(st: SurfaceTool, pts: PackedVector3Array, radii: PackedFloat32Array, seg: int) -> void:
	var u: Vector3 = Vector3.ZERO
	var rows: Array[PackedVector3Array] = []
	var nors: Array[PackedVector3Array] = []
	for i: int in pts.size():
		var t: Vector3 = (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		if i == 0:
			u = t.cross(Vector3.UP if absf(t.y) < 0.9 else Vector3.RIGHT).normalized()
		u = (u - t * u.dot(t)).normalized()
		var v: Vector3 = t.cross(u)
		var r: float = radii[mini(i, radii.size() - 1)]
		var row: PackedVector3Array = PackedVector3Array()
		var nor: PackedVector3Array = PackedVector3Array()
		for k: int in seg:
			var d: Vector3 = u * cos(TAU * k / seg) + v * sin(TAU * k / seg)
			row.append(pts[i] + d * r)
			nor.append(d)
		rows.append(row)
		nors.append(nor)
	for i: int in range(pts.size() - 1):
		for k: int in seg:
			var k1: int = (k + 1) % seg
			for c: Array in [[i, k], [i + 1, k1], [i, k1], [i, k], [i + 1, k], [i + 1, k1]]:
				st.set_normal(nors[c[0]][c[1]])
				st.add_vertex(rows[c[0]][c[1]])
	for e: int in [0, pts.size() - 1]:
		var n: Vector3 = (pts[e] - pts[1 if e == 0 else e - 1]).normalized()
		for k: int in range(1, seg - 1):
			var tri: Array[Vector3] = [rows[e][0], rows[e][k + 1], rows[e][k]]
			if (tri[1] - tri[0]).cross(tri[2] - tri[0]).dot(n) > 0.0:
				tri = [tri[0], tri[2], tri[1]]
			for q: Vector3 in tri:
				st.set_normal(n)
				st.add_vertex(q)

## Шнур: pts — путь в осях предмета от ввода до розетки; последняя точка — лицо розетки, out — куда она смотрит.
static func cord(root: Node3D, pts: PackedVector3Array, out: Vector3 = Vector3.BACK, r: float = 0.0042) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var face: Vector3 = pts[pts.size() - 1]
	var path: PackedVector3Array = pts.duplicate()
	path[path.size() - 1] = face + out * 0.034 + Vector3.DOWN * 0.030
	path.append(face + out * 0.034 + Vector3.DOWN * 0.016)
	_tube(st, _smooth(path, 0.045), PackedFloat32Array([r]), 8)
	_tube(st, PackedVector3Array([face + out * 0.034 + Vector3.DOWN * 0.036, face + out * 0.034 + Vector3.DOWN * 0.012]), PackedFloat32Array([r * 1.25, r * 2.0]), 10)      # защита от перегиба
	_tube(st, PackedVector3Array([face + out * 0.0005, face + out * 0.004, face + out * 0.022, face + out * 0.040, face + out * 0.044]), PackedFloat32Array([0.0182, 0.0190, 0.0186, 0.0150, 0.0125]), 18)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "cord"
	mi.mesh = st.commit()
	mi.material_override = plain("shop_cord", Color(0.022, 0.022, 0.024), 0.55)
	_far(mi)
	mi.visibility_range_end = 14.0
	root.add_child(mi)

## Накладная розетка на стене (стена — плоскость z = at.z, лицо в +z).
static func socket(root: Node3D, at: Vector3, gangs: int = 1) -> void:
	var white: StandardMaterial3D = plain("shop_socket", Color(0.80, 0.80, 0.78), 0.35)
	for i: int in gangs:
		var x: float = at.x + (i - (gangs - 1) * 0.5) * 0.071
		var plate: MeshInstance3D = MeshInstance3D.new()
		var b: BoxMesh = BoxMesh.new()
		b.size = Vector3(0.0705, 0.083, 0.009)
		plate.mesh = b
		plate.material_override = white
		plate.position = Vector3(x, at.y, at.z + 0.0045)
		_far(plate)
		plate.visibility_range_end = 14.0
		root.add_child(plate)
		var ring: MeshInstance3D = MeshInstance3D.new()
		var t: TorusMesh = TorusMesh.new()
		t.inner_radius = 0.0195
		t.outer_radius = 0.0245
		t.rings = 24
		t.ring_segments = 8
		ring.mesh = t
		ring.material_override = white
		ring.position = Vector3(x, at.y, at.z + 0.009)
		ring.rotation.x = PI * 0.5
		_far(ring)
		ring.visibility_range_end = 14.0
		root.add_child(ring)

# ---------------------------------------------------------------- правка готовых помещений
const CUSTOM: int = (Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)

## Убрать из сеток помещения треугольники, целиком лежащие в boxes, и перенести лежащие в moves ([AABB, сдвиг]).
## mats — имена материалов, которых это касается: стены и полы не перебираются.
static func edit_room(room: Node3D, boxes: Array[AABB], moves: Array = [], mats: PackedStringArray = PackedStringArray()) -> int:
	var cut: int = 0
	for node: Node in room.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = node as MeshInstance3D
		if not mi.mesh is ArrayMesh or not mi.name.contains("_"):
			continue
		var box: AABB = mi.mesh.get_aabb()
		var near: bool = false
		for b: AABB in boxes:
			near = near or box.intersects(b)
		for q: Array in moves:
			near = near or box.intersects(q[0])
		if not near:
			continue
		var n: int = _edit(mi, boxes, moves, mats)
		cut += n
	return cut

static func _edit(mi: MeshInstance3D, boxes: Array[AABB], moves: Array, mats: PackedStringArray) -> int:
	var mesh: ArrayMesh = mi.mesh
	var fresh: Dictionary = {}
	var cut: int = 0
	for i: int in mesh.get_surface_count():
		var m: Material = mesh.surface_get_material(i)
		if m == null or (not mats.is_empty() and not mats.has(m.resource_name)):
			continue
		var a: Array = mesh.surface_get_arrays(i)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var state: PackedByteArray = PackedByteArray()      # 0 — вне, k + 1 — в вырезаемом, 128 + k — в переносимом
		state.resize(v.size())
		var any: bool = false
		for k: int in v.size():
			var p: Vector3 = v[k]
			for b: int in boxes.size():
				if boxes[b].has_point(p):
					state[k] = b + 1
					any = true
			for b: int in moves.size():
				if (moves[b][0] as AABB).has_point(p):
					state[k] = 128 + b
					any = true
		if not any:
			continue
		var keep: PackedInt32Array = PackedInt32Array()
		var shift: Dictionary = {}
		var gone: int = 0
		for t: int in range(0, idx.size(), 3):
			var s: int = state[idx[t]]
			if s == 0 or state[idx[t + 1]] != s or state[idx[t + 2]] != s:
				keep.append_array(idx.slice(t, t + 3))
			elif s < 128:
				gone += 1
			else:
				keep.append_array(idx.slice(t, t + 3))
				for q: int in 3:
					shift[idx[t + q]] = moves[s - 128][1]
		if gone == 0 and shift.is_empty():
			continue
		for k: int in shift:
			v[k] += shift[k]
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_INDEX] = keep
		fresh[i] = a
		cut += gone
	if fresh.is_empty():
		return 0
	var out: ArrayMesh = ArrayMesh.new()
	for i: int in mesh.get_surface_count():
		var a: Array = fresh[i] if fresh.has(i) else mesh.surface_get_arrays(i)
		if (a[Mesh.ARRAY_INDEX] as PackedInt32Array).is_empty():
			continue
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, mesh.surface_get_format(i) & CUSTOM)
		out.surface_set_material(out.get_surface_count() - 1, mesh.surface_get_material(i))
	mi.mesh = out
	return cut
