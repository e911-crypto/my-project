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
const SLAB := 7                 # дорожка из крупных бетонных плит — к проходной (эталон КПП 25.12.2026)
const ASPH := 6                 # проезды по дворам: хоздвор столовой, пожарный проезд городка — асфальт вровень с тротуаром
const LOW := 0.125              # пониженный борт у переходов и въездов
const CELL := 3.0
const NODES := ["J_A", "J_A2", "J_CAMP", "CAMP", "GATE", "DISP"]      # узлы под асфальтом
static var me: TownGround = null
static var _s: Array = []       # фигуры: [вид, контур, охват, пандус: [ось 0 — x / 1 — z, от, высота, до, высота] или null]
var R: Roads
var T: Terrain
var mt := {}
var lawn_tri := PackedVector2Array()      # треугольники газонов — по ним сеется трава
var _curb := []; var _garden := []; var _seen := {}; var _bank := []; var _fr := []; var fringe := {}      # fringe: клетка 0,5 м → 1…0 — кромка газона, где трава сходит на нет
var stats := {}

static func zone(x: float, z: float) -> bool:
	return (absf(x - 219.0) < 121.0 and absf(z - 188.5) < 58.5) or (absf(x - 376.0) < 39.0 and absf(z - 151.5) < 21.0) or (absf(x - 176.0) < 27.0 and absf(z - 111.0) < 21.0)
static func paved(e: Dictionary) -> bool:
	return (e.a in NODES and e.b in NODES) or (e.a == "GATE" and e.b == "J_LF")

# ---------- план ----------
static func _add(k: int, p: PackedVector2Array, ramp = null) -> void:
	if p.size() < 3: return
	if Geometry2D.is_polygon_clockwise(p): p.reverse()
	var r := Rect2(p[0], Vector2.ZERO)
	for v in p: r = r.expand(v)
	_s.append([k, p, r, ramp])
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
static var walks: Array = []      # дорожки из плит: [ось, ширина] — им нужны бортики, швы и трава по кромке
static func _way(k: int, pts: Array, w: float) -> void:
	var c := PackedVector2Array(); var n := pts.size()
	if n == 2: c = PackedVector2Array([pts[0], pts[1]])
	else:
		for i in n - 1:
			var p0: Vector2 = pts[maxi(i - 1, 0)]; var p1: Vector2 = pts[i]; var p2: Vector2 = pts[i + 1]; var p3: Vector2 = pts[mini(i + 2, n - 1)]; var m := maxi(2, int(p1.distance_to(p2) / 1.2))
			for q in m: c.append(p1.cubic_interpolate(p2, p0, p3, float(q) / m))
		c.append(pts[n - 1])
	if k == SLAB: walks.append([c, w])
	for p in Geometry2D.offset_polyline(c, w * 0.5, Geometry2D.JOIN_ROUND, Geometry2D.END_BUTT): if not Geometry2D.is_polygon_clockwise(p): _add(k, p)

static func plan() -> Array:
	if not _s.is_empty(): return _s
	var cx := [260.2, 287.0, 313.8]; var hw := 7.28; var z0 := 156.97; var z1 := 165.47; var z2 := 219.15
	# дома
	_add(HOUSE, rect(155.0, 162.0, 185.0, 174.0)); _add(HOUSE, rect(196.0, 164.5, 204.0, 171.5)); _add(HOUSE, rect(218.0, 162.0, 238.0, 174.0))
	_add(HOUSE, rect(252.84, z0, 321.16, z1)); for x: float in cx: _add(HOUSE, rect(x - hw, z1 - 0.1, x + hw, z2))
	Alley.ground()
	# пандусы пониженного борта: переход к ремонтной зоне, вход АБК, заезд хоздвора, пожарный проезд
	_add(TILE, rect(168.2, 133.7, 171.8, 135.1), [1, 133.7, H, 135.1, LOW]); _add(TILE, rect(168.2, 146.3, 171.8, 147.3), [1, 146.3, LOW, 147.3, H]); _add(TILE, rect(168.2, 148.4, 171.8, 149.4), [1, 148.4, H, 149.4, LOW]); _add(TILE, rect(168.2, 157.2, 171.8, 158.3), [1, 157.2, LOW, 158.3, H])
	_add(ASPH, rect(207.0, 157.2, 213.6, 158.6), [1, 157.2, LOW, 158.6, H]); _add(ASPH, rect(337.0, 152.0, 340.5, 153.4), [1, 152.0, LOW, 153.4, H]); _add(TILE, rect(156.2, 91.9, 158.4, 93.2), [1, 91.9, 0.10, 93.2, H])
	# зелень у фасадов
	_add(LAWN, rect(156.0, 160.75, 166.6, 162.0)); _add(LAWN, rect(173.4, 160.75, 178.6, 162.0)); _add(LAWN, rect(219.0, 160.9, 224.6, 162.0)); _add(LAWN, rect(231.4, 160.9, 237.0, 162.0))
	# административная площадь: переход, тротуар вдоль фасадов, подходы к каждой двери и лестнице, площадка остановки
	_add(TILE, rect(168.2, 147.3, 171.8, 148.4)); _add(TILE, rect(168.2, 130.6, 171.8, 133.7))
	_add(TILE, rect(150.0, 157.2, 240.0, 160.4)); _add(TILE, rect(166.6, 160.3, 173.4, 162.0)); _add(TILE, rect(178.6, 160.3, 191.5, 162.0)); _add(TILE, rect(195.6, 160.3, 198.8, 164.6)); _add(TILE, rect(204.5, 160.3, 206.6, 165.0)); _add(TILE, rect(224.6, 160.3, 231.4, 162.0)); _add(TILE, rect(152.6, 160.3, 155.1, 163.4))
	_add(TILE, rect(102.8, 160.6, 150.1, 162.3))                                                                              # вдоль стоянки служебных машин
	_add(TILE, rect(242.0, 148.2, 254.0, 151.4)); _add(TILE, rect(246.4, 151.3, 249.8, 153.7))
	_add(TILE, rect(336.4, 153.6, 341.2, 155.6)); _way(SLAB, [Vector2(341.1, 154.5), Vector2(343.2, 153.2), Vector2(345.0, 152.2), Vector2(347.6, 152.2), Vector2(350.6, 151.0), Vector2(353.6, 148.8), Vector2(358.0, 147.6), Vector2(366.4, 146.4)], 1.7)      # проходная → парковка работников
	_add(TILE, rect(331.0, 146.3, 342.3, 147.7, 0.6))                                                                         # островок у шлагбаума: знаки выезда
	# курительный дворик между АБК и диспетчерской
	_way(TILE, [Vector2(190.6, 160.3), Vector2(190.8, 166.0), Vector2(190.6, 174.2)], 1.6); _add(PAVE, rect(187.2, 173.8, 194.0, 178.6, 0.7))
	# дорожка от перехода к ремонтной зоне, складу и площадке отходов
	_way(TILE, [Vector2(170.0, 131.0), Vector2(169.4, 125.4), Vector2(165.6, 120.6), Vector2(160.2, 117.6), Vector2(157.5, 112.6), Vector2(157.3, 106.0), Vector2(157.3, 93.1)], 2.2); _way(TILE, [Vector2(168.6, 123.4), Vector2(172.4, 119.0), Vector2(176.4, 117.1), Vector2(179.2, 117.0)], 1.8)
	# хоздвор столовой и пожарный проезд городка с площадкой ТБО (до жилых крыльев не менее 20 м)
	_add(ASPH, rect(207.0, 160.3, 213.6, 182.4, 1.2)); _add(ASPH, rect(213.4, 175.5, 240.0, 182.4)); _add(ASPH, rect(337.0, 153.4, 340.5, 244.6)); _add(TILE, rect(332.4, 235.4, 337.1, 242.6))
	# городок: площадь у входа, аллеи, дворики — брусчатка
	_add(BRICK, disc(287.0, 153.9, 4.4)); _add(BRICK, disc(287.0, 232.6, 4.6)); _add(BRICK, disc(273.6, 194.0, 3.1)); _add(BRICK, disc(300.4, 190.0, 3.1)); _add(BRICK, disc(273.4, 172.6, 2.7)); _add(BRICK, disc(300.6, 209.0, 2.7))
	_add(PAVE, rect(239.4, 153.6, 336.5, z0)); _add(PAVE, rect(248.6, 156.9, 252.84, 166.4)); _add(PAVE, rect(321.16, 156.9, 325.4, 166.4))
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
	_add(TILE, rect(154.1, 161.1, 185.9, 174.9)); _add(TILE, rect(195.1, 163.6, 204.9, 172.4)); _add(TILE, rect(217.1, 161.1, 238.9, 175.5)); _add(TILE, rect(252.0, z0 - 0.1, 322.0, z1 + 0.85)); for x: float in cx: _add(TILE, rect(x - hw - 0.85, z1, x + hw + 0.85, z2 + 0.85))
	# газоны: вдоль улицы, островки, у стоянки, вокруг корпусов, городок
	for q: Array in [[141.0, 168.2], [171.8, 203.0], [223.0, 344.0]]: _add(LAWN, rect(q[0], 132.2, q[1], 135.1))
	for q: Array in [[150.0, 168.4], [171.6, 196.0], [217.0, 239.0]]: _add(LAWN, rect(q[0], 146.3, q[1], 149.4, 1.4))
	_add(LAWN, rect(103.0, 162.2, 150.1, 166.0)); _add(LAWN, rect(98.9, 146.5, 101.8, 166.0)); _add(LAWN, rect(101.7, 162.2, 103.1, 166.0)); _add(LAWN, rect(149.0, 160.3, 240.6, 184.6))
	_add(LAWN, rect(239.4, 151.4, 242.1, 153.7)); _add(LAWN, rect(242.0, 151.3, 246.5, 153.7)); _add(LAWN, rect(249.7, 151.3, 336.5, 153.7)); _add(LAWN, rect(239.4, 156.9, 337.1, 245.4)); _add(LAWN, rect(336.4, 151.3, 337.1, 157.0)); _add(LAWN, rect(340.4, 155.5, 341.0, 245.4))
	# стоянка работников за КПП
	_add(TILE, rect(366.2, 145.6, 410.4, 147.0)); _add(LAWN, rect(366.2, 142.4, 411.9, 145.7)); _add(LAWN, rect(410.3, 145.6, 411.9, 170.2)); _add(LAWN, rect(366.2, 167.9, 410.4, 170.2))
	return _s

static func at(x: float, z: float) -> Array:
	if not zone(x, z): return []
	var p := Vector2(x, z)
	for s: Array in plan(): if (s[2] as Rect2).has_point(p) and Geometry2D.is_point_in_polygon(p, s[1]): return s
	return []
static func kind_at(x: float, z: float) -> int:
	var s := at(x, z); return 0 if s.is_empty() else s[0]
## Высота фигуры над рельефом: H, на пандусе — по уклону
static func rise(s: Array, x: float, z: float) -> float:
	if s[3] == null: return 0.07 if s[0] == SLAB else H      # плиты лежат почти на земле: без бордюра и без газонного откоса (эталон КПП)
	var r: Array = s[3]; return remap(clampf(z if r[0] == 1 else x, r[1], r[3]), r[1], r[3], r[2], r[4])
## Высота покрытия над рельефом (0 — тротуара и газона здесь нет)
static func top(x: float, z: float) -> float:
	var s := at(x, z); return 0.0 if s.is_empty() or s[0] == HOUSE else rise(s, x, z)

# ---------- сборка ----------
func _mat(kind: int, id: String, scl := 2.4, tone := Vector3.ONE) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/town.gdshader"); T.maps.bind(m); for q: Array in [["d", "diff"], ["n", "nor"], ["a", "arh"]]: m.set_shader_parameter("dg_pad_" + q[0], PBR.tex("rock_ground", q[1]))      # щебень обочины: без него языки щебня выходили белыми
	m.set_shader_parameter("kind", kind); m.set_shader_parameter("pav_scl", scl); m.set_shader_parameter("pav_tone", tone)
	for q: Array in [["tx_d", "diff"], ["tx_n", "nor"], ["tx_a", "arm"]]: m.set_shader_parameter(q[0], PBR.tex(id, q[1]))
	m.set_shader_parameter("snow_d", PBR.tex("snow_02", "diff")); m.set_shader_parameter("lf_sdf", R.side.sdf); T.maps.mats.append(m); return m

func setup(r: Roads, t: Terrain, noise: Texture2D) -> void:
	me = self; R = r; T = t; name = "TownGround"; var t0 := Time.get_ticks_msec(); plan()
	mt = {0: _mat(0, "asphalt_pit_lane"), TILE: _mat(1, "concrete_pavement", 1.8, Vector3(0.82, 0.84, 0.86)), LAWN: _mat(2, "grass_ground"), 3: _mat(3, "concrete_pavement_02"), PAVE: _mat(4, "herringbone_pavement_02", 2.48, Vector3(0.92, 0.94, 0.95)), BRICK: _mat(4, "herringbone_pavement_02", 2.48, Vector3(0.86, 0.80, 0.76))}
	mt[SLAB] = _mat(1, "concrete_pavement", 2.6, Vector3(0.64, 0.63, 0.60)); mt[SLAB].set_shader_parameter("pav_unit", Vector2(1.6, 1.7)); mt[SLAB].set_shader_parameter("pav_sat", 0.25)
	mt[FRINGE] = _mat(2, "grass_ground"); mt[FRINGE].shader = load("res://shaders/town_fringe.gdshader"); mt[ASPH] = mt[0]; mt[TILE].set_shader_parameter("pav_unit", Vector2(0.6, 0.3)); mt[TILE].set_shader_parameter("pav_sat", 0.45); mt[PAVE].set_shader_parameter("pav_unit", Vector2(0.207, 0.207)); mt[PAVE].set_shader_parameter("pav_sat", 0.55); mt[BRICK].set_shader_parameter("pav_ang", 0.785); mt[BRICK].set_shader_parameter("pav_red", 1.0)
	for m: ShaderMaterial in mt.values(): m.set_shader_parameter("noise_tex", noise)
	for e: Dictionary in R.edges: if paved(e): e.mesh.material_override = mt[0]
	for id: String in NODES: if R.jm.has(id): R.jm[id].material_override = mt[0]
	for p: Array in R.pads: if zone(p[0].x, p[0].y): p[1].material_override = mt[0]
	_slabs(); _walk_trim(); _edges(); _curbs(); _fringes(); _ends(); _marks(); print("городок: покрытия ", Time.get_ticks_msec() - t0, " мс; ", stats)

func _slabs() -> void:
	var st := {}; for k: int in [TILE, LAWN, PAVE, BRICK, ASPH, SLAB]: st[k] = [PackedVector3Array(), PackedVector3Array()]
	var done := {}; var area := {TILE: 0.0, LAWN: 0.0, PAVE: 0.0, BRICK: 0.0, ASPH: 0.0, SLAB: 0.0}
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
						if q[0] != HOUSE: for c in Geometry2D.intersect_polygons(p, q[1]): area[q[0]] += _fill(st[q[0]], c, q)
						for c in Geometry2D.clip_polygons(p, q[1]): nx.append(c)
					rest = nx
	for k: int in st:
		if st[k][0].is_empty(): continue
		var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = st[k][0]; a[Mesh.ARRAY_NORMAL] = st[k][1]; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		var mi := MeshInstance3D.new(); mi.mesh = am; mi.material_override = mt[k]; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.extra_cull_margin = 3.0; add_child(mi); R._surface_body(mi)
	stats = {"плитка, м²": int(area[TILE]), "брусчатка": int(area[PAVE] + area[BRICK]), "газон": int(area[LAWN])}

func _fill(o: Array, c: PackedVector2Array, s: Array) -> float:
	if Geometry2D.is_polygon_clockwise(c): return 0.0                                  # отверстие
	var ix := Geometry2D.triangulate_polygon(c); var sum := 0.0
	for i in range(0, ix.size(), 3):
		var a := c[ix[i]]; var b := c[ix[i + 1]]; var d := c[ix[i + 2]]; var cr := (b - a).cross(d - a); if absf(cr) < 1e-5: continue
		if cr < 0.0: var q := b; b = d; d = q
		for v: Vector2 in [a, b, d]: o[0].append(Vector3(v.x, T.height_at(v.x, v.y) + rise(s, v.x, v.y), v.y)); o[1].append(Vector3.UP)      # обход по часовой — лицом вверх
		if s[0] == LAWN: lawn_tri.append_array([a, b, d])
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
				var u := a.lerp(b, float(i) / m); var v := a.lerp(b, float(i + 1) / m); var c := (u + v) * 0.5; var si := at(c.x - out.x * 0.06, c.y - out.y * 0.06); if si != s: continue
				var so := at(c.x + out.x * 0.06, c.y + out.y * 0.06); var ki: int = si[0]; var ko: int = 0 if so.is_empty() else so[0]; if ko == HOUSE: continue
				var hi := rise(si, c.x, c.y); var ho := 0.0 if ko == 0 else rise(so, c.x, c.y); if ko == ki and absf(hi - ho) < 0.012: continue
				var key := Vector2i(roundi(c.x * 5.0), roundi(c.y * 5.0)); if _seen.has(key): continue
				if ko == 0:
					var w := c + out * 0.35
					if hi < 0.16: _seen[key] = true                                       # пониженный борт — без камня
					elif R.lift_at(w.x, w.y) > 0.0: _curb.append([u, v]); _seen[key] = true
					elif ki == LAWN: _fr.append([u, v, out]); _seen[key] = true                # газон переходит в степь без камня: трава редеет неровной кромкой
					else: _garden.append([u, v]); _bank.append([u, v, out]); _seen[key] = true
				elif ko == LAWN or ki == LAWN or ko == ki or ko == ASPH or ki == ASPH: _garden.append([u, v]); _seen[key] = true

## Дорожка из плит: тонкий бортик по обеим кромкам и поперечные швы через 1,5 м по ходу дорожки
func _walk_trim() -> void:
	var lip := []; var sv := PackedVector3Array(); var sn := PackedVector3Array()
	var y := func(p: Vector2, h: float) -> Vector3: return Vector3(p.x, T.height_at(p.x, p.y) + h, p.y)
	for wk: Array in walks:
		var c: PackedVector2Array = wk[0]; var hw: float = float(wk[1]) * 0.5; var s := 0.0; var next := 0.75
		for i in c.size() - 1:
			var a := c[i]; var b := c[i + 1]; var L := a.distance_to(b); if L < 0.01: continue
			var d := (b - a) / L; var nr := Vector2(-d.y, d.x)
			var dn := d if i + 2 >= c.size() else (c[i + 2] - b).normalized(); var dp := d if i == 0 else (a - c[i - 1]).normalized()
			var na := (nr + Vector2(-dp.y, dp.x)).normalized(); var nb := (nr + Vector2(-dn.y, dn.x)).normalized()
			for side: float in [-1.0, 1.0]: lip.append([a + na * side * (hw + 0.035), b + nb * side * (hw + 0.035)])
			while next < s + L:
				var p := a + d * (next - s); var t := d * 0.013; var e := nr * hw
				for q: Vector2 in [p - t - e, p + t - e, p + t + e, p - t - e, p + t + e, p - t + e]: sv.append(y.call(q, 0.079)); sn.append(Vector3.UP)
				next += 1.5
			s += L
	if lip.is_empty(): return
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = stone_mesh(0.07, 0.010); mm.instance_count = lip.size()
	for i in lip.size():
		var a: Vector2 = lip[i][0]; var b: Vector2 = lip[i][1]; var mid := (a + b) * 0.5; var d := b - a; var L := d.length(); d /= L
		var xa := Vector3(d.x, (T.height_at(b.x, b.y) - T.height_at(a.x, a.y)) / L, d.y)
		mm.set_instance_transform(i, Transform3D(Basis(xa * (L + 0.004), Vector3.UP, Vector3(-d.y, 0.0, d.x)), Vector3(mid.x, T.height_at(mid.x, mid.y) + 0.108 - 0.16, mid.y)))
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = mt[3]; add_child(mi)
	for i in range(0, sv.size(), 3): if (sv[i + 1] - sv[i]).cross(sv[i + 2] - sv[i]).y > 0.0: var q := sv[i + 1]; sv[i + 1] = sv[i + 2]; sv[i + 2] = q
	var a_ := []; a_.resize(Mesh.ARRAY_MAX); a_[Mesh.ARRAY_VERTEX] = sv; a_[Mesh.ARRAY_NORMAL] = sn; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a_)
	var jm_ := StandardMaterial3D.new(); jm_.albedo_color = Color(0.11, 0.10, 0.085); jm_.roughness = 0.95
	var sm_ := MeshInstance3D.new(); sm_.mesh = am; sm_.material_override = jm_; sm_.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(sm_)

## Бортовой камень: фаски, верх на 2 см выше плитки; w — ширина, местная ось y = 0 — уровень асфальта
static func stone_mesh(w: float, ch: float) -> ArrayMesh:
	var pr := [Vector2(-w * 0.5, -0.12), Vector2(-w * 0.5, 0.16 - ch), Vector2(-w * 0.5 + ch, 0.16), Vector2(w * 0.5 - ch, 0.16), Vector2(w * 0.5, 0.16 - ch), Vector2(w * 0.5, -0.12)]
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in pr.size() - 1:
		var a: Vector2 = pr[i]; var b: Vector2 = pr[i + 1]; var n := Vector3(0.0, (b.x - a.x), -(b.y - a.y)).normalized()
		for v: Array in [[-0.5, a], [0.5, a], [0.5, b], [-0.5, a], [0.5, b], [-0.5, b]]: st.set_normal(n); st.add_vertex(Vector3(v[0], v[1].y, v[1].x))
	for sx: float in [-0.5, 0.5]:
		for i in range(1, pr.size() - 1):
			var t := [pr[0], pr[i], pr[i + 1]]; if sx > 0.0: t.reverse()
			for v: Vector2 in t: st.set_normal(Vector3(signf(sx), 0, 0)); st.add_vertex(Vector3(sx, v.y, v.x))
	return st.commit()
func _curbs() -> void:
	for q: Array in [[_curb, stone_mesh(0.15, 0.018), 0.11], [_garden, stone_mesh(0.08, 0.010), H - 0.148]]:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = q[1]; mm.instance_count = q[0].size(); var i := 0
		var en := {}; for e: Array in q[0]: for p: Vector2 in [e[0], e[1]]: var k := Vector2i(roundi(p.x * 10.0), roundi(p.y * 10.0)); en[k] = en.get(k, 0) + 1
		for e: Array in q[0]:
			var c: Vector2 = (e[0] + e[1]) * 0.5; var d: Vector2 = e[1] - e[0]; var L := d.length(); d /= L; var j := lf(c)
			var ya := T.height_at(e[0].x, e[0].y); var yb := T.height_at(e[1].x, e[1].y); var big: bool = q[0] == _curb
			if big and en[Vector2i(roundi(e[0].x * 10.0), roundi(e[0].y * 10.0))] == 1: ya -= 0.125      # свободный конец у съезда сходит к пониженному борту
			if big and en[Vector2i(roundi(e[1].x * 10.0), roundi(e[1].y * 10.0))] == 1: yb -= 0.125
			var xa := Vector3(d.x, (yb - ya) / L, d.y)
			mm.set_instance_transform(i, Transform3D(Basis(xa * (L - 0.007), Vector3(0.0, 1.0, 0.0), Vector3(-d.y, 0.0, d.x)).rotated(Vector3.UP, (j - 0.5) * 0.010), Vector3(c.x, (ya + yb) * 0.5 + float(q[2]) + (j - 0.5) * 0.008, c.y))); i += 1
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
## Кромка газона: полоса 3,4 м, сходящая с высоты газона на рельеф; доля дернины 1 → 0 — в цвете вершины, рваный край делает шейдер
const FW := 3.4
const FRINGE := 99
func _fringes() -> void:
	var v := PackedVector3Array(); var nr := PackedVector3Array(); var cl := PackedColorArray(); var pn := {}
	var put := func(p: Vector2, t: float) -> void: v.append(Vector3(p.x, T.height_at(p.x, p.y) + lerpf(H, 0.014, smoothstep(0.0, 0.75, t)), p.y)); nr.append(Vector3.UP); cl.append(Color(1.0 - t, 0, 0))
	var quad := func(a: Vector2, b: Vector2, oa: Vector2, ob: Vector2) -> void:
		for i in 6:
			var t0 := i / 6.0; var t1 := (i + 1) / 6.0; var q := [a + oa * FW * t0, b + ob * FW * t0, b + ob * FW * t1, a + oa * FW * t1]; var c: Vector2 = (q[0] + q[1] + q[2] + q[3]) * 0.25; if not at(c.x, c.y).is_empty() or R.lift_at(c.x, c.y) > 0.0: return
			var tt := [t0, t0, t1, t1]; var ix := [0, 1, 2, 0, 2, 3]; var cr: float = (q[1] - q[0]).cross(q[2] - q[0]) + (q[2] - q[0]).cross(q[3] - q[0]); if cr < 0.0: ix = [0, 2, 1, 0, 3, 2]
			for k: int in ix: put.call(q[k], tt[k])
			for u in 3: for w in 2: var p: Vector2 = (q[0] as Vector2).lerp(q[1], u / 2.0).lerp((q[3] as Vector2).lerp(q[2], u / 2.0), w / 2.0 + 0.25); var key := Vector2i(floori(p.x * 2.0), floori(p.y * 2.0)); fringe[key] = maxf(fringe.get(key, 0.0), 1.0 - lerpf(t0, t1, w / 2.0 + 0.25))
	for e: Array in _fr:
		quad.call(e[0], e[1], e[2], e[2])
		for p: Vector2 in [e[0], e[1]]:      # внешний угол — веером
			var k := Vector2i(roundi(p.x * 20.0), roundi(p.y * 20.0)); if not pn.has(k): pn[k] = e[2]; continue
			var o1: Vector2 = pn[k]; var o2: Vector2 = e[2]; if o1.dot(o2) > 0.995: continue
			var mid := (o1 + o2).normalized(); if not at(p.x + mid.x * 0.3, p.y + mid.y * 0.3).is_empty(): continue
			for s in 3: var a := o1.slerp(o2, s / 3.0); var b := o1.slerp(o2, (s + 1) / 3.0); quad.call(p, p, a, b)
	if v.is_empty(): return
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_NORMAL] = nr; a[Mesh.ARRAY_COLOR] = cl; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); var mi := MeshInstance3D.new(); mi.mesh = am; mi.material_override = mt[FRINGE]; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.extra_cull_margin = 3.0; add_child(mi); stats["кромка газона, м"] = _fr.size()
## Где асфальт кончается щебёночной дорогой: щебень и пыль вынесены колёсами на асфальт, край засыпан
func _ends() -> void:
	var o: Array[Vector4] = []
	for e: Dictionary in R.edges:
		if paved(e) or not (e.a in NODES or e.b in NODES): continue
		var ia: bool = e.a in NODES; var tr: float = R.trims[str(e.id) + ("a" if ia else "b")]; var pd: Array = R._at(e, tr if ia else e.len - tr); var d: Vector2 = pd[1] if ia else -pd[1]; o.append(Vector4(pd[0].x, pd[0].z, d.x, d.y))
	# карта бортов 0,32 м: у камня скапливается грязь, без камня край асфальта рваный
	var W0 := 1056; var H0 := 544; var b := PackedByteArray(); b.resize(W0 * H0)
	for L0: Array in [_curb, _garden]:
		for e: Array in L0:
			var c: Vector2 = ((e[0] + e[1]) * 0.5 - Vector2(88.0, 82.0)) / 0.3125; var cx := int(c.x); var cy := int(c.y)
			for j in range(-5, 6): for i in range(-5, 6):
				var X := cx + i; var Y := cy + j; if X < 0 or Y < 0 or X >= W0 or Y >= H0: continue
				var v := int(255.0 * clampf(1.25 - Vector2(X + 0.5, Y + 0.5).distance_to(c) * 0.3125 / 1.35, 0.0, 1.0)); if b[Y * W0 + X] < v: b[Y * W0 + X] = v
	mt[0].set_shader_parameter("curb_map", ImageTexture.create_from_image(Image.create_from_data(W0, H0, false, Image.FORMAT_L8, b)))
	while o.size() < 8: o.append(Vector4(1e6, 1e6, 1, 0))
	mt[0].set_shader_parameter("ends", PackedVector4Array(o.slice(0, 8))); stats["стыки с щебёнкой"] = o.filter(func(q): return q.x < 1e5).map(func(q): return "%.0f,%.0f" % [q.x, q.y])
## Борта проезжей части — у них оседает мусор
func curb_edges() -> Array: return _curb
static func lf(p: Vector2) -> float: return fposmod(sin(p.dot(Vector2(12.9898, 78.233))) * 43758.5453, 1.0)

## Верх проезжей части (асфальт), м над уровнем моря — для разметки
func road_y(x: float, z: float) -> float:
	var l := R.lift_at(x, z)
	for p: Array in Layout.PAVED: if x > p[0] + 0.5 and x < p[2] - 0.5 and z > p[1] + 0.5 and z < p[3] - 0.5: l = maxf(l, Roads.LIFT_PAD)
	return T.height_at(x, z) + maxf(l, top(x, z))

# ---------- разметка ----------
## Краска лежит на асфальте: полосы — прямоугольники [x0, z0, x1, z1] вдоль осей либо [a, b, ширина]
var _pq := []
func line(a: Vector2, b: Vector2, w: float, yellow := false) -> void: _pq.append([a, b, w, yellow])
func dash(a: Vector2, b: Vector2, w: float, on: float, off: float) -> void:
	var L := a.distance_to(b); var d := (b - a) / L; var t := 0.0
	while t < L - 0.2: line(a + d * t, a + d * minf(t + on, L), w); t += on + off
func _marks() -> void:
	# ось дороги: прерывистая, перед переходом и у КПП — сплошная; разрывы на примыканиях
	dash(Vector2(137.0, 140.0), Vector2(148.0, 140.0), 0.10, 1.0, 3.0); line(Vector2(148.0, 140.0), Vector2(167.0, 140.0), 0.10); line(Vector2(173.0, 140.0), Vector2(192.0, 140.0), 0.10); dash(Vector2(194.0, 140.0), Vector2(204.0, 140.0), 0.10, 1.0, 3.0); dash(Vector2(221.0, 140.0), Vector2(242.0, 140.0), 0.10, 1.0, 3.0); dash(Vector2(258.0, 140.0), Vector2(318.0, 140.0), 0.10, 1.0, 3.0); line(Vector2(320.0, 140.0), Vector2(341.6, 140.0), 0.10)
	line(Vector2(341.8, 140.3), Vector2(341.8, 145.8), 0.40); line(Vector2(348.4, 134.3), Vector2(348.4, 139.7), 0.40)                                    # стоп-линии у шлагбаума
	for i in 11: line(Vector2(168.0, 135.65 + i * 1.0), Vector2(172.0, 135.65 + i * 1.0), 0.45)                                                             # «зебра» через дорогу
	for i in 8: line(Vector2(168.0, 149.85 + i * 1.0), Vector2(172.0, 149.85 + i * 1.0), 0.45)                                                               # и через площадь к входу АБК
	line(Vector2(166.6, 140.3), Vector2(166.6, 145.9), 0.40); line(Vector2(173.4, 135.4), Vector2(173.4, 139.7), 0.40)
	for i in 6: line(Vector2(242.2 + i * 2.0, 148.0), Vector2(243.2 + i * 2.0, 146.8), 0.10, true); line(Vector2(243.2 + i * 2.0, 146.8), Vector2(244.2 + i * 2.0, 148.0), 0.10, true)      # остановка
	for a: Array in [[207.6, 213.0]]: for i in 4: line(Vector2(a[0] + 0.3 + i * 1.6, 156.9), Vector2(a[0] + 1.0 + i * 1.6, 156.0), 0.10, true)
func flush_marks() -> void:
	for y in [false, true]:
		var v := PackedVector3Array(); var nr := PackedVector3Array(); var u1 := PackedVector2Array(); var u2 := PackedVector2Array()
		for q: Array in _pq:
			if q[3] != y: continue
			var a: Vector2 = q[0]; var b: Vector2 = q[1]; var w: float = q[2]; var L := a.distance_to(b); if L < 0.01: continue
			var d := (b - a) / L; var s := Vector2(-d.y, d.x) * w * 0.5; var n := maxi(1, int(ceil(L / 1.0)))
			for i in n:
				var l0 := L * i / n; var l1 := L * (i + 1) / n; var c0 := a + d * l0; var c1 := a + d * l1; var t := []; var u := [Vector2(l0, 0.0), Vector2(l0, w), Vector2(l1, w), Vector2(l1, 0.0)]
				for p: Vector2 in [c0 - s, c0 + s, c1 + s, c1 - s]: t.append(Vector3(p.x, road_y(p.x, p.y) + 0.006, p.y))
				var ix := [0, 1, 2, 0, 2, 3] if (t[1] - t[0]).cross(t[2] - t[0]).y < 0.0 else [0, 2, 1, 0, 3, 2]
				for k: int in ix: v.append(t[k]); nr.append(Vector3.UP); u1.append(u[k]); u2.append(Vector2(L, w))
		if v.is_empty(): continue
		var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = v; A[Mesh.ARRAY_NORMAL] = nr; A[Mesh.ARRAY_TEX_UV] = u1; A[Mesh.ARRAY_TEX_UV2] = u2; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
		var m: ShaderMaterial = mt[0].duplicate(); m.shader = load("res://shaders/town_paint.gdshader"); T.maps.bind(m); m.set_shader_parameter("paint", Color(0.70, 0.50, 0.11) if y else Color(0.76, 0.755, 0.725)); m.render_priority = 1
		var mi := MeshInstance3D.new(); mi.mesh = am; mi.material_override = m; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi)
	_pq.clear()
