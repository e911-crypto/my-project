class_name DumpSite
extends Node3D
## Место разгрузки у северной бровки верхней площадки отвала — ближний план:
## 1) подробная сетка грунта 0,5 м (рельеф игры остаётся источником истины, сверху — комья, осадка, гребни вала до ±0,2 м; только вид);
## 2) обломки породы 5–40 см геометрией (MultiMesh, без столкновений): густо у вала и на откосе, редко на площадке, почти нет в проездах;
## 3) наезженные подъезды к местам разгрузки (карта следов рельефа) и россыпь камней на каждом новом навале.
## Высоты сетки, камни и навалы обновляются вслед за рельефом (отсыпка, бульдозер).

const BOX := {"x0": -608.0, "x1": -320.0, "z0": -846.0, "z1": -790.0}     # кратно 2 м (узлы рельефа)
const STEP := 0.5
const CHUNKS := 4
const CELL := 24.0                      # участок россыпи, м
## Класс камня: размер от, до (м), плотность на площадке и у вала (шт/м²), дальность видимости (м)
const SIZES := [[0.05, 0.12, 2.0, 7.0, 55.0], [0.12, 0.22, 0.34, 2.4, 140.0], [0.22, 0.42, 0.028, 0.42, 420.0]]
const PILES_MAX := 14
const SINK := 0.06                     # середина камня — на 0,06 поперечника выше грунта: утоплен почти наполовину (rock_stone.gdshader)
const MAP := 0.125                     # карта следов шин и затенения под камнями, м на пиксель

var T: Terrain
var nx := 0
var nz := 0
var hf := PackedFloat32Array()          # высоты подробной сетки
var _lump := PackedFloat32Array()       # комья: площадка / рыхлая порода (один раз при постройке)
var _lump_r := PackedFloat32Array()
var _ind := PackedInt32Array()
var _mi: Array[MeshInstance3D] = []
var _cells: Array = []                  # {mm, pos, sz, box}
var _piles: Array = []
var _box := Rect2()
var _dirty := false
var _last_ms := 0
var mw := 0
var mh := 0
var _rut := PackedByteArray()            # R — рельеф следа (128 — ровно), G — накатка
var _occ := PackedByteArray()            # затенение грунта у камней
var _rut_tex: ImageTexture
var _occ_tex: ImageTexture
var _map_dirty := false
var _map_ms := 0
var _wear := FastNoiseLite.new()          # след неровный: местами засыпан, край то выдавлен, то осыпался

## Доля рыхлой породы по виду поверхности отвала (Terrain.dump_k): откос, вал, навал и подошва — порода, площадка и съезд — укатано
static func rub(dk: int) -> float: return [0.0, 0.92, 0.05, 0.0, 0.95, 1.0, 1.0][dk]

static func hole() -> Dictionary: return {"x0": BOX.x0 - 6.0, "x1": BOX.x1 + 6.0, "z0": BOX.z0 - 6.0, "z1": BOX.z1 + 6.0}     # в общей сетке участок вырезан

func setup(t: Terrain) -> void:
	T = t; name = "DumpSite"; var t0 := Time.get_ticks_msec()
	nx = int((BOX.x1 - BOX.x0) / STEP) + 1; nz = int((BOX.z1 - BOX.z0) / STEP) + 1
	hf.resize(nx * nz); _lump.resize(nx * nz); _lump_r.resize(nx * nz)
	mw = int((BOX.x1 - BOX.x0) / MAP); mh = int((BOX.z1 - BOX.z0) / MAP); _rut.resize(mw * mh * 2); _occ.resize(mw * mh)
	for k in mw * mh: _rut[k * 2] = 128
	_wear.seed = 57; _wear.frequency = 0.55; _wear.fractal_octaves = 2
	_approaches()
	var a := FastNoiseLite.new(); a.seed = 71; a.frequency = 1.0 / 5.5; a.fractal_octaves = 3
	var b := FastNoiseLite.new(); b.seed = 72; b.frequency = 1.0 / 1.7; b.fractal_octaves = 2
	for j in nz:
		var z: float = BOX.z0 + j * STEP
		for i in nx:
			var x: float = BOX.x0 + i * STEP; var u := a.get_noise_2d(x, z); var v := b.get_noise_2d(x, z); var k := j * nx + i
			_lump[k] = u * 0.055 + v * 0.018 - _comp(x, z) * 0.055; _lump_r[k] = u * 0.24 + (0.25 - absf(v)) * 0.2
	var w := (nx - 1) / CHUNKS + 1
	for j in nz - 1:
		for i in w - 1: var k := j * w + i; _ind.append_array([k, k + 1, k + w, k + 1, k + w + 1, k + w])
	_heights(0, 0, nx - 1, nz - 1)
	for c in CHUNKS:
		var mi := MeshInstance3D.new(); mi.name = "Ground%d" % c; mi.material_override = T.material; add_child(mi); _mi.append(mi); _chunk(c)
	_scatter()
	_rut_tex = ImageTexture.create_from_image(_img(_rut, Image.FORMAT_RG8)); _occ_tex = ImageTexture.create_from_image(_img(_occ, Image.FORMAT_R8))
	T.material.set_shader_parameter("dg_site", _rut_tex); T.material.set_shader_parameter("dg_occ", _occ_tex)
	T.material.set_shader_parameter("dg_box", Vector4(BOX.x0, BOX.z0, 1.0 / (BOX.x1 - BOX.x0), 1.0 / (BOX.z1 - BOX.z0)))
	print("отвал, место разгрузки: сетка ", nx * nz, " узлов, камней ", _cells.reduce(func(s, q): return s + q.pos.size(), 0), " в ", _cells.size(), " участках, ", Time.get_ticks_msec() - t0, " мс")

# ---------- подробная сетка ----------
static func _cr(f: float) -> Array:                                              # веса Катмулла — Рома: гладко между узлами 2 м
	var f2 := f * f; var f3 := f2 * f
	return [-0.5 * f3 + f2 - 0.5 * f, 1.5 * f3 - 2.5 * f2 + 1.0, -1.5 * f3 + 2.0 * f2 + 0.5 * f, 0.5 * f3 - 0.5 * f2]

func _heights(i0: int, j0: int, i1: int, j1: int) -> void:
	var m := int(Terrain.RES / STEP); var W := []; for q in m: W.append(_cr(float(q) / m))
	var ci := int(round((BOX.x0 - Layout.WORLD_MIN) / Terrain.RES)); var cj := int(round((BOX.z0 - Layout.WORLD_MIN) / Terrain.RES))
	var H := T.h; var N := T.n; var DK := T.dump_k; var R: Array = range(7).map(func(d): return rub(d))
	for j in range(j0, j1 + 1):
		var fj := j % m; var wz: Array = W[fj]; var J := cj + j / m; var v := float(fj) / m
		for i in range(i0, i1 + 1):
			var fi := i % m; var wx: Array = W[fi]; var I := ci + i / m; var u := float(fi) / m; var k := j * nx + i
			var o := J * N + I
			var lin := lerpf(lerpf(H[o], H[o + 1], u), lerpf(H[o + N], H[o + N + 1], u), v)
			var ed := clampf(minf(minf(i, nx - 1 - i), minf(j, nz - 1 - j)) * STEP / 3.0, 0.0, 1.0)      # к краю участка — точно по общей сетке
			if ed <= 0.0: hf[k] = lin; continue
			var s := 0.0
			for q in 4: var r := o + (q - 1) * N - 1; s += (H[r] * wx[0] + H[r + 1] * wx[1] + H[r + 2] * wx[2] + H[r + 3] * wx[3]) * wz[q]
			var rb := lerpf(lerpf(R[DK[o]], R[DK[o + 1]], u), lerpf(R[DK[o + N]], R[DK[o + N + 1]], u), v)
			hf[k] = lerpf(lin, s + lerpf(_lump[k], _lump_r[k], rb), ed)

func _chunk(c: int) -> void:
	var w := (nx - 1) / CHUNKS + 1; var i0 := c * (w - 1); var m := int(Terrain.RES / STEP)
	var P: Dictionary = T.patches[2]; var pc: PackedColorArray = P.cols; var pu: PackedVector2Array = P.uv; var pn: PackedVector3Array = P.norms; var ni: int = P.ni
	var ci := int(round((BOX.x0 - P.x0) / Terrain.RES)); var cj := int(round((BOX.z0 - P.z0) / Terrain.RES))
	var v := PackedVector3Array(); var n := PackedVector3Array(); var cl := PackedColorArray(); var uv := PackedVector2Array(); var tg := PackedFloat32Array(); var cnt := w * nz
	v.resize(cnt); n.resize(cnt); cl.resize(cnt); uv.resize(cnt); tg.resize(cnt * 4)
	for j in nz:
		var J := cj + j / m; var fv := float(j % m) / m
		for a in w:
			var i := i0 + a; var k := j * nx + i; var q := j * w + a; var o := J * ni + ci + i / m; var fu := float(i % m) / m
			v[q] = Vector3(BOX.x0 + i * STEP, hf[k], BOX.z0 + j * STEP)
			var o1 := mini(o + 1, pc.size() - 1); var o2 := mini(o + ni, pc.size() - 1); var o3 := mini(o + ni + 1, pc.size() - 1)
			cl[q] = pc[o].lerp(pc[o1], fu).lerp(pc[o2].lerp(pc[o3], fu), fv); uv[q] = pu[o].lerp(pu[o1], fu).lerp(pu[o2].lerp(pu[o3], fu), fv)
			var ed := clampf(minf(minf(i, nx - 1 - i), minf(j, nz - 1 - j)) * STEP / 3.0, 0.0, 1.0)
			var nn := pn[o].lerp(pn[o1], fu).lerp(pn[o2].lerp(pn[o3], fu), fv)
			if ed > 0.0: nn = nn.lerp(Vector3(hf[k - 1] - hf[k + 1], 2.0 * STEP, hf[k - nx] - hf[k + nx]).normalized(), ed)
			n[q] = nn.normalized(); var tt := Vector3(nn.y, -nn.x, 0.0).normalized(); tg[q * 4] = tt.x; tg[q * 4 + 1] = tt.y; tg[q * 4 + 3] = 1.0
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = n; arr[Mesh.ARRAY_COLOR] = cl; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_TANGENT] = tg; arr[Mesh.ARRAY_INDEX] = _ind
	var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); _mi[c].mesh = am

## Высота видимого грунта (на участке — подробная сетка, вне его — общий рельеф)
func ground(x: float, z: float) -> float:
	var fx := (x - BOX.x0) / STEP; var fz := (z - BOX.z0) / STEP
	if fx < 0.0 or fz < 0.0 or fx >= nx - 1 or fz >= nz - 1: return T.height_at(x, z)
	var i := int(fx); var j := int(fz); var k := j * nx + i
	return lerpf(lerpf(hf[k], hf[k + 1], fx - i), lerpf(hf[k + nx], hf[k + nx + 1], fx - i), fz - j)

func _dk(x: float, z: float) -> int: return T.dump_k[T.idx(int(round((x - Layout.WORLD_MIN) / Terrain.RES)), int(round((z - Layout.WORLD_MIN) / Terrain.RES)))]

# ---------- карта следов и затенения ----------
func _img(d: PackedByteArray, f: Image.Format) -> Image:
	var im := Image.create_from_data(mw, mh, false, f, d); im.generate_mipmaps(); return im
func _comp(x: float, z: float) -> float:
	var i := int((x - BOX.x0) / MAP); var j := int((z - BOX.z0) / MAP)
	return 0.0 if i < 0 or j < 0 or i >= mw or j >= mh else _rut[(j * mw + i) * 2 + 1] / 255.0
## Отпечаток одной шины (или гусеницы) на отрезке a → b: дно следа, поперечные грунтозацепы «ёлочкой», выдавленные края
func tyre(a: Vector2, b: Vector2, w: float, k := 1.0, pitch := 0.46) -> void:
	if maxf(a.x, b.x) < BOX.x0 or minf(a.x, b.x) > BOX.x1 or maxf(a.y, b.y) < BOX.z0 or minf(a.y, b.y) > BOX.z1: return
	var L := a.distance_to(b)
	if L < 0.05: return
	var d := (b - a) / L; var hw := w * 0.5; var R := hw * 1.4 + 0.05
	var i0 := maxi(0, int((minf(a.x, b.x) - R - BOX.x0) / MAP)); var i1 := mini(mw - 1, int((maxf(a.x, b.x) + R - BOX.x0) / MAP) + 1)
	var j0 := maxi(0, int((minf(a.y, b.y) - R - BOX.z0) / MAP)); var j1 := mini(mh - 1, int((maxf(a.y, b.y) + R - BOX.z0) / MAP) + 1)
	var ph := a.dot(d)
	for j in range(j0, j1 + 1):
		var pz: float = BOX.z0 + (j + 0.5) * MAP - a.y
		for i in range(i0, i1 + 1):
			var px: float = BOX.x0 + (i + 0.5) * MAP - a.x; var s := px * d.x + pz * d.y
			if s < -0.06 or s > L + 0.06: continue
			var t := absf(px * d.y - pz * d.x) / hw
			if t > 1.4: continue
			var q := (j * mw + i) * 2; var nw := clampf(_wear.get_noise_2d(px + a.x, pz + a.y) * 1.7 + 0.5, 0.0, 1.0)
			if t > 1.0: _rut[q] = int(lerpf(_rut[q], 128.0 + 40.0 * k * nw * nw, (1.4 - t) * 1.6)); continue
			var bar := 1.0 if fposmod((s + ph) / pitch + t * 0.55, 1.0) < 0.52 else 0.0
			_rut[q] = int(lerpf(_rut[q], 128.0 - k * (0.35 + 0.65 * nw) * (30.0 + 58.0 * bar), 0.85)); _rut[q + 1] = maxi(_rut[q + 1], int(255.0 * k * smoothstep(1.05, 0.7, t)))
	_map_dirty = true
func clear(x: float, z: float, r: float) -> void:
	for j in range(maxi(0, int((z - r - BOX.z0) / MAP)), mini(mh, int((z + r - BOX.z0) / MAP) + 1)):
		for i in range(maxi(0, int((x - r - BOX.x0) / MAP)), mini(mw, int((x + r - BOX.x0) / MAP) + 1)):
			if Vector2(BOX.x0 + i * MAP - x, BOX.z0 + j * MAP - z).length_squared() < r * r: var q := (j * mw + i) * 2; _rut[q] = 128; _rut[q + 1] = 0; _map_dirty = true
func _shade(x: float, z: float, sz: float) -> void:                                   # мягкая тень неба вокруг камня: в полтора поперечника
	var R := sz * 0.85 + 0.05; var u := (x - BOX.x0) / MAP - 0.5; var v := (z - BOX.z0) / MAP - 0.5; var n := R / MAP
	for j in range(maxi(0, int(ceil(v - n))), mini(mh - 1, int(v + n)) + 1):
		for i in range(maxi(0, int(ceil(u - n))), mini(mw - 1, int(u + n)) + 1):
			var t := 1.0 - Vector2(i - u, j - v).length() / n
			if t > 0.0: var q := j * mw + i; _occ[q] = maxi(_occ[q], int(255.0 * minf(1.0, t * 1.7) * minf(1.0, sz / 0.16)))

# ---------- подъезды ----------
## Следы прошлых разгрузок: заезд с проезда вдоль фронта, разворот, задний ход к валу и выезд — по двум колеям (спарка ≈ 1,3 м)
func _approaches() -> void:
	var F := Layout.DUMP_FRONT; var r := RandomNumberGenerator.new(); r.seed = 55
	for s in 10:
		var x: float = F.x0 + s * ((F.x1 - F.x0) / 9.0); var top := T.height_at(x, F.road_z - 15.0); var cz: float = F.road_z - 15.0
		while cz > -990.0 and T.height_at(x, cz - 1.0) > top - 1.5: cz -= 1.0
		for pass_ in 2:
			var jx := x + r.randf_range(-1.6, 1.6); var end := cz + r.randf_range(8.5, 10.5); var turn := Vector2(jx, -800.0 + r.randf_range(-3.0, 3.0))
			_ruts([Vector2(jx - 24.0, -783.0), Vector2(jx - 7.0, -786.0), turn, turn + Vector2(0, -4)], 0.55)
			_ruts([Vector2(jx, -796.0), Vector2(jx, -806.0), Vector2(jx + r.randf_range(-0.6, 0.6), end)], 0.9)
			_ruts([turn, Vector2(jx + 5.0, -788.0), Vector2(jx + 22.0, -783.0)], 0.7)

func _ruts(pts: Array, k: float) -> void:
	var c := Curve2D.new()
	for q in pts.size():
		var d: Vector2 = (pts[mini(q + 1, pts.size() - 1)] - pts[maxi(q - 1, 0)]) / 5.0; c.add_point(pts[q], -d, d)
	var L := c.get_baked_length(); var prev := c.sample_baked(0.0); var s := 2.0
	while s <= L:
		var p := c.sample_baked(s); var o := (p - prev).orthogonal().normalized()
		for e: float in [-2.05, -1.2, 1.2, 2.05]: tyre(prev + o * e, p + o * e, 0.74, k)      # задние спарки: четыре шины по 0,74 м
		prev = p; s += 2.0

# ---------- россыпь ----------
func _scatter() -> void:
	var r := RandomNumberGenerator.new(); r.seed = 9120; var cl := FastNoiseLite.new(); cl.seed = 77; cl.frequency = 1.0 / 6.0; cl.fractal_octaves = 2
	var mat := RockMat.ground_stone(); var cx := int(ceil((BOX.x1 - BOX.x0) / CELL)); var cz := int(ceil((BOX.z1 - BOX.z0) / CELL))
	for ci in cx * cz:
		var x0: float = BOX.x0 + (ci % cx) * CELL; var z0: float = BOX.z0 + (ci / cx) * CELL
		var w := minf(CELL, BOX.x1 - x0); var d := minf(CELL, BOX.z1 - z0)
		for S: Array in SIZES:
			var P := [[], []]
			for q in int(w * d * float(S[3])):
				var x := x0 + r.randf() * w; var z := z0 + r.randf() * d; var rb := rub(_dk(x, z))
				if rb < 0.5:                                                          # у подошвы вала россыпь редеет плавно, а не по линии
					for e in [2.0, 4.0]: rb = maxf(rb, rub(_dk(x, z - e)) * (1.0 - e / 5.0))
				var cn := clampf(cl.get_noise_2d(x, z) * 1.6 + 0.5, 0.0, 1.0)
				var ro := lerpf(S[2] * 2.6 * cn * cn, float(S[3]) * (0.45 + 0.55 * cn), rb * rb)
				ro *= 1.0 - 0.92 * smoothstep(0.1, 0.5, _comp(x, z)); ro *= smoothstep(-791.0, -797.0, z)
				if r.randf() * float(S[3]) > ro: continue
				P[r.randi() % 2].append(_stone(r, x, z, lerpf(S[0], S[1], pow(r.randf(), 1.8))))
			for h in 2: _add_mm(P[h], RockShapes.small(r.randi()) if float(S[1]) < 0.13 else RockShapes.hull(r.randi()), mat, float(S[4]))

	_yard(r, mat)

## Площадка отсыпки у подошвы отвала: редкие куски 12–45 см, просыпанные с кузовов (вне проездов)
func _yard(r: RandomNumberGenerator, mat: Material) -> void:
	var D := Layout.DUMP_ZONE; var C := 50.0; var cl := FastNoiseLite.new(); cl.seed = 81; cl.frequency = 1.0 / 14.0
	for ci in int(ceil((D.x1 - D.x0) / C)):
		for cj in int(ceil((D.z1 - D.z0) / C)):
			for S: Array in [[0.12, 0.2, 700, 110.0], [0.2, 0.45, 130, 420.0]]:
				var L := []
				for q in int(S[2]):
					var x: float = D.x0 + (ci + r.randf()) * C; var z: float = D.z0 + (cj + r.randf()) * C
					if x > D.x1 or z > D.z1 or T.zone_at(x, z) != 4 or _dk(x, z) == 3 or r.randf() > pow(clampf(cl.get_noise_2d(x, z) * 1.3 + 0.55, 0.0, 1.0), 2.5): continue
					L.append(_stone(r, x, z, lerpf(S[0], S[1], pow(r.randf(), 2.0))))
				_add_mm(L, RockShapes.hull(r.randi()), mat, float(S[3]) + 14.0)

func _stone(r: RandomNumberGenerator, x: float, z: float, sz: float) -> Array:
	var b := Basis(Vector3.UP, r.randf() * TAU) * Basis(Vector3(1, 0, 0), r.randf_range(-0.6, 0.6)) * Basis(Vector3(0, 0, 1), r.randf_range(-0.6, 0.6))
	b = b * Basis.from_scale(Vector3(r.randf_range(0.8, 1.2), r.randf_range(0.65, 1.0), r.randf_range(0.75, 1.1)) * sz)
	var t := r.randf_range(0.88, 1.35); var wrm := r.randf_range(-0.05, 0.07); var c := Color(t * (1.03 + wrm), t * 0.98, t * (0.92 - wrm))
	if r.randf() < 0.12: c = Color(0.72, 0.72, 0.74) * r.randf_range(0.85, 1.1)                # тёмные прослои
	elif r.randf() < 0.08: c = Color(1.4, 1.17, 0.95) * r.randf_range(0.8, 1.0)              # окисленные, рыжеватые
	return [b, Vector3(x, ground(x, z) + sz * SINK, z), sz, c]

func _add_mm(L: Array, mesh: Mesh, mat: Material, vis: float) -> Dictionary:
	if L.is_empty(): return {}
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.mesh = mesh; mm.instance_count = L.size()
	var ps := PackedVector3Array(); var sz := PackedFloat32Array(); var bb := Rect2(L[0][1].x, L[0][1].z, 0, 0)
	for q in L.size():
		mm.set_instance_transform(q, Transform3D(L[q][0], L[q][1])); mm.set_instance_color(q, L[q][3]); ps.append(L[q][1]); sz.append(L[q][2]); bb = bb.expand(Vector2(L[q][1].x, L[q][1].z))
		if L[q][2] > 0.09: _shade(L[q][1].x, L[q][1].z, L[q][2])
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = mat; mi.visibility_range_end = vis + CELL * 0.5
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON; add_child(mi)
	var c := {"mm": mm, "mi": mi, "pos": ps, "sz": sz, "box": bb}; _cells.append(c); return c

## Новый навал: на поверхности — крупные куски, у подошвы их больше (скатываются при отсыпке)
func add_pile(x: float, z: float, rad: float) -> void:
	var r := RandomNumberGenerator.new(); r.seed = hash(Vector2(x, z)); var made := []; var mat := RockMat.ground_stone()
	_flush()
	for S: Array in [[0.08, 0.2, 420, 90.0], [0.2, 0.62, 95, 420.0]]:
		var L := []
		for q in int(S[2]):
			var a := r.randf() * TAU; var d := rad * lerpf(0.05, 0.98, sqrt(r.randf())) * (1.0 if S[0] < 0.2 else r.randf_range(0.85, 1.05))
			L.append(_stone(r, x + cos(a) * d, z + sin(a) * d, lerpf(S[0], S[1], pow(r.randf(), 2.2))))
		made.append(_add_mm(L, RockShapes.hull(r.randi()), mat, S[3]))
	_piles.append(made)
	if _occ_tex: _occ_tex.update(_img(_occ, Image.FORMAT_R8))
	if _piles.size() > PILES_MAX:
		for c: Dictionary in _piles.pop_front(): _cells.erase(c); c.mi.queue_free()

# ---------- обновление вслед за рельефом ----------
func refresh(b: Rect2) -> void:
	var g := b.grow(3.0)
	if not g.intersects(Rect2(BOX.x0, BOX.z0, BOX.x1 - BOX.x0, BOX.z1 - BOX.z0)): return
	_box = g if not _dirty else _box.merge(g); _dirty = true

func _process(_dt: float) -> void:
	if _dirty and Time.get_ticks_msec() - _last_ms > 400: _flush()                         # не чаще 2–3 раз в секунду
	if _map_dirty and Time.get_ticks_msec() - _map_ms > 1000: _map_dirty = false; _map_ms = Time.get_ticks_msec(); _rut_tex.update(_img(_rut, Image.FORMAT_RG8))

func _flush() -> void:
	if not _dirty: return
	_dirty = false; _last_ms = Time.get_ticks_msec()
	var i0 := clampi(int((_box.position.x - BOX.x0) / STEP), 0, nx - 1); var i1 := clampi(int((_box.end.x - BOX.x0) / STEP) + 1, 0, nx - 1)
	var j0 := clampi(int((_box.position.y - BOX.z0) / STEP), 0, nz - 1); var j1 := clampi(int((_box.end.y - BOX.z0) / STEP) + 1, 0, nz - 1)
	_heights(i0, j0, i1, j1); var w := (nx - 1) / CHUNKS
	for c in CHUNKS: if i1 >= c * w - 1 and i0 <= (c + 1) * w + 1: _chunk(c)
	for c: Dictionary in _cells:
		if not (c.box as Rect2).intersects(_box): continue
		var ps: PackedVector3Array = c.pos; var mm: MultiMesh = c.mm
		for q in ps.size():
			var p := ps[q]
			if not _box.has_point(Vector2(p.x, p.z)): continue
			var y: float = ground(p.x, p.z) + c.sz[q] * SINK
			if absf(y - p.y) > 0.01: p.y = y; ps[q] = p; var x := mm.get_instance_transform(q); x.origin = p; mm.set_instance_transform(q, x)
		c.pos = ps
