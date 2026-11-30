class_name Terrain
extends Node3D
## Рельеф: карта высот 2 м (источник истины для физики, техники и людей) + визуальные сетки
## (общая 6 м и детальная 2 м в карьере) + физическая коллизия HeightMapShape3D.
## Высоты изменяемы: отвалы растут, полигон заполняется, бульдозер планирует площадку.

const RES := 2.0
var n := 0
var h := PackedFloat32Array()
var zone := PackedByteArray()   # 0 природа, 1 карьер, 2 площадка, 3 дорога, 4 отвал, 5 полигон
var patches: Array = []
var material: ShaderMaterial
var collision_shape: HeightMapShape3D
var dirty_box := Rect2()
var dirty := false
var noise := FastNoiseLite.new()
var noise2 := FastNoiseLite.new()
var original := PackedFloat32Array()

func _init() -> void:
	n = int((Layout.WORLD_MAX - Layout.WORLD_MIN) / RES) + 1
	noise.seed = 1234; noise.frequency = 1.0 / 200.0; noise.fractal_octaves = 4
	noise2.seed = 99; noise2.frequency = 1.0 / 25.0; noise2.fractal_octaves = 3

func idx(i: int, j: int) -> int:
	return j * n + i

func wx(i: int) -> float:
	return Layout.WORLD_MIN + i * RES

func height_at(x: float, z: float) -> float:
	var fx := clampf((x - Layout.WORLD_MIN) / RES, 0.0, n - 1.001)
	var fz := clampf((z - Layout.WORLD_MIN) / RES, 0.0, n - 1.001)
	var i := int(fx); var j := int(fz); var u := fx - i; var v := fz - j
	var a := h[idx(i, j)]; var b := h[idx(i + 1, j)]; var c := h[idx(i, j + 1)]; var d := h[idx(i + 1, j + 1)]
	return lerpf(lerpf(a, b, u), lerpf(c, d, u), v)

func zone_at(x: float, z: float) -> int:
	var i := int(round((x - Layout.WORLD_MIN) / RES)); var j := int(round((z - Layout.WORLD_MIN) / RES))
	if i < 0 or j < 0 or i >= n or j >= n: return 0
	return zone[idx(i, j)]

func normal_at(x: float, z: float) -> Vector3:
	var e := 1.5
	return Vector3(height_at(x - e, z) - height_at(x + e, z), 2.0 * e, height_at(x, z - e) - height_at(x, z + e)).normalized()

static func _sm(a: float, b: float, x: float) -> float:
	var t := clampf((x - a) / (b - a), 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)

# ---------- генерация ----------
func generate(roads) -> void:
	h.resize(n * n); zone.resize(n * n)
	# базовый рельеф (степь с увалами) — генерация шума в C++ одним вызовом
	var img := noise.get_image(n, n, false, false, true)
	var data := img.get_data()
	for k in n * n:
		h[k] = (data[k] / 255.0 - 0.5) * 16.0
		zone[k] = 0
	_carve_pit()
	_carve_landfill()
	for p in Layout.PADS: stamp_rect(p[0], p[1], p[2], p[3], p[4], 14.0, 2)
	var D := Layout.DUMP_ZONE
	_mark_zone(D.x0 - 30, D.z0 - 10, D.x1 + 10, D.z1 + 5, 4)
	for F in Layout.faces().values(): _stamp_face_pad(F)
	if roads: roads.stamp_terrain(self)
	original = h.duplicate()

func _carve_pit() -> void:
	var P := Layout.PIT; var B := Layout.PIT_BOX
	var i0 := int((B.x0 - Layout.WORLD_MIN) / RES); var i1 := int((B.x1 - Layout.WORLD_MIN) / RES)
	var j0 := int((B.z0 - Layout.WORLD_MIN) / RES); var j1 := int((B.z1 - Layout.WORLD_MIN) / RES)
	var band: float = (1.0 - P.floor_e) / P.benches
	var wob_n := FastNoiseLite.new(); wob_n.seed = 7; wob_n.frequency = 1.0
	for j in range(j0, j1 + 1):
		var z := wx(j)
		for i in range(i0, i1 + 1):
			var x := wx(i)
			var dxp: float = (x - P.cx) / P.rx; var dzp: float = (z - P.cz) / P.rz
			var ang := atan2(dzp, dxp); var ca := cos(ang); var sa := sin(ang)
			var wob := wob_n.get_noise_2d(ca * 2.2 + 30.0, sa * 2.2) * 0.07 + wob_n.get_noise_2d(ca * 6.0 + 50.0, sa * 6.0) * 0.03
			var e := sqrt(dxp * dxp + dzp * dzp) * (1.0 - wob)
			if e >= 1.1: continue
			var k := idx(i, j)
			var blend := _sm(1.0, 1.1, e)
			var py := 0.0
			if e <= P.floor_e:
				py = -P.bench_h * P.benches + noise2.get_noise_2d(x * 0.5, z * 0.5) * 0.9
			else:
				var kb := 0
				while kb < P.benches - 1 and e < 1.0 - band * (kb + 1) + wob_n.get_noise_2d(ca * 3.5 + (kb + 1) * 13.0, sa * 3.5) * band * 0.3:
					kb += 1
				var hi: float = 1.0 - band * kb + wob_n.get_noise_2d(ca * 3.5 + kb * 13.0, sa * 3.5) * band * 0.3
				var lo: float = 1.0 - band * (kb + 1) + wob_n.get_noise_2d(ca * 3.5 + (kb + 1) * 13.0, sa * 3.5) * band * 0.3
				var wall := (hi - lo) * (0.28 + (wob_n.get_noise_2d(ca * 4.0 + kb * 9.0, sa * 4.0) + 1.0) * 0.1)
				var top: float = -P.bench_h * kb; var bot: float = -P.bench_h * (kb + 1)
				if e > hi - wall:
					var t := _sm(hi, hi - wall, e)
					py = lerpf(top, bot, t) + noise2.get_noise_2d(x * 1.6, z * 1.6) * 3.0 * sin(t * PI)  # скальный откос с выступами
				else:
					py = bot + noise2.get_noise_2d(x, z) * 0.7 + maxf(0.0, noise.get_noise_2d(x * 4.0, z * 4.0) - 0.35) * 5.0  # берма: неровности, навалы
				if e > 1.0: py = 0.0
			h[k] = lerpf(py, h[k], blend)
			if e < 1.0 or py < -1.5: zone[k] = 1

func _carve_landfill() -> void:
	var L := Layout.LANDFILL
	_for_box(L.x - L.r * 2, L.z - L.r * 3, L.x + L.r * 2, L.z + L.r * 3, func(k: int, x: float, z: float):
		var dl := Vector2(x - L.x, (z - L.z) * 0.7).length()
		if dl < L.r * 2.0:
			h[k] = minf(h[k], -L.depth * (1.0 - _sm(L.r * 0.6, L.r * 1.8, dl)) + h[k] * _sm(0.0, L.r * 2.0, dl))
			if dl < L.r * 1.1: zone[k] = 5)

func _mark_zone(x0: float, z0: float, x1: float, z1: float, zz: int) -> void:
	_for_box(x0, z0, x1, z1, func(k: int, _x: float, _z: float): zone[k] = zz)

func _for_box(x0: float, z0: float, x1: float, z1: float, fn: Callable) -> void:
	var i0 := maxi(0, int(floor((x0 - Layout.WORLD_MIN) / RES))); var i1 := mini(n - 1, int(ceil((x1 - Layout.WORLD_MIN) / RES)))
	var j0 := maxi(0, int(floor((z0 - Layout.WORLD_MIN) / RES))); var j1 := mini(n - 1, int(ceil((z1 - Layout.WORLD_MIN) / RES)))
	for j in range(j0, j1 + 1):
		for i in range(i0, i1 + 1):
			fn.call(idx(i, j), wx(i), wx(j))

func stamp_rect(cx: float, cz: float, w: float, d: float, y: float, blend: float, zz: int) -> void:
	_for_box(cx - w / 2 - blend, cz - d / 2 - blend, cx + w / 2 + blend, cz + d / 2 + blend, func(k: int, x: float, z: float):
		var dx := maxf(0.0, absf(x - cx) - w / 2); var dz := maxf(0.0, absf(z - cz) - d / 2)
		var dist := Vector2(dx, dz).length()
		var t := 1.0 - _sm(0.0, blend, dist)
		h[k] = lerpf(h[k], y, t)
		if dist == 0.0 and zz > 0: zone[k] = zz)

## рабочая площадка забоя (подрезка уступа): прямоугольник в локальной системе f/s
func _stamp_face_pad(F: Dictionary) -> void:
	var P: Array = F.pad; var E: Vector3 = F.E; var f: Vector3 = F.f; var s: Vector3 = F.s; var y: float = F.level
	var R := maxf(maxf(-P[0], P[1]), maxf(-P[2], P[3])) + 12.0
	_for_box(E.x - R, E.z - R, E.x + R, E.z + R, func(k: int, x: float, z: float):
		var rx := x - E.x; var rz := z - E.z
		var fa := rx * f.x + rz * f.z; var sa := rx * s.x + rz * s.z
		var dx := maxf(0.0, maxf(P[0] - fa, fa - P[1])); var dz := maxf(0.0, maxf(P[2] - sa, sa - P[3]))
		var dd := Vector2(dx, dz).length()
		if dd > 8.0: return
		var t := 1.0 - _sm(0.0, 8.0, dd)
		h[k] = lerpf(h[k], y + noise2.get_noise_2d(x, z) * 0.4, t))

## отсыпка (отвал, полигон) — мягкий холм
func add_mound(cx: float, cz: float, radius: float, height: float) -> void:
	_for_box(cx - radius, cz - radius, cx + radius, cz + radius, func(k: int, x: float, z: float):
		var d := Vector2(x - cx, z - cz).length()
		if d < radius:
			var t := 1.0 - d / radius
			h[k] += height * t * t * (3.0 - 2.0 * t))
	_mark_dirty(cx - radius, cz - radius, cx + radius, cz + radius)

## Взорванный блок: уступ за навалом отступает — выемка в локальной системе забоя (f — вглубь массива, s — вдоль фронта).
## d0..d1 — границы по f от центра навала, half_w — полуширина по фронту; дно выемки — уровень рабочей площадки.
func carve_block(c: Vector3, f: Vector3, s: Vector3, d0: float, d1: float, half_w: float, level: float) -> void:
	var R := maxf(d1, half_w) + 8.0
	_for_box(c.x - R, c.z - R, c.x + R, c.z + R, func(k: int, x: float, z: float):
		var rx := x - c.x; var rz := z - c.z
		var fa := rx * f.x + rz * f.z; var sa := rx * s.x + rz * s.z
		var dx := maxf(0.0, maxf(d0 - fa, fa - d1)); var dz := maxf(0.0, absf(sa) - half_w)
		var dd := Vector2(dx, dz).length()
		if dd > 5.0: return
		var t := 1.0 - _sm(0.0, 5.0, dd)
		var floor_y := level + noise2.get_noise_2d(x * 2.0, z * 2.0) * 0.6      # неровное дно после взрыва
		if h[k] > floor_y: h[k] = lerpf(h[k], floor_y, t))
	_mark_dirty(c.x - R, c.z - R, c.x + R, c.z + R)

## планировка (бульдозер, грейдер): подтягивание высот к уровню y
func flatten_to(cx: float, cz: float, radius: float, y: float, k := 0.5) -> void:
	_for_box(cx - radius, cz - radius, cx + radius, cz + radius, func(q: int, x: float, z: float):
		var d := Vector2(x - cx, z - cz).length()
		if d < radius: h[q] += (y - h[q]) * k * (1.0 - d / radius))
	_mark_dirty(cx - radius, cz - radius, cx + radius, cz + radius)

func _mark_dirty(x0: float, z0: float, x1: float, z1: float) -> void:
	var r := Rect2(x0, z0, x1 - x0, z1 - z0)
	dirty_box = r if not dirty else dirty_box.merge(r)
	dirty = true

# ---------- визуализация ----------
func build_visual() -> void:
	material = ShaderMaterial.new()
	material.shader = load("res://shaders/terrain.gdshader")
	var tex := TerrainTextures.make()
	material.set_shader_parameter("tex_grain", tex.get("tex_grain"))
	# фотограмметрические текстуры (Poly Haven, CC0): скала, щебень, грунт, снег — цвет, нормали, AO/шероховатость
	for pr in [["rock", "rock_face_03"], ["grav", "gravel_floor_02"], ["dirt", "dirt"], ["snow", "snow_02"]]:
		for mp in [["_d", "diff"], ["_n", "nor"], ["_arm", "arm"]]:
			material.set_shader_parameter(pr[0] + mp[0], PBR.tex(pr[1], mp[1]))
	material.set_shader_parameter("snow", 0.0)
	var B := Layout.PIT_BOX
	patches = [_make_patch(Layout.WORLD_MIN, Layout.WORLD_MIN, Layout.WORLD_MAX, Layout.WORLD_MAX, 3, B), _make_patch(B.x0, B.z0, B.x1, B.z1, 1, {})]
	_build_skirt()
	# физическая коллизия
	var body := StaticBody3D.new(); body.name = "TerrainBody"; body.collision_layer = 1
	collision_shape = HeightMapShape3D.new(); collision_shape.map_width = n; collision_shape.map_depth = n; collision_shape.map_data = h
	var cs := CollisionShape3D.new(); cs.shape = collision_shape; cs.scale = Vector3(RES, 1, RES)
	body.add_child(cs); add_child(body)

func _make_patch(x0: float, z0: float, x1: float, z1: float, step: int, hole: Dictionary) -> Dictionary:
	var i0 := int(round((x0 - Layout.WORLD_MIN) / RES)); var j0 := int(round((z0 - Layout.WORLD_MIN) / RES))
	var ni := int((int(round((x1 - Layout.WORLD_MIN) / RES)) - i0) / step) + 1
	var nj := int((int(round((z1 - Layout.WORLD_MIN) / RES)) - j0) / step) + 1
	var P := {"i0": i0, "j0": j0, "ni": ni, "nj": nj, "step": step,
		"x0": wx(i0), "z0": wx(j0), "x1": wx(i0 + (ni - 1) * step), "z1": wx(j0 + (nj - 1) * step)}
	var verts := PackedVector3Array(); verts.resize(ni * nj)
	var norms := PackedVector3Array(); norms.resize(ni * nj)
	var cols := PackedColorArray(); cols.resize(ni * nj)
	var uv := PackedVector2Array(); uv.resize(ni * nj)
	var tang := PackedFloat32Array(); tang.resize(ni * nj * 4)
	var ind := PackedInt32Array()
	for b in nj - 1:
		for a in ni - 1:
			if not hole.is_empty():
				var cx0 := wx(i0 + a * step); var cz0 := wx(j0 + b * step)
				if cx0 >= hole.x0 + 6 and cx0 + step * RES <= hole.x1 - 6 and cz0 >= hole.z0 + 6 and cz0 + step * RES <= hole.z1 - 6: continue
			var k := b * ni + a
			ind.append_array([k, k + 1, k + ni, k + 1, k + ni + 1, k + ni])
	P.verts = verts; P.norms = norms; P.cols = cols; P.uv = uv; P.ind = ind; P.tang = tang
	_fill_patch(P, 0, 0, ni - 1, nj - 1)
	var mi := MeshInstance3D.new(); mi.name = "TerrainPatch"; mi.material_override = material
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(mi); P.mi = mi
	_commit_patch(P)
	return P

func _commit_patch(P: Dictionary) -> void:
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = P.verts; arr[Mesh.ARRAY_NORMAL] = P.norms; arr[Mesh.ARRAY_COLOR] = P.cols; arr[Mesh.ARRAY_TEX_UV] = P.uv; arr[Mesh.ARRAY_TANGENT] = P.tang; arr[Mesh.ARRAY_INDEX] = P.ind
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	P.mi.mesh = m

## Цвет: в карьере — слои пород по глубине (окисленные рыжие сверху → серые/сизые внизу).
## Альфа вершины — коэффициент снегонакопления.
func _fill_patch(P: Dictionary, a0: int, b0: int, a1: int, b1: int) -> void:
	var verts: PackedVector3Array = P.verts; var norms: PackedVector3Array = P.norms; var cols: PackedColorArray = P.cols; var uv: PackedVector2Array = P.uv; var tang: PackedFloat32Array = P.tang
	var ni: int = P.ni; var st: int = P.step
	for b in range(b0, b1 + 1):
		var j: int = P.j0 + b * st
		for a in range(a0, a1 + 1):
			var i: int = P.i0 + a * st
			var k := b * ni + a; var q := idx(i, j)
			var y := h[q]; var x := wx(i); var z := wx(j)
			verts[k] = Vector3(x, y, z)
			var ip := mini(i + st, n - 1); var im := maxi(i - st, 0); var jp := mini(j + st, n - 1); var jm := maxi(j - st, 0)
			var nrm := Vector3(h[idx(im, j)] - h[idx(ip, j)], 2.0 * st * RES, h[idx(i, jm)] - h[idx(i, jp)]).normalized()
			norms[k] = nrm
			var tg := Vector3(2.0 * st * RES, h[idx(ip, j)] - h[idx(im, j)], 0.0).normalized()
			tang[k * 4] = tg.x; tang[k * 4 + 1] = tg.y; tang[k * 4 + 2] = tg.z; tang[k * 4 + 3] = 1.0
			uv[k] = Vector2(x, z)
			var zz := zone[q]; var sl := 1.0 - nrm.y
			var nz := noise2.get_noise_2d(x * 3.0, z * 3.0) * 0.5 + 0.5
			var c := Color()
			if zz == 1 or (zz == 3 and y < -2.0):
				var d := -y + noise.get_noise_2d(x * 3.0, z * 3.0) * 6.0
				var strata := sin(d * 0.9 + noise2.get_noise_2d(x * 0.3, z * 0.3) * 6.0) * 0.04
				if d < 14.0: c = Color(0.74, 0.43, 0.26)
				elif d < 30.0: c = Color(0.70, 0.50, 0.33).lerp(Color(0.74, 0.43, 0.26), (30.0 - d) / 32.0)
				elif d < 55.0: c = Color(0.60, 0.52, 0.42)
				elif d < 78.0: c = Color(0.50, 0.48, 0.46)
				else: c = Color(0.42, 0.45, 0.50)
				c.r += strata + (nz - 0.5) * 0.08; c.g += strata * 0.8 + (nz - 0.5) * 0.06; c.b += strata * 0.6 + (nz - 0.5) * 0.05
				if sl < 0.15: c = c.lerp(Color(0.66, 0.60, 0.52), 0.35)
				c.a = 0.0 if sl > 0.3 else 0.3
			elif zz == 4: c = Color(0.68 + nz * 0.08, 0.5 + nz * 0.05, 0.36, 0.5)
			elif zz == 2: c = Color(0.52 + nz * 0.05, 0.49 + nz * 0.05, 0.45, 0.6)
			elif zz == 3: c = Color(0.55, 0.5, 0.44, 0.1)
			elif zz == 5: c = Color(0.42, 0.37, 0.3, 0.6)
			else:
				c = Color(0.55 + nz * 0.12, 0.5 + nz * 0.1, 0.32 + nz * 0.05, 1.0)
				if sl > 0.25: c = c.lerp(Color(0.6, 0.45, 0.33, 1.0), 0.5)
			cols[k] = c
	# упакованные массивы копируются по значению — возвращаем изменённые
	P.verts = verts; P.norms = norms; P.cols = cols; P.uv = uv; P.tang = tang

## Степь за границей карты до горизонта (±14 км): пологие холмы тем же материалом и снегом, у края — точно по высоте рельефа.
## Без неё за краем карты была видна пустая полоса «нижнего неба» — граница мира.
func _build_skirt() -> void:
	var W0 := Layout.WORLD_MIN; var W1 := Layout.WORLD_MAX
	var outer: Array = [-14000.0, -9000.0, -6000.0, -4000.0, -2800.0, -2000.0, -1600.0, -1300.0, -1120.0]
	var xs: Array = outer.duplicate()
	var s := W0
	while s <= W1 + 0.1: xs.append(s); s += 40.0
	for o in outer: xs.append(-float(o))
	xs.sort()
	var nz := FastNoiseLite.new(); nz.frequency = 0.00045; nz.seed = 7; nz.fractal_octaves = 3
	var nn := xs.size()
	var verts := PackedVector3Array(); var cols := PackedColorArray(); var uvs := PackedVector2Array(); var ind := PackedInt32Array()
	for b in nn:
		for a in nn:
			var x: float = xs[a]; var z: float = xs[b]
			var cx := clampf(x, W0, W1); var cz := clampf(z, W0, W1)
			var d := maxf(absf(x - cx), absf(z - cz))                       # удаление от края карты
			var edge_y := height_at(cx, cz) - (0.35 if d < 1.0 else 0.0)
			var far_y := nz.get_noise_2d(x, z) * 45.0 + 8.0
			var y := lerpf(edge_y, far_y, smoothstep(0.0, 2500.0, d))
			verts.append(Vector3(x, y, z)); uvs.append(Vector2(x, z))
			var k := nz.get_noise_2d(x * 3.0, z * 3.0) * 0.5 + 0.5
			cols.append(Color(0.55 + k * 0.12, 0.5 + k * 0.1, 0.32 + k * 0.05, 1.0))
	for b in nn - 1:
		for a in nn - 1:
			var x0: float = xs[a]; var x1: float = xs[a + 1]; var z0: float = xs[b]; var z1: float = xs[b + 1]
			if x0 >= W0 and x1 <= W1 and z0 >= W0 and z1 <= W1: continue     # внутри карты — свой рельеф
			var k := b * nn + a
			ind.append_array([k, k + 1, k + nn, k + 1, k + nn + 1, k + nn])
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in verts.size(): st.set_color(cols[i]); st.set_uv(uvs[i]); st.add_vertex(verts[i])
	for i in ind: st.add_index(i)
	st.generate_normals(); st.generate_tangents()
	var mi := MeshInstance3D.new(); mi.name = "TerrainSkirt"; mi.mesh = st.commit(); mi.material_override = material
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

func set_snow(v: float) -> void:
	if material: material.set_shader_parameter("snow", v)
	# предохранительный вал присыпан снегом так же, как рельеф вокруг (иначе в тени он выглядел почти чёрным пятном)
	if G.world and G.world.get("roads") and G.world.roads.get("_berm_mat"):
		G.world.roads._berm_mat.albedo_color = Color(0.55, 0.45, 0.36).lerp(Color(0.86, 0.88, 0.92), clampf(v, 0.0, 1.0) * 0.75)

## перестроение изменённых участков (вызывается не чаще раза в кадр)
func refresh() -> void:
	if not dirty: return
	dirty = false
	var b := dirty_box
	for P in patches:
		if b.end.x < P.x0 or b.position.x > P.x1 or b.end.y < P.z0 or b.position.y > P.z1: continue
		var cell: float = RES * P.step
		var a0 := maxi(0, int(floor((b.position.x - P.x0) / cell)) - 1); var a1 := mini(P.ni - 1, int(ceil((b.end.x - P.x0) / cell)) + 1)
		var b0 := maxi(0, int(floor((b.position.y - P.z0) / cell)) - 1); var b1 := mini(P.nj - 1, int(ceil((b.end.y - P.z0) / cell)) + 1)
		_fill_patch(P, a0, b0, a1, b1)
		_commit_patch(P)
	collision_shape.map_data = h
