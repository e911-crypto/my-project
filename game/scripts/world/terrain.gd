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
var land: LandData
var noise := FastNoiseLite.new()
var noise2 := FastNoiseLite.new()
var maps: GroundMaps      # высота, цвет и рыхлость в узлах — для шейдеров
var original := PackedFloat32Array()
var dump_k := PackedByteArray()
var site: DumpSite = null
# ---------- следы техники: карта накатки на весь мир (≈ 1 м на пиксель): колёса и гусеницы прокатывают колеи, частые
# проезды — темнее и плотнее; на снегу — укатанная грязная колея. Бульдозер (планировка) и отсыпка навала следы стирают.
const TRACK_N := 2048
var track_img: Image
var track_tex: ImageTexture
var _track_dirty := false
var _track_up := 0.0
func _track_init() -> void:
	track_img = Image.create(TRACK_N, TRACK_N, false, Image.FORMAT_L8)
	track_tex = ImageTexture.create_from_image(track_img)
	RenderingServer.global_shader_parameter_set("track_map", track_tex)     # общая карта следов: грунт и дороги
func _track_px(x: float, z: float) -> Vector2:
	return Vector2((x - Layout.WORLD_MIN) / (Layout.WORLD_MAX - Layout.WORLD_MIN) * TRACK_N, (z - Layout.WORLD_MIN) / (Layout.WORLD_MAX - Layout.WORLD_MIN) * TRACK_N)
## Колея от a до b шириной w (м): накатка прибавляется (повторные проезды плотнее), до 1
func track_line(a: Vector3, b: Vector3, w: float, k := 0.35) -> void:
	if track_img == null: return
	if site and SoilField.get_me() == null: site.tyre(Vector2(a.x, a.z), Vector2(b.x, b.z), w)              # на месте разгрузки — отпечаток протектора
	var pa := _track_px(a.x, a.z); var pb := _track_px(b.x, b.z)
	var r := maxf(0.5, w * 0.5 * TRACK_N / (Layout.WORLD_MAX - Layout.WORLD_MIN))
	var n := maxi(1, int(pa.distance_to(pb) / 0.6))
	var ri := int(ceil(r))
	for s in n + 1:
		var c := pa.lerp(pb, float(s) / n)
		for dy in range(-ri, ri + 1):
			for dx in range(-ri, ri + 1):
				var px := int(c.x) + dx; var py := int(c.y) + dy
				if px < 0 or py < 0 or px >= TRACK_N or py >= TRACK_N: continue
				var d := Vector2(px + 0.5 - c.x, py + 0.5 - c.y).length()
				if d > r + 0.5: continue
				var v := track_img.get_pixel(px, py).r
				track_img.set_pixel(px, py, Color(minf(1.0, v + k * clampf(r + 0.5 - d, 0.0, 1.0) / float(n + 1) * 2.0), 0, 0))
	_track_dirty = true
## Стирание следов (планировка ножом, отсыпка навала)
func track_clear(x: float, z: float, radius: float) -> void:
	if track_img == null: return
	if site: site.clear(x, z, radius)
	var c := _track_px(x, z); var r := radius * TRACK_N / (Layout.WORLD_MAX - Layout.WORLD_MIN)
	for py in range(int(c.y - r), int(c.y + r) + 1):
		for px in range(int(c.x - r), int(c.x + r) + 1):
			if px < 0 or py < 0 or px >= TRACK_N or py >= TRACK_N: continue
			if Vector2(px - c.x, py - c.y).length() <= r: track_img.set_pixel(px, py, Color(0, 0, 0))
	_track_dirty = true
func _process(dt: float) -> void:
	_track_up += dt; maps.tick(dt)
	if _track_dirty and _track_up >= 1.0:                  # загрузка карты в видеопамять — не чаще раза в секунду
		_track_up = 0.0; _track_dirty = false; track_tex.update(track_img)   # отвал: 0 — нет, 1 — откос, 2 — берма/плато, 3 — съезд, 4 — вал по бровке, 5 — навалы, 6 — подошва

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
	land = LandData.read()                                              # размыв водой: сопки, балки, промоины (tools/terrain)
	if land != null and land.delta.size() == n * n:
		for k in n * n: h[k] += land.delta[k]
	_carve_pit()
	_carve_landfill()
	for p in Layout.PADS: stamp_rect(p[0], p[1], p[2], p[3], p[4], 14.0, 2)
	var D := Layout.DUMP_ZONE
	_mark_zone(D.x0 - 30, D.z0 - 10, D.x1 + 10, D.z1 + 5, 4)
	_build_dump()
	for F in Layout.faces().values(): _stamp_face_pad(F)
	if roads: roads.stamp_terrain(self)
	_dump_ramp_berms(); PitDrain.carve(self); PitEdge.ditch(self)      # нагорная канава за валом верхней бровки
	original = h.duplicate()

func _carve_pit() -> void:
	var P := Layout.PIT; var B := Layout.PIT_BOX
	var i0 := int((B.x0 - Layout.WORLD_MIN) / RES); var i1 := int((B.x1 - Layout.WORLD_MIN) / RES)
	var j0 := int((B.z0 - Layout.WORLD_MIN) / RES); var j1 := int((B.z1 - Layout.WORLD_MIN) / RES)
	if land != null and land.pit_h.size() == (i1 - i0 + 1) * (j1 - j0 + 1):       # уступы рассчитаны заранее: бровка, скальный откос, осыпь, берма (tools/terrain/bake_pit.py)
		var c := 0
		for j in range(j0, j1 + 1):
			for i in range(i0, i1 + 1):
				var b := land.pit_b[c]; var y := land.pit_h[c]; c += 1
				if b >= 1.0: continue
				var q := idx(i, j); h[q] = lerpf(y, h[q], b)
				if b <= 0.0 or y < -1.5: zone[q] = 1
		return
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
	if height > 1.0:
		track_clear(cx, cz, radius * 0.8)                      # навал засыпал следы
		if zone_at(cx, cz) == 4 and not dump_k.is_empty():                       # на отвале — рыхлая порода с кусками (DumpSite)
			_for_box(cx - radius, cz - radius, cx + radius, cz + radius, func(k: int, x: float, z: float):
				if zone[k] == 4 and Vector2(x - cx, z - cz).length() < radius * 0.85: dump_k[k] = 5)
			if site: site.refresh(dirty_box); site.add_pile(cx, cz, radius)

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
		if d < radius:
			h[q] += (y - h[q]) * k * (1.0 - d / radius)
			if dump_k.size() > q and dump_k[q] == 5 and absf(h[q] - y) < 0.25: dump_k[q] = 2)     # навал спланирован — снова площадка
	_mark_dirty(cx - radius, cz - radius, cx + radius, cz + radius)
	track_clear(cx, cz, radius * 0.7)                                         # нож срезал колею

func _mark_dirty(x0: float, z0: float, x1: float, z1: float) -> void:
	var r := Rect2(x0, z0, x1 - x0, z1 - z0)
	dirty_box = r if not dirty else dirty_box.merge(r)
	dirty = true

# ---------- отвал вскрыши ----------
## Ярусы: [подошва — расстояние от контура отвала внутрь, м; высота яруса, м; заложение откоса, м (36° — угол естественного откоса)]
const DUMP_TIERS := [[0.0, 15.0, 20.5], [42.5, 15.0, 20.5], [88.0, 12.0, 16.4]]
var _dn: Array[FastNoiseLite] = []

func _dump_noise() -> void:
	if not _dn.is_empty(): return
	for sd in [31, 32, 33, 34]:
		var f := FastNoiseLite.new(); f.seed = sd; f.fractal_octaves = 3; _dn.append(f)
	_dn[0].frequency = 1.0 / 160.0     # крупные языки отсыпки по контуру
	_dn[1].frequency = 1.0 / 38.0      # мелкие языки у каждого яруса (свой рисунок бровки)
	_dn[2].frequency = 1.0             # промоины и полосы породы вдоль линии падения
	_dn[3].frequency = 1.0 / 9.0       # неровности поверхности
	_dn[2].fractal_octaves = 2

## Глубина точки внутри контура отвала (скруглённый прямоугольник) и сторона откоса: 0 — север/юг, 1 — запад/восток
func _dump_depth(x: float, z: float) -> Vector2:
	var D := Layout.DUMP_BODY
	var cx: float = (D.x0 + D.x1) * 0.5; var cz: float = (D.z0 + D.z1) * 0.5
	var hx: float = (D.x1 - D.x0) * 0.5; var hz: float = (D.z1 - D.z0) * 0.5; var r: float = D.r
	var qx := absf(x - cx) - (hx - r); var qz := absf(z - cz) - (hz - r)
	var sdf := Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - r
	return Vector2(-sdf, _sm(-12.0, 12.0, qx - qz))

## Промоины на откосе: узкие борозды вдоль линии падения (ширина 4–10 м), рисунок вдоль бровки
func _dump_rill(x: float, z: float, side: float) -> float:
	var a := _dn[2].get_noise_2d(x * 0.075, z * 0.012)
	var b := _dn[2].get_noise_2d(z * 0.075 + 500.0, x * 0.012)
	return lerpf(a, b, side)

func _build_dump() -> void:
	_dump_noise()
	dump_k.resize(n * n); dump_k.fill(0)
	var DB := Layout.DUMP_BOX
	_for_box(DB.x0, DB.z0, DB.x1, DB.z1, func(k: int, x: float, z: float):
		var dd := _dump_depth(x, z)
		if dd.x < -40.0: return
		var big: float = _dn[0].get_noise_2d(x, z) * 11.0
		var H := 0.0; var kind := 0; var t_first := 0.0; var slope_m := 0.0
		for ti in DUMP_TIERS.size():
			var T: Array = DUMP_TIERS[ti]
			var dl: float = dd.x + big + _dn[1].get_noise_2d(x + ti * 977.0, z) * 4.5
			var u: float = (dl - T[0]) / T[2]
			var t := clampf(u, 0.0, 1.0)
			if ti == 0: t_first = t
			H += float(T[1]) * lerpf(t, t * t * (3.0 - 2.0 * t), 0.3)          # откос: прямой, у подошвы и бровки чуть скруглён
			if t > 0.03 and t < 0.97:
				kind = 1; slope_m = maxf(slope_m, 4.0 * t * (1.0 - t))
			elif t >= 0.97 and kind != 1:
				kind = 2
			var nxt: float = DUMP_TIERS[ti + 1][0] if ti + 1 < DUMP_TIERS.size() else 1e9
			var w: float = dl - T[0] - T[2]                                         # расстояние от бровки внутрь
			if w > 0.0 and dl < nxt - 2.0:
				var bump := 1.4 * exp(-pow((w - 3.2) / 1.5, 2.0))                 # предохранительный вал по бровке (≥ ½ колеса)
				H += bump - minf(w * 0.012, 0.25)                                   # берма с уклоном внутрь (вода не размывает откос)
				if bump > 0.45: kind = 4
			var ap: float = dl - T[0]
			if ap > -5.0 and ap < 2.5 and (kind == 0 or kind == 2): kind = 6        # подошва: скатившиеся крупные глыбы
			if ap > -6.0 and ap < 0.5: H += 0.55 * exp(-pow((ap + 2.0) / 2.0, 2.0))   # шлейф осыпи у подошвы
		if H < 0.05 and kind != 6: return
		# откосы: промоины вдоль линии падения и вздутия от отдельных разгрузок
		if slope_m > 0.0:
			var rl := _dump_rill(x, z, dd.y)
			H -= slope_m * 0.45 * pow(1.0 - absf(rl), 3.0)
			H += slope_m * 0.35 * _dn[3].get_noise_2d(x * 0.6, z * 0.6)
		elif kind == 2 or kind == 4:
			H += _dn[3].get_noise_2d(x, z) * 0.18                                   # спланированная поверхность, следы гусениц и колёс
		# подошва ложится на природный рельеф: в понижениях откос продолжается до земли
		var g := h[k]
		var y := H - (1.0 - t_first) * maxf(0.0, -g)
		if y > g:
			h[k] = y
			zone[k] = 4; dump_k[k] = kind
		elif kind == 6 and dd.x > -6.0:
			dump_k[k] = 6)
	# съезды на ярусы: проезжая часть 22 м, уклон 8–9 %, вал по внешней кромке; в откос — выемка, наружу — насыпь
	for R: Array in Layout.DUMP_RAMPS:
		var a: Vector3 = R[0]; var b: Vector3 = R[1]
		var half := 13.0
		var ab := Vector2(b.x - a.x, b.z - a.z); var L2 := ab.length_squared()
		_for_box(minf(a.x, b.x) - 60.0, minf(a.z, b.z) - 60.0, maxf(a.x, b.x) + 60.0, maxf(a.z, b.z) + 60.0, func(k: int, x: float, z: float):
			var ap := Vector2(x - a.x, z - a.z)
			var tt := clampf(ap.dot(ab) / L2, 0.0, 1.0)
			var pc := Vector2(a.x, a.z) + ab * tt
			var e := Vector2(x, z).distance_to(pc) - half
			if e > 45.0: return
			var target := lerpf(a.y, b.y, tt)
			var outer := z > pc.y                                                   # внешняя сторона — к площадке отсыпки (юг)
			if e <= 0.0:
				var y := target + _dn[3].get_noise_2d(x * 1.7, z * 1.7) * 0.08
				h[k] = y; zone[k] = 4; dump_k[k] = 3
			else:
				var hn: float = clampf(h[k], target - e * 0.73, target + e * 1.6)
				if absf(hn - h[k]) > 0.01:
					h[k] = hn; zone[k] = 4
					if dump_k[k] == 0 or dump_k[k] == 2: dump_k[k] = 1)

## Предохранительный вал по внешней кромке съездов (после врезки дорог — дорога его не срезает): 1,2 м, ≥ ½ колеса
func _dump_ramp_berms() -> void:
	for R: Array in Layout.DUMP_RAMPS:
		var a: Vector3 = R[0]; var b: Vector3 = R[1]
		if a.y < 0.5 and b.y < 0.5: continue
		var ab := Vector2(b.x - a.x, b.z - a.z); var L2 := ab.length_squared()
		_for_box(minf(a.x, b.x) - 20.0, minf(a.z, b.z) - 20.0, maxf(a.x, b.x) + 20.0, maxf(a.z, b.z) + 20.0, func(k: int, x: float, z: float):
			var tt := clampf(Vector2(x - a.x, z - a.z).dot(ab) / L2, 0.0, 1.0)
			var pc := Vector2(a.x, a.z) + ab * tt
			if z <= pc.y: return                                                    # только внешняя (южная) сторона
			var e := Vector2(x, z).distance_to(pc) - 12.6
			if e < 0.0 or e > 2.8 or tt <= 0.0 or tt >= 1.0: return
			var y := lerpf(a.y, b.y, tt)
			if h[k] < y - 0.5: return                                               # кромка уже обрывается — вал на бровке не нужен ниже
			h[k] = maxf(h[k], y + 1.2 * sin(PI * e / 2.8)); dump_k[k] = 4)

## Цвет отвала: вскрыша — серо-бурые породы с рыжими окисленными прослоями; откосы полосами вдоль линии падения
## (каждая разгрузка — своя порода), бермы и плато выветрены и светлее, навалы свежие и темнее, съезды укатаны.
## Альфа — снегонакопление.
func _dump_color(q: int, x: float, z: float, y: float, sl: float, nz: float) -> Color:
	var dk := dump_k[q] if dump_k.size() > q else 0
	if dk == 0: return Color(0.6 + nz * 0.07, 0.5 + nz * 0.05, 0.38, 0.5)          # площадка отсыпки
	_dump_noise()
	var dd := _dump_depth(x, z)
	var st := _dump_rill(x, z, dd.y) * 0.5 + 0.5
	var st2 := _dn[2].get_noise_2d(x * 0.035 + 90.0, z * 0.035) * 0.5 + 0.5
	var grey := Color(0.46, 0.45, 0.44); var brown := Color(0.6, 0.47, 0.35); var rust := Color(0.64, 0.46, 0.33); var dark := Color(0.33, 0.33, 0.35)
	var st3 := _dn[2].get_noise_2d(x * 0.012 + 40.0, z * 0.012) * 0.5 + 0.5          # крупные участки: порода разных уступов карьера
	var c := grey.lerp(brown, smoothstep(0.3, 0.7, st2)).lerp(dark, smoothstep(0.55, 0.8, st3) * 0.55)
	match dk:
		1, 6:
			c = c.lerp(rust, smoothstep(0.62, 0.85, st) * 0.8).lerp(dark, smoothstep(0.35, 0.1, st) * 0.6)
			c.a = 0.12 if sl > 0.12 else 0.3
		2, 4:
			c = c.lerp(Color(0.6, 0.56, 0.5), 0.45); c.a = 0.55
		3:
			c = Color(0.54, 0.5, 0.45); c.a = 0.35
		5:
			c = c.lerp(dark, 0.3).lerp(rust, smoothstep(0.6, 0.8, st2) * 0.5); c.a = 0.2
	var v := (nz - 0.5) * 0.06
	return Color(c.r + v, c.g + v, c.b + v * 0.8, c.a)

## Крупные глыбы у подошвы ярусов (при отсыпке под откос крупные куски скатываются вниз), редкие — на откосах
func _dump_rocks() -> void:
	if dump_k.is_empty(): return
	var meshes: Array = []
	for sd in 4: meshes.append(RockShapes.hull(sd * 3 + 1))
	var mat := RockMat.ground_stone()
	var rng := RandomNumberGenerator.new(); rng.seed = 4242
	var xf: Array = [[], [], [], []]; var cl: Array = [[], [], [], []]
	var DB := Layout.DUMP_BOX
	for s_ in 70000:
		var x := rng.randf_range(DB.x0 + 20.0, DB.x1 - 20.0); var z := rng.randf_range(DB.z0 + 20.0, -621.0)
		var i := int(round((x - Layout.WORLD_MIN) / RES)); var j := int(round((z - Layout.WORLD_MIN) / RES))
		var dk := dump_k[idx(i, j)]
		var pr: float = {6: 0.45, 1: 0.05, 2: 0.004, 5: 0.01}.get(dk, 0.0)
		if rng.randf() > pr: continue
		var y := height_at(x, z)
		var big := dk == 6 and y < 3.0
		var sz := rng.randf_range(0.7, 2.6) if big else (rng.randf_range(0.5, 1.6) if dk == 6 else rng.randf_range(0.35, 1.1))
		if rng.randf() < 0.08: sz *= 1.6                                            # отдельные негабариты
		var b := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3(1, 0, 0), rng.randf_range(-0.4, 0.4))
		b = b.scaled(Vector3(sz * rng.randf_range(0.8, 1.25), sz * rng.randf_range(0.7, 1.0), sz * rng.randf_range(0.8, 1.25)))
		var m := rng.randi() % 4
		xf[m].append(Transform3D(b, Vector3(x, y + sz * DumpSite.SINK, z)))
		var tone := rng.randf_range(0.7, 1.05)
		cl[m].append(Color(tone * rng.randf_range(0.95, 1.08), tone, tone * rng.randf_range(0.88, 1.0)))
	var tot := 0
	for m in 4:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.mesh = meshes[m]
		mm.instance_count = xf[m].size()
		for q in xf[m].size(): mm.set_instance_transform(q, xf[m][q]); mm.set_instance_color(q, cl[m][q])
		var mi := MultiMeshInstance3D.new(); mi.name = "DumpRocks%d" % m; mi.multimesh = mm; mi.material_override = mat
		mi.visibility_range_end = 750.0; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		add_child(mi); tot += xf[m].size()
	print("отвал: глыб у подошвы и на откосах — ", tot)

## Глыба: сфера с крупными неровностями, приплюснутая, с гранями (сколы)
static func _rock_mesh(sd: int) -> ArrayMesh:
	var sm := SphereMesh.new(); sm.radius = 0.5; sm.height = 1.0; sm.radial_segments = 10; sm.rings = 6
	var arr := sm.get_mesh_arrays()
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var nzr := FastNoiseLite.new(); nzr.seed = sd; nzr.frequency = 1.4; nzr.fractal_octaves = 2
	for i in v.size():
		var d := v[i].normalized()
		var r := 0.5 * (1.0 + nzr.get_noise_3dv(d) * 0.5)
		v[i] = Vector3(d.x * r, d.y * r * 0.7, d.z * r)
	arr[Mesh.ARRAY_VERTEX] = v
	var st := SurfaceTool.new(); st.create_from_arrays(arr); st.deindex(); st.generate_normals()
	return st.commit()

# ---------- визуализация ----------
func build_visual() -> void:
	material = ShaderMaterial.new()
	material.shader = load("res://shaders/terrain.gdshader")
	var tex := TerrainTextures.make()
	material.set_shader_parameter("tex_grain", tex.get("tex_grain"))
	# фотограмметрические текстуры (Poly Haven, CC0): снег; ниже — щебень, порода, пыль, степь и скала уступов (4K, AO/шероховатость/высота)
	for pr in [["snow", "snow_02"]]:
		for mp in [["_d", "diff"], ["_n", "nor"], ["_arm", "arm"]]:
			material.set_shader_parameter(pr[0] + mp[0], PBR.tex(pr[1], mp[1]))
	material.set_shader_parameter("dg_aniso", 4.0 if RenderingServer.get_video_adapter_type() == RenderingDevice.DEVICE_TYPE_CPU else 1000.0)   # программный рендер не фильтрует вытянутые выборки — отрезаем их, иначе грунт вдали смазан
	for pr in [["dg_pad", "rock_ground"], ["dg_rub", "gray_rocks"], ["dg_dst", "dry_mud_field_001"], ["st", "withered_grass"], ["ca", "marble_cliff_06"], ["cb", "marble_cliff_02"]]:
		for mp in [["_d", "diff"], ["_n", "nor"], ["_a", "arh"]]: material.set_shader_parameter(pr[0] + mp[0], PBR.tex(pr[1], mp[1]))
	material.set_shader_parameter("snow", 0.0)
	var B := Layout.PIT_BOX
	var DB := Layout.DUMP_BOX
	patches = [_make_patch(Layout.WORLD_MIN, Layout.WORLD_MIN, Layout.WORLD_MAX, Layout.WORLD_MAX, 2, [B, DB]), _make_patch(B.x0, B.z0, B.x1, B.z1, 1, []),
		_make_patch(DB.x0, DB.z0, DB.x1, DB.z1, 1, [DumpSite.hole()])]
	_build_skirt()
	maps = GroundMaps.new(); maps.setup(self)
	_dump_rocks()
	_track_init()
	add_child(SoilField.new()); add_child(GroundState.new())
	site = DumpSite.new(); add_child(site); site.setup(self)                  # место разгрузки: подробный грунт, обломки, подъезды
	# физическая коллизия
	var body := StaticBody3D.new(); body.name = "TerrainBody"; body.collision_layer = 1
	collision_shape = HeightMapShape3D.new(); collision_shape.map_width = n; collision_shape.map_depth = n; collision_shape.map_data = h
	var cs := CollisionShape3D.new(); cs.shape = collision_shape; cs.scale = Vector3(RES, 1, RES)
	body.add_child(cs); add_child(body)

func _make_patch(x0: float, z0: float, x1: float, z1: float, step: int, holes: Array) -> Dictionary:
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
			var cx0 := wx(i0 + a * step); var cz0 := wx(j0 + b * step); var skip := false
			for hole: Dictionary in holes:     # участки с детальной сеткой (карьер, отвал) — без грубой сетки под ними
				if cx0 >= hole.x0 + 6 and cx0 + step * RES <= hole.x1 - 6 and cz0 >= hole.z0 + 6 and cz0 + step * RES <= hole.z1 - 6: skip = true
			if skip: continue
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

## Цвет: в карьере — слои пород по глубине (выветрелые охристые сверху → серые внизу).
## Альфа вершины — коэффициент снегонакопления.
func _fill_patch(P: Dictionary, a0: int, b0: int, a1: int, b1: int) -> void:
	var verts: PackedVector3Array = P.verts; var norms: PackedVector3Array = P.norms; var cols: PackedColorArray = P.cols; var uv: PackedVector2Array = P.uv; var tang: PackedFloat32Array = P.tang
	var ni: int = P.ni; var st: int = P.step; var DBX := Layout.DUMP_BOX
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
			uv[k] = Vector2(1.0, DumpSite.rub(dump_k[q])) if zone[q] == 4 or (zone[q] == 3 and x > DBX.x0 and x < DBX.x1 and z > DBX.z0 and z < DBX.z1) else Vector2.ZERO   # U = 1 — отвал и его площадки, V — доля рыхлой породы (шейдер)
			var zz := zone[q]; var sl := 1.0 - nrm.y
			var nz := noise2.get_noise_2d(x * 3.0, z * 3.0) * 0.5 + 0.5
			var c := Color()
			if zz == 1 or (zz == 3 and y < -2.0):
				var d := -y + noise.get_noise_2d(x * 3.0, z * 3.0) * 6.0
				var strata := sin(d * 0.9 + noise2.get_noise_2d(x * 0.3, z * 0.3) * 6.0) * 0.04
				if d < 14.0: c = Color(0.60, 0.49, 0.35)                              # суглинок и выветрелый песчаник
				elif d < 30.0: c = Color(0.58, 0.51, 0.41).lerp(Color(0.60, 0.49, 0.35), (30.0 - d) / 32.0)
				elif d < 55.0: c = Color(0.50, 0.475, 0.43)
				elif d < 78.0: c = Color(0.415, 0.415, 0.41)
				else: c = Color(0.335, 0.35, 0.37)
				c.r += strata + (nz - 0.5) * 0.08; c.g += strata * 0.8 + (nz - 0.5) * 0.06; c.b += strata * 0.6 + (nz - 0.5) * 0.05
				if sl < 0.15: c = c.lerp(Color(0.64, 0.59, 0.52), 0.12)
				c.a = 0.0 if sl > 0.3 else 0.3
			elif zz == 4: c = _dump_color(q, x, z, y, sl, nz)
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
	if land != null and land.xs.size() > 0 and land.skirt.size() == land.xs.size() * land.xs.size(): _skirt_land(); return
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

## Округа до ±14 км по расчёту размыва: гряды сопок и долины; у края карты сетка на клетку заходит под рельеф карты
func _skirt_land() -> void:
	var W := Layout.WORLD_MAX; var xs := land.xs; var nn := xs.size(); var S := land.skirt
	var v := PackedVector3Array(); var nr := PackedVector3Array(); var cl := PackedColorArray(); var uv := PackedVector2Array(); var tg := PackedFloat32Array(); var ix := PackedInt32Array()
	v.resize(nn * nn); nr.resize(nn * nn); cl.resize(nn * nn); uv.resize(nn * nn); tg.resize(nn * nn * 4); var k := 0
	for b in nn:
		var z := xs[b]; var b0 := maxi(b - 1, 0); var b1 := mini(b + 1, nn - 1)
		for a in nn:
			var x := xs[a]; var a0 := maxi(a - 1, 0); var a1 := mini(a + 1, nn - 1); var m := maxf(absf(x), absf(z)); var y := S[k]
			if m <= W + 0.1: y = height_at(x, z) - (0.25 if m > W - 0.5 else 1.2)
			v[k] = Vector3(x, y, z); uv[k] = Vector2(x, z); cl[k] = Color(0.61, 0.55, 0.345, 1.0)
			nr[k] = Vector3((S[b * nn + a0] - S[b * nn + a1]) / (xs[a1] - xs[a0]), 1.0, (S[b0 * nn + a] - S[b1 * nn + a]) / (xs[b1] - xs[b0])).normalized()
			tg[k * 4] = 1.0; tg[k * 4 + 3] = 1.0; k += 1
	for b in nn - 1:
		for a in nn - 1:
			if maxf(maxf(absf(xs[a]), absf(xs[a + 1])), maxf(absf(xs[b]), absf(xs[b + 1]))) < W - 0.5: continue
			k = b * nn + a; ix.append_array([k, k + 1, k + nn, k + 1, k + nn + 1, k + nn])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = nr; arr[Mesh.ARRAY_COLOR] = cl; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_TANGENT] = tg; arr[Mesh.ARRAY_INDEX] = ix
	var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var mi := MeshInstance3D.new(); mi.name = "TerrainSkirt"; mi.mesh = am; mi.material_override = material; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi)

func set_snow(v: float) -> void:
	if material: material.set_shader_parameter("snow", v)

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
		_commit_patch(P); maps.touch(P)
	if site: site.refresh(b)
	if GroundState.get_me() != null: GroundState.get_me().changed(b)
	if PitDrain.me != null and is_instance_valid(PitDrain.me): PitDrain.me.refit(b)
	collision_shape.map_data = h
