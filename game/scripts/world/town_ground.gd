class_name TownGround
extends Node3D
## Покрытия вахтового городка и административной площади: асфальт на улицах и стоянках, бортовой камень, тротуарная плитка, брусчатка на аллеях городка,
## газоны с травой, дорожная разметка. План — список фигур по убыванию приоритета (дома → дорожки → отмостка → газоны); сетка строится по клеткам 3 м
## по рельефу, бордюры — отдельными камнями по границам фигур. top() отдаёт высоту покрытия над рельефом: по ней стоят люди, лавки, фонари.

const H := 0.25                 # верх тротуаров и газонов над рельефом, м (бордюр 15 см над асфальтом)
const LAWN := 2
const TILE := 1
const PAVE := 4
const BRICK := 5
const HOUSE := 9
const CELL := 3.0
const NODES := ["J_A", "J_A2", "J_CAMP", "CAMP", "GATE", "DISP"]      # узлы под асфальтом
static var _s: Array = []       # фигуры: [вид, контур, охват]
var R: Roads
var T: Terrain
var mt := {}
var lawn_tri := PackedVector2Array()      # треугольники газонов — по ним сеется трава
var _curb := []; var _garden := []; var _seen := {}; var _bank := []
var stats := {}

static func zone(x: float, z: float) -> bool:
	return (absf(x - 219.0) < 121.0 and absf(z - 188.5) < 58.5) or (absf(x - 376.0) < 39.0 and absf(z - 151.5) < 21.0)
static func paved(e: Dictionary) -> bool:
	return (e.a in NODES and e.b in NODES) or (e.a == "GATE" and e.b == "J_LF")

# ---------- план ----------
static func _add(k: int, p: PackedVector2Array) -> void:
	if p.size() < 3: return
	if Geometry2D.is_polygon_clockwise(p): p.reverse()
	var r := Rect2(p[0], Vector2.ZERO)
	for v in p: r = r.expand(v)
	_s.append([k, p, r])
static func rect(x0: float, z0: float, x1: float, z1: float, rr := 0.0) -> PackedVector2Array:
	if rr <= 0.0: return PackedVector2Array([Vector2(x0, z0), Vector2(x1, z0), Vector2(x1, z1), Vector2(x0, z1)])
	var o := PackedVector2Array()
	for c: Array in [[x1 - rr, z0 + rr, -PI / 2], [x1 - rr, z1 - rr, 0.0], [x0 + rr, z1 - rr, PI / 2], [x0 + rr, z0 + rr, PI]]:
		for i in 7: var a: float = c[2] + PI / 2 * i / 6.0; o.append(Vector2(c[0] + cos(a) * rr, c[1] + sin(a) * rr))
	return o
static func disc(x: float, z: float, r: float, n := 28) -> PackedVector2Array:
	var o := PackedVector2Array(); for i in n: o.append(Vector2(x + cos(i * TAU / n) * r, z + sin(i * TAU / n) * r))
	return o
## Дорожка по плавной кривой через точки
static func _way(k: int, pts: Array, w: float) -> void:
	var c := PackedVector2Array(); var n := pts.size()
	if n == 2: c = PackedVector2Array([pts[0], pts[1]])
	else:
		for i in n - 1:
			var p0: Vector2 = pts[maxi(i - 1, 0)]; var p1: Vector2 = pts[i]; var p2: Vector2 = pts[i + 1]; var p3: Vector2 = pts[mini(i + 2, n - 1)]; var m := maxi(2, int(p1.distance_to(p2) / 1.2))
			for q in m: c.append(p1.cubic_interpolate(p2, p0, p3, float(q) / m))
		c.append(pts[n - 1])
	for p in Geometry2D.offset_polyline(c, w * 0.5, Geometry2D.JOIN_ROUND, Geometry2D.END_BUTT): if not Geometry2D.is_polygon_clockwise(p): _add(k, p)

static func plan() -> Array:
	if not _s.is_empty(): return _s
	var cx := [260.2, 287.0, 313.8]; var hw := 7.28; var z0 := 156.97; var z1 := 165.47; var z2 := 219.15
	# дома
	_add(HOUSE, rect(155.0, 162.0, 185.0, 174.0)); _add(HOUSE, rect(196.0, 164.5, 204.0, 171.5)); _add(HOUSE, rect(218.0, 162.0, 238.0, 174.0))
	_add(HOUSE, rect(252.84, z0, 321.16, z1)); for x: float in cx: _add(HOUSE, rect(x - hw, z1 - 0.1, x + hw, z2))
	# зелень у фасадов
	_add(LAWN, rect(156.0, 160.75, 166.6, 162.0)); _add(LAWN, rect(173.4, 160.75, 178.6, 162.0)); _add(LAWN, rect(219.0, 160.9, 224.6, 162.0)); _add(LAWN, rect(231.4, 160.9, 237.0, 162.0))
	# административная площадь: переходы, тротуар вдоль фасадов, подходы к дверям, площадка остановки
	_add(TILE, rect(168.2, 132.2, 171.8, 135.1)); _add(TILE, rect(246.2, 132.2, 249.8, 135.1))
	_add(TILE, rect(150.0, 157.2, 240.0, 160.4)); _add(TILE, rect(166.6, 160.3, 173.4, 162.0)); _add(TILE, rect(178.6, 160.3, 191.5, 162.0)); _add(TILE, rect(195.6, 160.3, 198.8, 164.6)); _add(TILE, rect(224.6, 160.3, 231.4, 162.0))
	_add(TILE, rect(242.0, 148.2, 254.0, 151.4)); _add(TILE, rect(246.4, 151.3, 249.8, 153.7))
	# городок: площадь у входа, аллеи, дворики — брусчатка
	_add(BRICK, disc(287.0, 153.9, 4.4)); _add(BRICK, disc(287.0, 232.6, 4.6)); _add(BRICK, disc(273.6, 194.0, 3.1)); _add(BRICK, disc(300.4, 190.0, 3.1)); _add(BRICK, disc(273.4, 172.6, 2.7)); _add(BRICK, disc(300.6, 209.0, 2.7))
	_add(PAVE, rect(239.4, 153.6, 336.5, z0)); _add(PAVE, rect(248.6, 156.9, 252.84, 163.2)); _add(PAVE, rect(321.16, 156.9, 325.4, 163.2))
	_way(PAVE, [Vector2(245.6, 156.5), Vector2(246.1, 172.0), Vector2(245.0, 190.0), Vector2(246.2, 208.0), Vector2(247.4, 219.0), Vector2(250.2, 224.6)], 2.4)
	_way(PAVE, [Vector2(328.6, 156.5), Vector2(328.0, 172.0), Vector2(329.2, 190.0), Vector2(328.2, 208.0), Vector2(326.6, 219.0), Vector2(323.8, 224.6)], 2.4)
	_way(PAVE, [Vector2(249.4, 224.5), Vector2(268.0, 224.8), Vector2(287.0, 224.2), Vector2(306.0, 224.8), Vector2(324.6, 224.5)], 3.0)
	for x: float in cx: _add(PAVE, rect(x - 2.4, z2 - 0.1, x + 2.4, 224.4))
	_way(PAVE, [Vector2(273.4, 166.5), Vector2(273.3, 172.6), Vector2(274.0, 183.0), Vector2(273.6, 194.0), Vector2(273.0, 206.0), Vector2(273.6, 217.0), Vector2(273.9, 224.6)], 2.0)
	_way(PAVE, [Vector2(300.4, 166.5), Vector2(300.8, 178.0), Vector2(300.4, 190.0), Vector2(300.0, 200.0), Vector2(300.6, 209.0), Vector2(300.4, 217.0), Vector2(300.1, 224.6)], 2.0)
	_way(PAVE, [Vector2(287.0, 224.0), Vector2(287.0, 233.0)], 2.6); _way(PAVE, [Vector2(284.0, 232.0), Vector2(279.5, 233.6), Vector2(274.0, 234.2)], 1.8); _add(PAVE, disc(274.0, 234.2, 4.0))
	_way(PAVE, [Vector2(252.4, 225.0), Vector2(249.6, 229.0), Vector2(247.0, 231.0)], 1.8); _add(PAVE, rect(244.6, 229.6, 249.4, 234.6, 0.8)); _way(PAVE, [Vector2(321.8, 225.0), Vector2(324.6, 229.0), Vector2(327.0, 231.0)], 1.8); _add(PAVE, rect(324.6, 229.6, 329.4, 234.6, 0.8))
	_way(PAVE, [Vector2(290.0, 232.0), Vector2(296.0, 231.0), Vector2(300.0, 230.4)], 1.8); _way(PAVE, [Vector2(260.2, 225.5), Vector2(260.2, 235.6)], 1.4); _add(PAVE, rect(256.2, 235.4, 264.2, 239.8))
	# отмостка по стенам
	_add(TILE, rect(154.1, 161.1, 185.9, 174.9)); _add(TILE, rect(195.1, 163.6, 204.9, 172.4)); _add(TILE, rect(217.1, 161.1, 238.9, 174.9)); _add(TILE, rect(252.0, z0 - 0.1, 322.0, z1 + 0.85)); for x: float in cx: _add(TILE, rect(x - hw - 0.85, z1, x + hw + 0.85, z2 + 0.85))
	# газоны: вдоль улицы, островки, у стоянки, вокруг корпусов, городок
	for q: Array in [[141.0, 168.4], [171.6, 203.0], [223.0, 246.4], [249.6, 330.0]]: _add(LAWN, rect(q[0], 132.2, q[1], 135.1))
	for q: Array in [[150.0, 167.9], [172.1, 196.0], [217.0, 239.0]]: _add(LAWN, rect(q[0], 146.3, q[1], 149.4, 1.4))
	_add(LAWN, rect(103.0, 160.6, 150.1, 164.0)); _add(LAWN, rect(98.9, 146.5, 101.8, 164.0)); _add(LAWN, rect(101.7, 162.0, 103.1, 164.0)); _add(LAWN, rect(149.0, 160.3, 239.5, 180.0))
	_add(LAWN, rect(239.4, 151.4, 242.1, 153.7)); _add(LAWN, rect(242.0, 151.3, 246.5, 153.7)); _add(LAWN, rect(249.7, 151.3, 336.5, 153.7)); _add(LAWN, rect(239.4, 156.9, 336.5, 245.4))
	# стоянка работников за КПП
	_add(TILE, rect(366.2, 145.6, 410.4, 147.0)); _add(LAWN, rect(366.2, 142.4, 411.9, 145.7)); _add(LAWN, rect(410.3, 145.6, 411.9, 170.2)); _add(LAWN, rect(366.2, 167.9, 410.4, 170.2))
	return _s

static func kind_at(x: float, z: float) -> int:
	if not zone(x, z): return 0
	var p := Vector2(x, z)
	for s: Array in plan(): if (s[2] as Rect2).has_point(p) and Geometry2D.is_point_in_polygon(p, s[1]): return s[0]
	return 0
## Высота покрытия над рельефом (0 — тротуара и газона здесь нет)
static func top(x: float, z: float) -> float:
	var k := kind_at(x, z); return 0.0 if k == 0 or k == HOUSE else H

# ---------- сборка ----------
func _mat(kind: int, id: String, scl := 2.4, tone := Vector3.ONE) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/town.gdshader"); T.maps.bind(m); m.set_shader_parameter("kind", kind); m.set_shader_parameter("pav_scl", scl); m.set_shader_parameter("pav_tone", tone)
	for q: Array in [["tx_d", "diff"], ["tx_n", "nor"], ["tx_a", "arm"]]: m.set_shader_parameter(q[0], PBR.tex(id, q[1]))
	m.set_shader_parameter("snow_d", PBR.tex("snow_02", "diff")); m.set_shader_parameter("lf_sdf", R.side.sdf); T.maps.mats.append(m); return m

func setup(r: Roads, t: Terrain, noise: Texture2D) -> void:
	R = r; T = t; name = "TownGround"; var t0 := Time.get_ticks_msec(); plan()
	mt = {0: _mat(0, "asphalt_02"), TILE: _mat(1, "concrete_pavement_02", 2.4, Vector3(1.0, 0.99, 0.97)), LAWN: _mat(2, "leafy_grass"), 3: _mat(3, "concrete_wall_003"), PAVE: _mat(4, "herringbone_pavement", 2.0, Vector3(1.04, 1.0, 0.96)), BRICK: _mat(4, "brick_pavement_02", 2.0, Vector3(1.0, 0.94, 0.88))}
	for m: ShaderMaterial in mt.values(): m.set_shader_parameter("noise_tex", noise)
	for e: Dictionary in R.edges: if paved(e): e.mesh.material_override = mt[0]
	for id: String in NODES: if R.jm.has(id): R.jm[id].material_override = mt[0]
	for p: Array in R.pads: if zone(p[0].x, p[0].y): p[1].material_override = mt[0]
	_slabs(); _edges(); _curbs(); print("городок: покрытия ", Time.get_ticks_msec() - t0, " мс; ", stats)

func _slabs() -> void:
	var st := {}; for k: int in [TILE, LAWN, PAVE, BRICK]: st[k] = [PackedVector3Array(), PackedVector3Array()]
	var done := {}; var area := {TILE: 0.0, LAWN: 0.0, PAVE: 0.0, BRICK: 0.0}
	for s: Array in _s:
		if s[0] == HOUSE: continue
		var r: Rect2 = s[2]
		for j in range(int(floor(r.position.y / CELL)), int(ceil(r.end.y / CELL))):
			for i in range(int(floor(r.position.x / CELL)), int(ceil(r.end.x / CELL))):
				var key := Vector2i(i, j); if done.has(key): continue
				done[key] = true; var cr := Rect2(i * CELL, j * CELL, CELL, CELL); var rest: Array = [rect(cr.position.x, cr.position.y, cr.end.x, cr.end.y)]
				for q: Array in _s:
					if rest.is_empty(): break
					if not (q[2] as Rect2).intersects(cr): continue
					var nx := []
					for p: PackedVector2Array in rest:
						if q[0] != HOUSE: for c in Geometry2D.intersect_polygons(p, q[1]): area[q[0]] += _fill(st[q[0]], c, q[0])
						for c in Geometry2D.clip_polygons(p, q[1]): nx.append(c)
					rest = nx
	for k: int in st:
		if st[k][0].is_empty(): continue
		var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = st[k][0]; a[Mesh.ARRAY_NORMAL] = st[k][1]; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		var mi := MeshInstance3D.new(); mi.mesh = am; mi.material_override = mt[k]; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.extra_cull_margin = 3.0; add_child(mi); R._surface_body(mi)
	stats = {"плитка, м²": int(area[TILE]), "брусчатка": int(area[PAVE] + area[BRICK]), "газон": int(area[LAWN])}

func _fill(o: Array, c: PackedVector2Array, k: int) -> float:
	if Geometry2D.is_polygon_clockwise(c): return 0.0                                  # отверстие
	var ix := Geometry2D.triangulate_polygon(c); var sum := 0.0
	for i in range(0, ix.size(), 3):
		var a := c[ix[i]]; var b := c[ix[i + 1]]; var d := c[ix[i + 2]]; var cr := (b - a).cross(d - a); if absf(cr) < 1e-5: continue
		if cr < 0.0: var q := b; b = d; d = q
		for v: Vector2 in [a, b, d]: o[0].append(Vector3(v.x, T.height_at(v.x, v.y) + H, v.y)); o[1].append(Vector3.UP)      # обход по часовой — лицом вверх
		if k == LAWN: lawn_tri.append_array([a, b, d])
		sum += absf(cr) * 0.5
	return sum

func _edges() -> void:
	for s: Array in _s:
		if s[0] == HOUSE: continue
		var p: PackedVector2Array = s[1]; var n := p.size()
		for q in n:
			var a := p[q]; var b := p[(q + 1) % n]; var L := a.distance_to(b); if L < 0.04: continue
			var d := (b - a) / L; var out := Vector2(d.y, -d.x); var m := maxi(1, int(round(L)))
			for i in m:
				var u := a.lerp(b, float(i) / m); var v := a.lerp(b, float(i + 1) / m); var c := (u + v) * 0.5; var ki := kind_at(c.x - out.x * 0.06, c.y - out.y * 0.06); if ki != s[0]: continue
				var ko := kind_at(c.x + out.x * 0.06, c.y + out.y * 0.06); if ko == ki or ko == HOUSE: continue
				var key := Vector2i(roundi(c.x * 5.0), roundi(c.y * 5.0)); if _seen.has(key): continue
				if ko == 0:
					var w := c + out * 0.35
					if R.lift_at(w.x, w.y) > 0.0: _curb.append([u, v]); _seen[key] = true
					else: _garden.append([u, v]); _bank.append([u, v, out]); _seen[key] = true
				elif ko == LAWN or ki == LAWN: _garden.append([u, v]); _seen[key] = true

## Бортовой камень: фаски, верх на 2 см выше плитки; w — ширина, местная ось y = 0 — уровень асфальта
static func stone_mesh(w: float, ch: float) -> ArrayMesh:
	var pr := [Vector2(-w * 0.5, -0.12), Vector2(-w * 0.5, 0.16 - ch), Vector2(-w * 0.5 + ch, 0.16), Vector2(w * 0.5 - ch, 0.16), Vector2(w * 0.5, 0.16 - ch), Vector2(w * 0.5, -0.12)]
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in pr.size() - 1:
		var a: Vector2 = pr[i]; var b: Vector2 = pr[i + 1]; var n := Vector3(0.0, (b.x - a.x), -(b.y - a.y)).normalized()
		for v: Array in [[-0.5, a], [0.5, b], [0.5, a], [-0.5, a], [-0.5, b], [0.5, b]]: st.set_normal(n); st.add_vertex(Vector3(v[0], v[1].y, v[1].x))
	for sx: float in [-0.5, 0.5]:
		for i in range(1, pr.size() - 1):
			var t := [pr[0], pr[i], pr[i + 1]]; if sx > 0.0: t.reverse()
			for v: Vector2 in t: st.set_normal(Vector3(signf(sx), 0, 0)); st.add_vertex(Vector3(sx, v.y, v.x))
	return st.commit()
func _curbs() -> void:
	for q: Array in [[_curb, stone_mesh(0.15, 0.018), 0.11], [_garden, stone_mesh(0.08, 0.010), H - 0.135]]:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = q[1]; mm.instance_count = q[0].size(); var i := 0
		for e: Array in q[0]:
			var c: Vector2 = (e[0] + e[1]) * 0.5; var d: Vector2 = e[1] - e[0]; var L := d.length(); d /= L; var j := lf(c)
			var ya := T.height_at(e[0].x, e[0].y); var yb := T.height_at(e[1].x, e[1].y); var xa := Vector3(d.x, (yb - ya) / L, d.y)
			mm.set_instance_transform(i, Transform3D(Basis(xa * (L - 0.007), Vector3(0.0, 1.0, 0.0), Vector3(-d.y, 0.0, d.x)).rotated(Vector3.UP, (j - 0.5) * 0.012), Vector3(c.x, (ya + yb) * 0.5 + float(q[2]) + (j - 0.5) * 0.008, c.y))); i += 1
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = mt[3]; add_child(mi)
	stats["бордюр, м"] = _curb.size(); stats["поребрик, м"] = _garden.size()
	# откос газона к степи там, где дальше нет ни дороги, ни плитки
	var v := PackedVector3Array(); var nr := PackedVector3Array(); var pn := {}; const W := 0.9
	var pt := func(p: Vector2, y: float) -> Vector3: return Vector3(p.x, T.height_at(p.x, p.y) + y, p.y)
	for e: Array in _bank:
		var a: Vector2 = e[0]; var b: Vector2 = e[1]; var o: Vector2 = e[2]; var n := Vector3(o.x * 0.32, 1.0, o.y * 0.32).normalized()
		for q: Vector3 in [pt.call(a, H), pt.call(b, H), pt.call(b + o * W, -0.06), pt.call(a, H), pt.call(b + o * W, -0.06), pt.call(a + o * W, -0.06)]: v.append(q); nr.append(n)
		for p: Vector2 in [a, b]:
			var k := Vector2i(roundi(p.x * 20.0), roundi(p.y * 20.0)); if not pn.has(k): pn[k] = [p, o]; continue
			var o2: Vector2 = pn[k][1]; if o2.dot(o) > 0.999: continue
			var t := [pt.call(p, H), pt.call(p + o * W, -0.06), pt.call(p + o2 * W, -0.06)]; if (o.cross(o2)) < 0.0: t = [t[0], t[2], t[1]]
			for q: Vector3 in t: v.append(q); nr.append(n)
	if not v.is_empty():
		for i in range(0, v.size(), 3): if (v[i + 1] - v[i]).cross(v[i + 2] - v[i]).y > 0.0: var q := v[i + 1]; v[i + 1] = v[i + 2]; v[i + 2] = q
		var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_NORMAL] = nr; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); var mi := MeshInstance3D.new(); mi.mesh = am; mi.material_override = mt[LAWN]; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi)
static func lf(p: Vector2) -> float: return fposmod(sin(p.dot(Vector2(12.9898, 78.233))) * 43758.5453, 1.0)

## Верх проезжей части (асфальт), м над уровнем моря — для разметки
func road_y(x: float, z: float) -> float:
	var l := R.lift_at(x, z)
	for p: Array in Layout.PAVED: if x > p[0] + 0.5 and x < p[2] - 0.5 and z > p[1] + 0.5 and z < p[3] - 0.5: l = maxf(l, Roads.LIFT_PAD)
	return T.height_at(x, z) + l
