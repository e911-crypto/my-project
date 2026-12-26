class_name RoadSide
extends Node3D
## Обочины технологических дорог: поперечный профиль полотна с колеями, карта расстояний до кромки (по ней грунт и трава узнают дорогу),
## грейдерный валик, предохранительный вал и россыпь камней. Вал — в карьере и там, где земля за обочиной ниже полотна более чем на 1,6 м
## (высота 1,4 м — не менее половины колеса HD785); на остальных участках — валик 0,2–0,45 м, который оставляет нож грейдера.

const EDGE := 1.7          # кромка: полотно плавно сходит под грунт
const BURY := -0.10        # край полотна ниже грунта, м
const RUT := 0.055         # глубина колеи, м
const FAR := 22.0          # до этого расстояния карта точная, дальше — 40 м
const STEP := 0.9          # шаг сечений вала, м
const PROF := [-1.0, -0.8, -0.55, -0.28, 0.0, 0.28, 0.55, 0.8, 1.0]
const CHUNK := 96.0

var R: Roads
var T: Terrain
var sdf: ImageTexture
var stats := {}
var _d := PackedFloat32Array()
var _n := 0
var _nz := FastNoiseLite.new()
var _rng := RandomNumberGenerator.new()
var _st := {}              # участок и форма → [Transform3D, Color]

# ---------- профиль полотна ----------
## Подъём полотна над рельефом на расстоянии a от оси: кромка уходит под грунт, две колеи на полосу, между ними — рыхлые гребни
static func lift(a: float, hw: float, lane := 1.0) -> float:
	var t := clampf((hw - a) / EDGE, 0.0, 1.0); var k := lane * minf(1.0, hw / 11.0)
	var r1 := (a - hw * 0.28) / 0.72; var r2 := (a - hw * 0.66) / 0.72; var m := (a - hw * 0.47) / 0.9
	return lerpf(BURY, Roads.LIFT_ROAD, t * t * (3.0 - 2.0 * t)) + k * (0.03 * (1.0 - a / hw) - RUT * (exp(-r1 * r1) + exp(-r2 * r2)) + 0.018 * exp(-m * m))

## Узлы сечения: чаще у колёй и на кромке
static func offsets(hw: float) -> PackedFloat32Array:
	var h: Array[float] = []; var a := hw * 0.28; var b := hw * 0.66
	for v: float in [a - 1.1, a - 0.55, a, a + 0.55, a + 1.1, b - 1.1, b - 0.55, b, b + 0.55, b + 1.1, hw - EDGE, hw - EDGE * 0.5, hw]:
		if v > 0.35 and (h.is_empty() or v > h.back() + 0.25): h.append(v)
	if absf(h.back() - hw) > 0.01: h[h.size() - 1] = hw
	var g: Array[float] = []; var last := 0.0                       # широкие промежутки делятся: бугры и ямы видны по всей ширине, а не только у колёй
	for v: float in h:
		var m := ceili((v - last) / 1.25)
		for i in range(1, m): g.append(lerpf(last, v, float(i) / m))
		g.append(v); last = v
	h = g
	var o := PackedFloat32Array(); for i in range(h.size() - 1, -1, -1): o.append(-h[i])
	o.append(0.0); for v in h: o.append(v)
	return o

static func tilt(n: Vector3, d: Vector2, off: float, hw: float, lane: float) -> Vector3:
	var s := (lift(absf(off + 0.12), hw, lane) - lift(absf(off - 0.12), hw, lane)) / 0.24
	return (n - Vector3(-d.y, 0.0, d.x) * s).normalized()

# ---------- сборка ----------
func setup(r: Roads, t: Terrain, noise: Texture2D) -> void:
	R = r; T = t; name = "RoadSide"; _n = T.n; _nz.seed = 5; _nz.frequency = 0.55; _nz.fractal_octaves = 3; _rng.seed = 77
	var t0 := Time.get_ticks_msec(); _build_sdf()
	T.material.set_shader_parameter("lf_sdf", sdf)
	var t1 := Time.get_ticks_msec(); var mat := ShaderMaterial.new(); mat.shader = load("res://shaders/loose_bank.gdshader"); mat.set_shader_parameter("noise_tex", noise); dress(mat); T.maps.mats.append(mat)
	stats = {"tris": 0, "stones": 0, "berm": 0.0, "row": 0.0, "calls": 0}
	for e: Dictionary in R.edges:
		if e.type in ["haul", "main"]: for sd: float in [-1.0, 1.0]: _bank(e, sd, mat)
	_flush()
	print("обочины: карта дорог ", t1 - t0, " мс; валики ", snappedf(stats.row, 1.0), " м, предохранительный вал ", snappedf(stats.berm, 1.0), " м, граней ", stats.tris, ", камней ", stats.stones, " в ", stats.calls, " участках, ", Time.get_ticks_msec() - t1, " мс")

## Фотосканы щебня, породы и пыли — общие с отвалом (Terrain.material)
static func dress(m: ShaderMaterial) -> void:
	m.set_shader_parameter("dg_aniso", 16.0)      # предел вытянутости выборки: меньше — земля вдали мылится
	for pr: Array in [["dg_pad", "rock_ground"], ["dg_rub", "gray_rocks"], ["dg_dst", "dry_mud_field_001"]]:
		for mp: Array in [["_d", "diff"], ["_n", "nor"], ["_a", "arh"]]: m.set_shader_parameter(pr[0] + mp[0], PBR.tex(pr[1], mp[1]))

# ---------- карта расстояний ----------
func _put(x: float, z: float, d: float) -> void:
	var i := roundi((x - Layout.WORLD_MIN) * 0.5); var j := roundi((z - Layout.WORLD_MIN) * 0.5)
	if i >= 0 and j >= 0 and i < _n and j < _n: var k := j * _n + i; if d < _d[k]: _d[k] = d
func sd_at(x: float, z: float) -> float:
	var fx := clampf((x - Layout.WORLD_MIN) * 0.5, 0.0, _n - 1.001); var fz := clampf((z - Layout.WORLD_MIN) * 0.5, 0.0, _n - 1.001)
	var i := int(fx); var j := int(fz); var k := j * _n + i; var u := fx - i
	return lerpf(lerpf(_d[k], _d[k + 1], u), lerpf(_d[k + _n], _d[k + _n + 1], u), fz - j)

func _build_sdf() -> void:
	_d.resize(_n * _n); _d.fill(40.0)
	for e: Dictionary in R.edges:                                                    # ленты: сечение за сечением, расстояние — от центра узла карты
		var hw: float = e.w / 2.0; var L: float = e.len; var s := 0.0
		while s <= L:
			var pd := R._at(e, s); var p: Vector3 = pd[0]; var d: Vector2 = pd[1]; var o := -hw - FAR
			while o <= hw + FAR:
				var i := roundi((p.x - d.y * o - Layout.WORLD_MIN) * 0.5); var j := roundi((p.z + d.x * o - Layout.WORLD_MIN) * 0.5)
				if i >= 0 and j >= 0 and i < _n and j < _n:
					var rx := Layout.WORLD_MIN + i * 2.0 - p.x; var rz := Layout.WORLD_MIN + j * 2.0 - p.z
					if absf(rx * d.x + rz * d.y) < 1.7:
						var v := absf(rz * d.x - rx * d.y) - hw; var k := j * _n + i
						if v < _d[k]: _d[k] = v
				o += 1.35
			s += 1.0
	for id: String in R.jn: _poly(R.jn[id])
	for P: Array in Layout.PAVED:                                                    # площадки
		var c := Vector2(P[0] + P[2], P[1] + P[3]) * 0.5; var h := Vector2(P[2] - P[0], P[3] - P[1]) * 0.5
		for j in range(int(floor((P[1] - FAR - Layout.WORLD_MIN) * 0.5)), int(ceil((P[3] + FAR - Layout.WORLD_MIN) * 0.5)) + 1):
			for i in range(int(floor((P[0] - FAR - Layout.WORLD_MIN) * 0.5)), int(ceil((P[2] + FAR - Layout.WORLD_MIN) * 0.5)) + 1):
				var x := Layout.WORLD_MIN + i * 2.0; var z := Layout.WORLD_MIN + j * 2.0; var q := Vector2(absf(x - c.x), absf(z - c.y)) - h
				_put(x, z, Vector2(maxf(q.x, 0.0), maxf(q.y, 0.0)).length() + minf(maxf(q.x, q.y), 0.0))
	var img := Image.create_from_data(_n, _n, false, Image.FORMAT_RF, _d.to_byte_array()); img.convert(Image.FORMAT_RH); sdf = ImageTexture.create_from_image(img)

## Сопряжение дорог в узле — многоугольник: расстояние до ближайшей стороны, знак — внутри или снаружи
func _poly(pts: PackedVector2Array) -> void:
	var near := {}; var n := pts.size(); const RAD := 6
	for q in n:
		var a := pts[q]; var b := pts[(q + 1) % n]; var ab := b - a; var L := ab.length(); if L < 0.05: continue
		for s in int(ceil(L / 3.0)):
			var c := a + ab * minf((s + 0.5) * 3.0 / L, 1.0); var ci := roundi((c.x - Layout.WORLD_MIN) * 0.5); var cj := roundi((c.y - Layout.WORLD_MIN) * 0.5)
			for j in range(maxi(cj - RAD, 0), mini(cj + RAD, _n - 1) + 1):
				for i in range(maxi(ci - RAD, 0), mini(ci + RAD, _n - 1) + 1):
					var p := Vector2(Layout.WORLD_MIN + i * 2.0, Layout.WORLD_MIN + j * 2.0); var d := p.distance_squared_to(Geometry2D.get_closest_point_to_segment(p, a, b))
					var k := j * _n + i; if d < near.get(k, 1e9): near[k] = d
	for k: int in near:
		var p := Vector2(Layout.WORLD_MIN + (k % _n) * 2.0, Layout.WORLD_MIN + (k / _n) * 2.0); var v := sqrt(near[k])
		if Geometry2D.is_point_in_polygon(p, pts): v = -v
		if v < _d[k]: _d[k] = v

# ---------- валик и предохранительный вал ----------
func _bank(e: Dictionary, sd: float, mat: Material) -> void:
	if TownGround.paved(e): return
	var hw: float = e.w / 2.0; var L: float = e.len; var cnt := int(L / STEP) + 1; if cnt < 12: return
	var haul: bool = e.type == "haul"; var K := PackedFloat32Array(); var M := PackedFloat32Array(); K.resize(cnt); M.resize(cnt)      # K — доля вала (0 — валик), M — есть ли отсыпка
	var P := PackedVector2Array(); var N := PackedVector2Array(); var Y := PackedFloat32Array(); P.resize(cnt); N.resize(cnt); Y.resize(cnt)
	for q in cnt:
		var pd := R._at(e, q * STEP); var d: Vector2 = pd[1]; var nn := Vector2(-d.y, d.x) * sd; var c := Vector2(pd[0].x, pd[0].z); P[q] = c; N[q] = nn; Y[q] = pd[0].y
		var a := c + nn * (hw + 1.0); var ok := sd_at(a.x, a.y) > 0.35 and absf(T.height_at(a.x, a.y) - pd[0].y) < 0.9      # рядом нет другой дороги, обочина вровень с полотном
		var i := T.idx(clampi(roundi((a.x - Layout.WORLD_MIN) * 0.5), 0, _n - 1), clampi(roundi((a.y - Layout.WORLD_MIN) * 0.5), 0, _n - 1))
		if TownGround.zone(a.x, a.y): ok = false                                           # в городке — бордюр, а не валик
		if T.dump_k[i] == 4: ok = false                                                  # на съездах отвала вал уже насыпан в рельефе
		var b := c + nn * (hw + 11.0); var g := c + nn * (hw + 1.9); var low := T.height_at(b.x, b.y)
		var berm: bool = haul and T.dump_k[i] == 0 and ((T.zone_at(g.x, g.y) == 1 and low < pd[0].y + 1.0) or low < pd[0].y - 1.6)
		M[q] = 1.0 if ok else 0.0; K[q] = 1.0 if berm and ok else 0.0
	_soften(M, 0.22); _soften(K, 0.14)                                                 # концы сходят на нет, вал переходит в валик плавно
	var w := PROF.size(); var v := PackedVector3Array(); var cl := PackedColorArray(); var ix := PackedInt32Array(); var own := PackedInt32Array(); own.resize(cnt); own.fill(-1)
	var seed_off := float(e.id) * 31.7 + sd * 9.0
	for q in cnt:
		if M[q] <= 0.0 and (q == 0 or M[q - 1] <= 0.0) and (q == cnt - 1 or M[q + 1] <= 0.0): continue      # нулевое сечение у конца нужно: без него вал обрывался открытым торцом (кадр 139)
		var mk := M[q] * M[q] * (3.0 - 2.0 * M[q])
		own[q] = v.size() / w; var b := K[q]; var s := q * STEP
		var gap := clampf(_nz.get_noise_2d(s * 0.055, seed_off) * 3.0 + 0.42, 0.0, 1.0)      # валик неровный: местами растащен колёсами
		var h := lerpf((0.19 if haul else 0.12) * gap + 0.07 * absf(_nz.get_noise_2d(s * 0.4, seed_off + 5.0)), 1.4 + 0.22 * _nz.get_noise_2d(s * 0.12, seed_off), b) * mk
		var half := lerpf(1.25 + 0.9 * _nz.get_noise_2d(s * 0.08, seed_off + 70.0), 1.95, b) * (0.25 + 0.75 * sqrt(M[q])); var c := P[q] + N[q] * (hw + lerpf(1.45, 2.05, b) + 0.50 * _nz.get_noise_2d(s * 0.05, seed_off + 40.0))
		var zc := T.maps.color_at(c.x, c.y); var pit := 1.0 - clampf((zc.a - 0.35) * 2.0, 0.0, 1.0)
		var base := Color(0.565, 0.53, 0.475).lerp(Color(zc.r, zc.g, zc.b), 0.55 * pit); base.a = lerpf(0.62, 0.86, b)
		for u: float in PROF:
			var p := c + N[q] * (u * half); var f := 1.0 - pow(absf(u), 1.22); var y := T.height_at(p.x, p.y)
			var r := _nz.get_noise_3d(p.x * 1.3, u * 3.0, p.y * 1.3) * lerpf(0.10, 0.26, b) * f * mk
			v.append(Vector3(p.x, maxf(y, lerpf(y, Y[q], b * f * mk)) + h * f + r if absf(u) < 0.99 else y - 0.16, p.y)); cl.append(base)
		if q > 0 and own[q - 1] >= 0:
			var a0 := own[q - 1] * w; var b0 := own[q] * w
			for j in w - 1:
				if sd > 0.0: ix.append_array([a0 + j, b0 + j, a0 + j + 1, a0 + j + 1, b0 + j, b0 + j + 1])
				else: ix.append_array([a0 + j, a0 + j + 1, b0 + j, a0 + j + 1, b0 + j + 1, b0 + j])
			if b > 0.5: stats.berm += STEP
			else: stats.row += STEP
		_stones(P[q], N[q], hw, c, half, h, Y[q], b, 1.0 if haul else 0.35)
	if ix.is_empty(): return
	var nr := PackedVector3Array(); nr.resize(v.size()); var rows := v.size() / w
	var row_of := PackedInt32Array(); for q in cnt: if own[q] >= 0: row_of.append(q)
	for r in rows:
		var up := r + 1 if r + 1 < rows and row_of[r + 1] == row_of[r] + 1 else r; var dn := r - 1 if r > 0 and row_of[r - 1] == row_of[r] - 1 else r
		for j in w:
			var du := v[up * w + j] - v[dn * w + j]; var dv := v[r * w + mini(j + 1, w - 1)] - v[r * w + maxi(j - 1, 0)]; var c := dv.cross(du)
			nr[r * w + j] = (c if c.y > 0.0 else -c).normalized() if c.length() > 1e-6 else Vector3.UP
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = nr; arr[Mesh.ARRAY_COLOR] = cl; arr[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); var mi := MeshInstance3D.new(); mi.mesh = m; mi.material_override = mat
	mi.visibility_range_end = 1400.0; add_child(mi); stats.tris += ix.size() / 3

## Плавные концы: не круче k на шаг
static func _soften(a: PackedFloat32Array, k: float) -> void:
	if a.is_empty(): return
	a[0] = 0.0; a[a.size() - 1] = 0.0
	for q in range(1, a.size()): a[q] = minf(a[q], a[q - 1] + k)
	for q in range(a.size() - 2, -1, -1): a[q] = minf(a[q], a[q + 1] + k)

## Камни на валике, на внешнем скате и на обочине: мелочь густо, крупные куски — редко
func _stones(c: Vector2, n: Vector2, hw: float, ax: Vector2, half: float, h: float, ry: float, b: float, dens: float) -> void:
	var k := int(floor((1.7 + b * 1.6) * dens * STEP + _rng.randf()))
	for q in k:
		var big := _rng.randf() < 0.10; var sz := _rng.randf_range(0.24, 0.55) if big else 0.055 + 0.20 * pow(_rng.randf(), 2.4); if b > 0.5 and big: sz *= 1.4
		var u := clampf(_rng.randfn(0.15, 0.75), -1.5, 2.6); var p := ax + n * (u * half) + Vector2(-n.y, n.x) * _rng.randf_range(-0.5, 0.5)
		if sd_at(p.x, p.y) < 0.15: continue
		var f := 1.0 - pow(minf(absf(u), 1.0), 1.22); var y := T.height_at(p.x, p.y); y = maxf(y, lerpf(y, ry, b * f)) + h * f
		stone(self, _st, _rng, Vector3(p.x, y, p.y), sz, Color.WHITE)

## Один камень в общий список участка (форма — RockShapes, материал — RockMat.ground_stone)
static func stone(_o: Node3D, D: Dictionary, r: RandomNumberGenerator, p: Vector3, sz: float, tint: Color) -> void:
	var small := sz < 0.2; var key := Vector4i(int(floor(p.x / CHUNK)), int(floor(p.z / CHUNK)), 0 if small else (1 if sz < 0.7 else 2), r.randi() % 2)
	if not D.has(key): D[key] = [[], []]
	var bs := Basis(Vector3.UP, r.randf() * TAU) * Basis(Vector3.RIGHT, r.randf_range(-0.35, 0.35))
	bs = bs.scaled(Vector3(sz * r.randf_range(0.8, 1.25), sz * r.randf_range(0.65, 1.0), sz * r.randf_range(0.8, 1.25)))
	var tn := r.randf_range(0.72, 1.08)
	D[key][0].append(Transform3D(bs, p + Vector3(0.0, sz * DumpSite.SINK, 0.0))); D[key][1].append(Color(tn * r.randf_range(0.95, 1.08), tn, tn * r.randf_range(0.88, 1.0)) * tint)

func _flush() -> void:
	var c := flush(self, _st); stats.stones = c.x; stats.calls = c.y; stats.tris += c.z; _st = {}

static func flush(o: Node3D, D: Dictionary) -> Vector3i:
	var mat := RockMat.ground_stone(); var tot := Vector3i.ZERO
	for key: Vector4i in D:
		var X: Array = D[key][0]; var C: Array = D[key][1]; var c0 := Vector3((key.x + 0.5) * CHUNK, 0.0, (key.y + 0.5) * CHUNK)
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.mesh = RockShapes.small(key.w * 3) if key.z == 0 else (RockShapes.big(key.w * 5 + key.x + key.y) if key.z == 2 else RockShapes.hull(key.w * 5 + key.x * 3 + key.y)); mm.instance_count = X.size()
		for q in X.size(): var t: Transform3D = X[q]; t.origin -= c0; mm.set_instance_transform(q, t); mm.set_instance_color(q, C[q])
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.position = c0; mi.material_override = mat; mi.visibility_range_end = [150.0, 330.0, 800.0][key.z]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		o.add_child(mi); tot += Vector3i(X.size(), 1, 0)
	return tot
