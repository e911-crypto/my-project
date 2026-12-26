class_name RockHeap
extends Node3D
## Навал взорванной породы: поверхность — сетка высот с углом откоса 37° и рваной кромкой, материал — те же фотосканы щебня, что у отвала и валов
## (loose_bank.gdshader), сверху и у подошвы лежат отдельные обломки (RoadSide.stone): крупные скатываются вниз. Форму задаёт функция высоты
## (мировые x, z → высота над грунтом). Развал забоя, рудный склад и конус дроблёной руды — один и тот же код.
const TAN := 0.754      # тангенс угла естественного откоса 37°
static var _mt: ShaderMaterial
var mi := MeshInstance3D.new(); var bits: Node3D; var top := 0.0; var volume := 0.0

static func mat() -> ShaderMaterial:
	if _mt == null:
		_mt = ShaderMaterial.new(); _mt.shader = load("res://shaders/loose_bank.gdshader"); var T: Terrain = G.world.terrain; _mt.set_shader_parameter("noise_tex", T.material.get_shader_parameter("noise_tex")); RoadSide.dress(_mt); T.maps.mats.append(_mt); T.maps.bind(_mt)
	return _mt
func _init() -> void: top_level = true; add_child(mi)

## fn(x, z) → высота; box — участок в мировых метрах; res — шаг сетки; ore — тёмная руда или бурая вскрыша; n — обломков; big — наибольший, м; mid — вершина конуса, насыпанного струёй:
## мелочь остаётся наверху, крупное скатывается к подошве, по откосу — потёки осыпания
func shape(fn: Callable, box: Rect2, res: float, ore: bool, n: int, big: float, rseed := 1, mid := Vector3.INF) -> void:
	var T: Terrain = G.world.terrain; var nx := ceili(box.size.x / res) + 1; var nz := ceili(box.size.y / res) + 1; var H := PackedFloat32Array(); H.resize(nx * nz); var Y := PackedFloat32Array(); Y.resize(nx * nz); var o := Vector3(box.get_center().x, 0.0, box.get_center().y); top = 0.0; volume = 0.0
	for j in nz:
		for i in nx:
			var x := box.position.x + i * res; var z := box.position.y + j * res; var h: float = fn.call(x, z); var k := j * nx + i; H[k] = h; Y[k] = T.height_at(x, z) + maxf(h, -0.25); top = maxf(top, h); volume += maxf(h, 0.0) * res * res
	var base := Color(0.40, 0.395, 0.39) if ore else Color(0.60, 0.54, 0.47); base.a = 0.92
	var V := PackedVector3Array(); var N := PackedVector3Array(); var C := PackedColorArray(); var I := PackedInt32Array(); var id := PackedInt32Array(); id.resize(nx * nz); id.fill(-1)
	for j in range(1, nz - 1):
		for i in range(1, nx - 1):
			var k := j * nx + i; if H[k] <= -0.25 and H[k + 1] <= -0.25 and H[k - 1] <= -0.25 and H[k + nx] <= -0.25 and H[k - nx] <= -0.25: continue
			id[k] = V.size(); V.append(Vector3(box.position.x + i * res, Y[k], box.position.y + j * res) - o); N.append(Vector3(Y[k - 1] - Y[k + 1], 2.0 * res, Y[k - nx] - Y[k + nx]).normalized()); C.append(base if mid == Vector3.INF else _sorted(base, V[-1] + o, H[k], mid))
	for j in range(1, nz - 2):
		for i in range(1, nx - 2):
			var k := j * nx + i; var a := id[k]; var b := id[k + 1]; var c := id[k + nx + 1]; var d := id[k + nx]; if a < 0 or b < 0 or c < 0 or d < 0: continue
			if absf(Y[k] - Y[k + nx + 1]) < absf(Y[k + 1] - Y[k + nx]): I.append_array([a, b, c, a, c, d])
			else: I.append_array([a, b, d, b, c, d])
	if V.is_empty():      # порода выбрана вся — обломки уходят вместе с ней, иначе остаются висеть в воздухе
		mi.visible = false
		if bits != null:
			bits.queue_free()
			bits = null
		return
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = V; A[Mesh.ARRAY_NORMAL] = N; A[Mesh.ARRAY_COLOR] = C; A[Mesh.ARRAY_INDEX] = I; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	mi.mesh = am; mi.material_override = mat(); mi.position = o; mi.visible = true
	# обломки: чем ниже по откосу, тем крупнее; у подошвы часть откатилась на площадку
	if bits != null: bits.queue_free()
	bits = Node3D.new(); add_child(bits); var r := RandomNumberGenerator.new(); r.seed = rseed; var D := {}; var tint := Color(0.42, 0.42, 0.44) if ore else Color(0.86, 0.78, 0.69); var got := 0; var tr := 0
	while got < n and tr < n * 12:
		tr += 1; var x := r.randf_range(box.position.x + res, box.end.x - res); var z := r.randf_range(box.position.y + res, box.end.y - res); var h: float = H[clampi(roundi((z - box.position.y) / res), 0, nz - 1) * nx + clampi(roundi((x - box.position.x) / res), 0, nx - 1)]
		var low := 1.0 - clampf(h / maxf(top, 0.5), 0.0, 1.0); if mid != Vector3.INF and h >= 0.0 and r.randf() > 0.10 + 0.90 * low * low: continue
		if h < 0.0 and r.randf() > 0.16 * smoothstep(-2.6, 0.0, h): continue
		var sz := lerpf(0.10, big, pow(r.randf(), lerpf(5.0, 2.3, low))); if h < 0.0: sz *= 0.6
		var i := clampi(int((x - box.position.x) / res), 0, nx - 2); var j := clampi(int((z - box.position.y) / res), 0, nz - 2); var u := (x - box.position.x) / res - i; var w := (z - box.position.y) / res - j; var k := j * nx + i
		var y := lerpf(lerpf(Y[k], Y[k + 1], u), lerpf(Y[k + nx], Y[k + nx + 1], u), w); if h < 0.0: y = T.height_at(x, z)
		RoadSide.stone(bits, D, r, Vector3(x, y - sz * 0.10, z), sz, tint); got += 1
	RoadSide.flush(bits, D)

# ---------- формы ----------
static var _n1 := FastNoiseLite.new(); static var _n2 := FastNoiseLite.new()
static func _noise() -> void: _n1.seed = 41; _n1.frequency = 0.11; _n1.fractal_octaves = 3; _n2.seed = 17; _n2.noise_type = FastNoiseLite.TYPE_CELLULAR; _n2.frequency = 0.55
## Высота по расстоянию d внутрь от подошвы: откос 37°, вверху — округлая неровная площадка
static func bank(d: float, hm: float, x: float, z: float) -> float:
	var e := d + _n1.get_noise_2d(x, z) * 1.5; if e <= 0.0: return maxf(e * 0.9, -9.0)
	var h := e * TAN; var t := hm * (0.94 + 0.16 * _n1.get_noise_2d(x * 1.7 + 90.0, z * 1.7)); var s := 0.9      # плавный переход откоса в верх
	var m := -log(exp(-h / s) + exp(-t / s)) * s; return maxf(m, 0.0) + (_n2.get_noise_2d(x, z) + 0.6) * 0.22 * minf(e, 1.0)
## Развал перед экскаватором: k — доля оставшейся породы; забой отступает от ковша, рабочий откос круче естественного
static func muck(c: Vector3, f: Vector3, s: Vector3, k: float, hm: float, hw := 15.5, rear := 16.0) -> Callable:
	_noise(); var front := lerpf(rear - 7.0, -9.0, clampf(k, 0.0, 1.0)); var cut := lerpf(1.45, TAN, smoothstep(0.86, 1.0, k))
	return func(x: float, z: float) -> float:
		var fa := (x - c.x) * f.x + (z - c.z) * f.z; var sa := (x - c.x) * s.x + (z - c.z) * s.z; var d := minf(minf(fa + 9.0, hw - absf(sa)), rear - fa); var h := bank(d, hm, x, z)
		return minf(h, (fa - front + _n1.get_noise_2d(x * 1.3, z * 1.3) * 0.9) * cut) if k < 0.995 else h
## Штабель рудного склада: слившиеся навалы, верх спланирован бульдозером; передняя кромка упирается в отбойную стенку
static func stock(cx: float, z_front: float, a: float, b: float, hm: float) -> Callable:
	_noise(); var q := hm / TAN; var zc := z_front - b - q * 0.72
	return func(x: float, z: float) -> float:
		var w := _n1.get_noise_2d(x * 0.35 + 7.0, z * 0.35) * 5.0; var dx := absf(x - cx) - a - w; var dz := absf(z - zc) - b - w * 0.4; var out := Vector2(maxf(dx, 0.0), maxf(dz, 0.0)).length() + minf(maxf(dx, dz), 0.0); var h := bank(q - out, hm, x, z)
		for i in 5: var e := Vector2(x - cx - 4.0 - (i - 2) * 9.0, z - z_front + 2.6).length(); h = maxf(h, bank(3.5 + 0.5 * sin(i * 2.4) - e, 2.4, x, z)) if e < 6.0 else h      # свежие навалы самосвалов у стенки
		return minf(h, maxf((z_front - z) * 3.0 + 0.9, -1.0))
## Полосы осыпания: поперёк потока — шум по углу, вдоль откоса полоса почти не меняется
static func streak(x: float, z: float, cx: float, cz: float) -> float: var v := Vector2(x - cx, z - cz); var u := v.normalized() * 34.0; return _n1.get_noise_3d(u.x, v.length() * 0.12, u.y) * 1.6
static func _sorted(base: Color, p: Vector3, h: float, mid: Vector3) -> Color:
	var low := 1.0 - clampf(h / maxf(mid.y, 0.5), 0.0, 1.0); var f := streak(p.x, p.z, mid.x, mid.z); var big_ := smoothstep(0.10, 0.90, low + f * 0.55); var t := lerpf(1.16, 0.90, big_) * (1.0 + 0.10 * f)
	if low < 0.16: t *= lerpf(0.80, 1.0, low / 0.16)      # свежая, ещё влажная от орошения руда у вершины
	return Color(base.r * t * lerpf(1.03, 0.97, big_), base.g * t, base.b * t * lerpf(0.97, 1.03, big_), lerpf(0.34, 1.0, big_))
static func cone(cx: float, cz: float, hm: float) -> Callable:
	_noise(); return func(x: float, z: float) -> float:
		var l := Vector2(x - cx, z - cz).length(); var f := streak(x, z, cx, cz); return bank(hm / TAN - l * (1.0 + 0.05 * _n1.get_noise_2d(x, z)) + f * lerpf(0.0, 0.85, smoothstep(2.0, hm, l)), hm * 1.02, x, z)
