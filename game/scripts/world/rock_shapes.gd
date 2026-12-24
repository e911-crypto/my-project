class_name RockShapes
## Угловатые обломки взорванной породы: выпуклые тела из 13–16 плоскостей с разным удалением (крупные сколы и мелкие грани), поперечник ≈ 1.
## Рёбра слегка скруглены нормалями — без «гранёного стекла». Сетки общие: щебень площадки, глыбы откосов, куски на грузе самосвала.

const VARIANTS := 12
static var _hull: Array[ArrayMesh] = []
static var _small: Array[ArrayMesh] = []

## Форма с фотосканов глыб (assets/scan/stones.json); нет файла — выпуклые тела, как раньше
static var _scan := {}
static func scan(lvl: String, i: int) -> ArrayMesh:
	if _scan.is_empty():
		_scan = {"900": [], "150": [], "60": []}; var f := FileAccess.open("res://assets/scan/stones.json", FileAccess.READ)
		if f != null:
			var J: Dictionary = JSON.parse_string(f.get_as_text())
			for l: String in J: for m: Array in J[l]:
				var v := PackedVector3Array(); var n := PackedVector3Array(); var c := PackedColorArray(); for q in range(0, m[0].size(), 3): v.append(Vector3(m[0][q], m[0][q + 1], m[0][q + 2])); n.append(Vector3(m[1][q], m[1][q + 1], m[1][q + 2])); c.append(Color.WHITE)
				var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = v; A[Mesh.ARRAY_NORMAL] = n; A[Mesh.ARRAY_COLOR] = c; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); _scan[l].append(am)
	return null if _scan[lvl].is_empty() else _scan[lvl][posmod(i, _scan[lvl].size())]
static func big(i: int) -> ArrayMesh: var m := scan("900", i); return m if m != null else hull(i)
static func hull(i: int) -> ArrayMesh:
	var sm := scan("150", i); if sm != null: return sm
	if _hull.is_empty():
		var r := RandomNumberGenerator.new(); r.seed = 1207
		for v in VARIANTS: _hull.append(_make(r, r.randi_range(13, 16)))
	return _hull[posmod(i, VARIANTS)]

## Мелочь 5–12 см: 8–9 граней — вдвое меньше треугольников, на таком размере разницы не видно
static func small(i: int) -> ArrayMesh:
	var sm := scan("60", i); if sm != null: return sm
	if _small.is_empty():
		var r := RandomNumberGenerator.new(); r.seed = 431
		for v in 6: _small.append(_make(r, r.randi_range(8, 9)))
	return _small[posmod(i, 6)]

static func _make(r: RandomNumberGenerator, n: int) -> ArrayMesh:
	var ax := Vector3(1.0, r.randf_range(0.55, 0.85), r.randf_range(0.7, 1.0)); var pl: Array[Plane] = []
	for i in n:
		var y := 1.0 - 2.0 * (i + 0.5) / n; var a := i * 2.399963 + r.randf_range(-0.4, 0.4); var q := sqrt(1.0 - y * y)
		var d := Vector3(cos(a) * q, y, sin(a) * q) + Vector3(r.randf_range(-0.28, 0.28), r.randf_range(-0.28, 0.28), r.randf_range(-0.28, 0.28))
		var nn := (d.normalized() / ax).normalized(); pl.append(Plane(nn, 0.5 * r.randf_range(0.62, 1.0) * (nn * ax).length()))
	var u: PackedVector3Array = []
	for p in Geometry3D.compute_convex_mesh_points(pl):
		var dup := false
		for w in u: if w.distance_to(p) < 0.012: dup = true; break
		if not dup: u.append(p)
	var c0 := Vector3.ZERO
	for w in u: c0 += w
	c0 /= u.size()
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f in pl:
		var on := []; var c := Vector3.ZERO
		for w in u: if absf(f.distance_to(w)) < 0.013: on.append(w); c += w
		if on.size() < 3: continue
		c /= on.size(); var e: Vector3 = (on[0] - c).normalized(); var g := f.normal.cross(e)
		on.sort_custom(func(p, q2): return atan2((p - c).dot(g), (p - c).dot(e)) > atan2((q2 - c).dot(g), (q2 - c).dot(e)))
		for i in range(1, on.size() - 1):
			for w: Vector3 in [on[0], on[i], on[i + 1]]: st.set_normal(f.normal.lerp((w - c0).normalized(), 0.28).normalized()); st.set_color(Color.WHITE); st.add_vertex(w - c0)
	return st.commit()
