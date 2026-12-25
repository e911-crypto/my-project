class_name PitEdge
extends Node3D
## Верхняя бровка карьера: предохранительный породный вал по всему контуру, нагорная канава с верховой стороны, запрещающие знаки.
## Правила РК (приказ № 352, п. 2017): высота вала не менее половины диаметра колеса самосвала, ось вала — вне призмы обрушения; колесо HD785-7
## около 2,7 м, значит не менее 1,35 м. Руководство WorkSafe WA (ZMA048HA, п. 4.2): высота не менее 2 м, основание не менее 5 м, скальная
## порода отсыпкой, знаки вдоль вала. Здесь: высота 1,8–2,4 м, основание 5,8 м. Отступ подошвы от бровки 4 м, размеры канавы — ОЦЕНКА.
## Вал отсыпан самосвалами: куча вплотную к куче, гребень неровный, крупные куски скатились к подошве. На въездах — разрывы.

const HALF := 2.9            # половина основания, м
const HI := 2.1              # высота, м
const OFF := 4.0             # от бровки до подошвы вала, м
const STEP := 0.7            # шаг сечений, м
const PROF := [-1.0, -0.86, -0.72, -0.57, -0.42, -0.28, -0.14, 0.0, 0.14, 0.28, 0.42, 0.57, 0.72, 0.86, 1.0]
const DITCH := 12.9          # ось канавы от бровки, м
const DEEP := 0.95           # глубина канавы, м
const PART := 72             # сечений в одном куске сетки
static var me: PitEdge
static var line := PackedVector2Array()      # контур бровки, сглаженный наружу, шаг STEP
static var out := PackedVector2Array()       # нормаль наружу
var stats := {}

# ---------- контур ----------
## Бровка ищется по самому рельефу: луч от степи к центру чаши, первая точка на 2 м ниже земли в 8 м позади. Затем огибающая наружу и сглаживание
static func trace(T: Terrain) -> void:
	var P := Layout.PIT; var N := 1440; var E := PackedFloat32Array(); E.resize(N); var de := 0.0025
	for a in N:
		var th := TAU * a / N; var d := Vector2(P.rx * cos(th), P.rz * sin(th)); var back := 8.0 / d.length(); var e := 1.10; var got := 0.98
		while e > 0.80:
			var p := d * e; var q := d * (e + back)
			if T.height_at(P.cx + p.x, P.cz + p.y) < T.height_at(P.cx + q.x, P.cz + q.y) - 2.0: got = e; break
			e -= de
		E[a] = got + 1.2 / d.length()
	var M := PackedFloat32Array(); M.resize(N)
	for a in N:
		var m := 0.0
		for q in range(-11, 12): m = maxf(m, E[posmod(a + q, N)])
		M[a] = m
	for pass_ in 2:
		var S := PackedFloat32Array(); S.resize(N)
		for a in N:
			var s := 0.0
			for q in range(-8, 9): s += M[posmod(a + q, N)]
			S[a] = s / 17.0
		M = S
	var raw := PackedVector2Array(); raw.resize(N + 1)
	for a in N + 1: var th := TAU * a / N; var r := M[a % N]; raw[a] = Vector2(P.cx + r * P.rx * cos(th), P.cz + r * P.rz * sin(th))
	line = PackedVector2Array(); out = PackedVector2Array(); var left := 0.0
	for a in N:
		var L := raw[a].distance_to(raw[a + 1]); var s := left
		while s < L: line.append(raw[a].lerp(raw[a + 1], s / L)); s += STEP
		left = s - L
	var n := line.size(); out.resize(n)
	for i in n: var t := (line[(i + 4) % n] - line[posmod(i - 4, n)]).normalized(); out[i] = Vector2(t.y, -t.x)
	if out[0].dot(line[0] - Vector2(P.cx, P.cz)) < 0.0: for i in n: out[i] = -out[i]

## Нагорная канава — в самом рельефе (вода из GroundState в неё стекает); только там, где степь наклонена к карьеру. Вызывается при построении рельефа
static func ditch(T: Terrain) -> void:
	trace(T); var n := line.size(); var W := PackedFloat32Array(); W.resize(n)
	for i in n:
		var o := out[i]; var p := line[i]; var up := T.height_at(p.x + o.x * 48.0, p.y + o.y * 48.0) - T.height_at(p.x + o.x * DITCH, p.y + o.y * DITCH); var c := p + o * DITCH; var ok := up > 0.35
		for q in 8:
			var v := Vector2.from_angle(TAU * q / 8.0)
			for r: float in [0.0, 6.0, 11.0]: if T.zone_at(c.x + v.x * r, c.y + v.y * r) != 0: ok = false
		W[i] = 1.0 if ok else 0.0
	_wrap(W, 0.05); var D := {}; var K := {}
	for i in range(0, n, 2):
		if W[i] <= 0.0: continue
		var c := line[i] + out[i] * DITCH; var ci := roundi((c.x - Layout.WORLD_MIN) * 0.5); var cj := roundi((c.y - Layout.WORLD_MIN) * 0.5)
		for j in range(cj - 3, cj + 4):
			for k in range(ci - 3, ci + 4):
				var id := j * T.n + k; var d := c.distance_to(Vector2(Layout.WORLD_MIN + k * 2.0, Layout.WORLD_MIN + j * 2.0))
				if d < D.get(id, 99.0): D[id] = d; K[id] = W[i]
	for id: int in D: var d: float = D[id] / 1.75; T.h[id] -= DEEP * K[id] * exp(-d * d)

## Плавные концы на замкнутом контуре: не круче k на шаг
static func _wrap(a: PackedFloat32Array, k: float) -> void:
	var n := a.size()
	for q in n * 2: var i := q % n; a[i] = minf(a[i], a[posmod(i - 1, n)] + k)
	for q in range(n * 2 - 1, -1, -1): var i := q % n; a[i] = minf(a[i], a[(i + 1) % n] + k)

# ---------- вал ----------
func setup(T: Terrain) -> void:
	name = "PitEdge"; me = self; var t0 := Time.get_ticks_msec(); if line.is_empty(): trace(T)
	var R: Roads = G.world.roads; var side := R.side; var n := line.size(); var M := PackedFloat32Array(); M.resize(n); var nz := FastNoiseLite.new(); nz.seed = 91; nz.frequency = 0.5; nz.fractal_octaves = 3
	for i in n:
		var c := line[i] + out[i] * (OFF + HALF); var ok := side.sd_at(c.x, c.y) > HALF + 1.6 and T.zone_at(c.x, c.y) in [0, 1]
		if ok: for v: Vector2 in [Vector2(5, 0), Vector2(-5, 0), Vector2(0, 5), Vector2(0, -5)]: if T.zone_at(c.x + v.x, c.y + v.y) in [2, 3, 4, 5]: ok = false
		M[i] = 1.0 if ok else 0.0
	_wrap(M, 0.16)
	var w := PROF.size(); var r := RandomNumberGenerator.new(); r.seed = 352; var D := {}; var rows := []; rows.resize(n); var cols := []; cols.resize(n); var len_ := 0.0; var hsum := 0.0
	var tris := 0; var H := _piles(n, r, nz)
	for i in n:
		if M[i] <= 0.0: continue
		var m := M[i]; var s := i * STEP; var hump := H[i].x; var no := out[i]; var wob := 0.75 * nz.get_noise_2d(s * 0.05, 40.0) + H[i].y
		var hh := (HI * hump + 0.16 * nz.get_noise_2d(s * 0.16, 3.0)) * sqrt(m); var half := HALF * (0.55 + 0.45 * hump) * (0.45 + 0.55 * m); var c := line[i] + no * (OFF + HALF + wob)
		var zc := T.maps.color_at(c.x + no.x * 3.0, c.y + no.y * 3.0); var base := Color(0.585, 0.54, 0.48).lerp(Color(zc.r, zc.g, zc.b), 0.30); var row := PackedVector3Array(); row.resize(w); var cc := PackedColorArray(); cc.resize(w)
		for j in w:
			var u: float = PROF[j]; var au := absf(u); var p := c + no * (u * half); var f := 1.0 - pow(au, 1.28); var y := T.height_at(p.x, p.y)
			var lump := (nz.get_noise_3d(p.x * 1.1, u * 2.0, p.y * 1.1) * 0.34 + nz.get_noise_3d(p.x * 3.4, 9.0, p.y * 3.4) * 0.15) * minf(f * 2.0, 1.0) * m
			row[j] = Vector3(p.x, y + hh * f + lump if au < 0.99 else y - 0.18, p.y); var k := base * (0.92 + 0.22 * nz.get_noise_2d(s * 0.22, u * 2.0 + 60.0)); k.a = clampf(0.80 + 0.4 * nz.get_noise_2d(s * 0.4, u * 3.0 + 20.0) + 0.12 * au, 0.45, 1.0); cc[j] = k
		rows[i] = row; cols[i] = cc; len_ += STEP; hsum += hh * STEP
		# обломки: на откосах мелочь, крупные куски скатились к подошве
		for q in 5 + r.randi() % 4:
			var u := clampf(r.randfn(0.0, 0.62), -1.45, 1.45); var low := smoothstep(0.35, 1.1, absf(u)); var sz := lerpf(0.07 + 0.30 * pow(r.randf(), 2.6), 0.12 + 1.05 * pow(r.randf(), 4.2), low) * (0.5 + 0.5 * m); var p := c + no * (u * half) + Vector2(-no.y, no.x) * r.randf_range(-0.4, 0.4)
			var y := T.height_at(p.x, p.y) + hh * maxf(0.0, 1.0 - pow(absf(u), 1.28)); RoadSide.stone(self, D, r, Vector3(p.x, y - sz * 0.08, p.y), sz, Color(0.93, 0.87, 0.80))
	for a in range(0, n, PART): tris += _part(rows, cols, a, mini(PART, n - a) + 1, n, w)
	var st := RoadSide.flush(self, D); var sg := _signs(T, M)
	stats = {"len": len_, "h": hsum / maxf(len_, 1.0), "tris": tris + st.z, "stones": st.x, "signs": sg}
	print("бровка карьера: контур ", snappedf(n * STEP, 1.0), " м, вал ", snappedf(len_, 1.0), " м, средняя высота ", snappedf(stats.h, 0.01), " м, граней ", stats.tris, ", камней ", st.x, ", знаков ", sg, ", ", Time.get_ticks_msec() - t0, " мс")

## Высота (доля от HI) и смещение гребня по длине вала. Кучи разного размера в 2,5–9 м друг от друга, местами две подряд; часть вала поправлена бульдозером — там гребень ровный
func _piles(n: int, r: RandomNumberGenerator, nz: FastNoiseLite) -> PackedVector2Array:
	var o := PackedVector2Array(); o.resize(n); var L := n * STEP; var s := 0.0; var A := PackedFloat32Array(); A.resize(n); var B := PackedFloat32Array(); B.resize(n); B.fill(0.001)
	while s < L:
		var hgt := clampf(r.randfn(1.04, 0.13), 0.78, 1.30); var w := r.randf_range(3.2, 5.6) * (0.75 + 0.25 * hgt); var sh := r.randfn(0.0, 0.42); var sk := r.randf_range(0.75, 1.3)      # высота, полуширина, сдвиг поперёк, перекос
		for q in range(int((s - w * 1.4) / STEP), int((s + w * 1.4) / STEP) + 1):
			var d := q * STEP - s; var u := absf(d) / (w * (sk if d > 0.0 else 1.0 / sk)); if u >= 1.0: continue
			var i := posmod(q, n); var y := hgt * (1.0 - pow(u, 1.45)); A[i] = maxf(A[i], y) + 0.05 * minf(A[i], y); o[i].y += sh * y * y; B[i] += y * y
		s += r.randf_range(2.4, 4.2) if r.randf() < 0.45 else r.randf_range(4.0, 8.0)
	for i in n:
		var g := smoothstep(0.12, 0.30, nz.get_noise_2d(i * STEP * 0.022, 77.0)); var flat := 0.90 + 0.05 * nz.get_noise_2d(i * STEP * 0.3, 5.0)      # g — правленый ножом участок
		o[i] = Vector2(clampf(lerpf(maxf(A[i], 0.66), flat, g), 0.66, 1.22), o[i].y / B[i] * (1.0 - 0.7 * g))
	return o

func _part(rows: Array, cols: Array, a: int, cnt: int, n: int, w: int) -> int:
	var V := PackedVector3Array(); var C := PackedColorArray(); var I := PackedInt32Array(); var at := PackedInt32Array(); at.resize(cnt); at.fill(-1); var N := PackedVector3Array()
	for q in cnt:
		var i := (a + q) % n; if rows[i] == null: continue
		at[q] = V.size(); V.append_array(rows[i]); C.append_array(cols[i]); var up: PackedVector3Array = rows[i] if rows[(i + 1) % n] == null else rows[(i + 1) % n]; var dn: PackedVector3Array = rows[i] if rows[posmod(i - 1, n)] == null else rows[posmod(i - 1, n)]; var me_: PackedVector3Array = rows[i]
		for j in w:
			var v := (me_[mini(j + 1, w - 1)] - me_[maxi(j - 1, 0)]).cross(up[j] - dn[j]); N.append((v if v.y > 0.0 else -v).normalized() if v.length() > 1e-6 else Vector3.UP)
		if q > 0 and at[q - 1] >= 0:
			var A := at[q - 1]; var B := at[q]
			for j in w - 1: I.append_array([A + j, A + j + 1, B + j, A + j + 1, B + j + 1, B + j])
	if I.is_empty(): return 0
	var p0 := V[I[0]]; var p1 := V[I[1]]; var p2 := V[I[2]]
	if (p1 - p0).cross(p2 - p0).y > 0.0: for q in range(0, I.size(), 3): var x := I[q + 1]; I[q + 1] = I[q + 2]; I[q + 2] = x      # лицевая сторона движка — по часовой стрелке
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_COLOR] = C; arr[Mesh.ARRAY_INDEX] = I
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); var mi := MeshInstance3D.new(); mi.mesh = m; mi.material_override = RockHeap.mat(); add_child(mi); G.world.roads._surface_body(mi)
	return I.size() / 3

# ---------- знаки ----------
## Щит на оцинкованной стойке у внешней подошвы, лицом к степи, через 55–75 м
func _signs(T: Terrain, M: PackedFloat32Array) -> int:
	var tx: Texture2D = load("res://assets/textures/signs/bort.png"); var fm := StandardMaterial3D.new(); fm.albedo_texture = tx; fm.roughness = 0.42; fm.metallic = 0.0; fm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var zn: Material = TownProps.mat("zinc"); var plate := BoxMesh.new(); plate.size = Vector3(1.20, 0.80, 0.003); var face := QuadMesh.new(); face.size = Vector2(1.19, 0.79); var post := CylinderMesh.new(); post.top_radius = 0.030; post.bottom_radius = 0.030; post.height = 3.0; post.radial_segments = 20
	var rail := BoxMesh.new(); rail.size = Vector3(1.10, 0.035, 0.028); var r := RandomNumberGenerator.new(); r.seed = 12; var i := 20; var c := 0; var n := line.size()
	while i < n:
		if M[i] >= 1.0:
			var o := out[i]; var p := line[i] + o * (OFF + HALF * 2.0 + 0.75); var X := Transform3D(Basis(Vector3.UP, atan2(o.x, o.y) + r.randf_range(-0.10, 0.10)) * Basis(Vector3.BACK, r.randf_range(-0.03, 0.03)) * Basis(Vector3.RIGHT, r.randf_range(-0.03, 0.03)), Vector3(p.x, T.height_at(p.x, p.y), p.y))
			for sd: float in [-0.42, 0.42]: _put(post, zn, X * Transform3D(Basis(), Vector3(sd, 1.05, -0.062)))
			for h: float in [1.80, 2.30]: _put(rail, zn, X * Transform3D(Basis(), Vector3(0, h, -0.017)))
			_put(plate, zn, X * Transform3D(Basis(), Vector3(0, 2.05, 0.0))); _put(face, fm, X * Transform3D(Basis(), Vector3(0, 2.05, 0.0032))); c += 1
		i += int(r.randf_range(55.0, 75.0) / STEP)
	return c
func _put(m: Mesh, mt: Material, X: Transform3D) -> void:
	var mi := MeshInstance3D.new(); mi.mesh = m; mi.material_override = mt; mi.transform = X; mi.visibility_range_end = 420.0; add_child(mi)

## Расстояние от точки до бровки, м (радар устойчивости и правила стоянки техники)
static func dist(x: float, z: float) -> float:
	var b := 1e9; var p := Vector2(x, z)
	for i in range(0, line.size(), 6): b = minf(b, p.distance_squared_to(line[i]))
	return sqrt(b)
