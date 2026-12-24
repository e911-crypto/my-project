class_name CloudField
## Узор облаков: карта 20 × 20 км (r — кучевые, приведена к доле неба: порог 1 − c закрывает ровно долю c; g — перистые) и объём клубов 64³.
## Ту же карту читает процессор: закрыто ли Солнце над этим местом.
const N := 512
const V := 64
const TILE := 20000.0
static var map: PackedFloat32Array
static var tex: ImageTexture
static var vol: ImageTexture3D
static var evo := 0.0          # сдвиг второго узора, м: из-за него облака меняют форму

static func _fnl(seed_: int, type: int, f: float, oct: int) -> FastNoiseLite:
	var n := FastNoiseLite.new(); n.seed = seed_; n.noise_type = type; n.frequency = f; n.fractal_octaves = oct; n.fractal_gain = 0.5
	n.cellular_distance_function = FastNoiseLite.DISTANCE_EUCLIDEAN; n.cellular_return_type = FastNoiseLite.RETURN_DISTANCE; return n
static func _rank(a: PackedFloat32Array) -> PackedFloat32Array:
	var s := a.duplicate(); s.sort(); var o := PackedFloat32Array(); o.resize(a.size()); var m := float(a.size()); for i in a.size(): o[i] = s.bsearch(a[i]) / m
	return o

static func bake() -> void:
	if tex != null: return
	var t0 := Time.get_ticks_msec()
	var big := _fnl(11, FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 0.006, 2).get_seamless_image(N, N, false, false, 0.15, true).get_data(); var cell := _fnl(5, FastNoiseLite.TYPE_CELLULAR, 0.030, 3).get_seamless_image(N, N, true, false, 0.12, true).get_data()
	var per := _fnl(7, FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 0.022, 4).get_seamless_image(N, N, false, false, 0.12, true).get_data(); var ci := _fnl(3, FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 0.012, 6).get_seamless_image(N, N, false, false, 0.12, true).get_data()
	var a := PackedFloat32Array(); a.resize(N * N); var c := PackedFloat32Array(); c.resize(N * N)
	for i in N * N: a[i] = cell[i] * 0.0030 + per[i] * 0.0026 + big[i] * 0.0030; c[i] = ci[i]
	map = _rank(a); c = _rank(c); var d := PackedByteArray(); d.resize(N * N * 2); for i in N * N: d[i * 2] = int(map[i] * 255.0); d[i * 2 + 1] = int(c[i] * 255.0)
	tex = ImageTexture.create_from_image(Image.create_from_data(N, N, false, Image.FORMAT_RG8, d))
	var w := _fnl(21, FastNoiseLite.TYPE_CELLULAR, 0.075, 3).get_seamless_image_3d(V, V, V, true, 0.2, true); vol = ImageTexture3D.new(); vol.create(Image.FORMAT_L8, V, V, V, false, w)
	print("ОБЛАКА: узор готов за %d мс" % (Time.get_ticks_msec() - t0))

static func at(x: float, z: float) -> float:
	var u := fposmod(x / TILE, 1.0) * N - 0.5; var v := fposmod(z / TILE, 1.0) * N - 0.5; var i := int(floor(u)); var j := int(floor(v)); var f := u - i; var g := v - j
	var i0 := posmod(i, N); var i1 := posmod(i + 1, N); var j0 := posmod(j, N) * N; var j1 := posmod(j + 1, N) * N
	return lerpf(lerpf(map[j0 + i0], map[j0 + i1], f), lerpf(map[j1 + i0], map[j1 + i1], f), g)

## Доля прямого солнца, дошедшая до точки сквозь кучевые облака
static func shade(p: Vector3, s: Vector3, off: Vector2, cov: float, base: float, thick: float) -> float:
	if s.y < 0.02 or cov < 0.01 or map.is_empty(): return 1.0
	var t := (base + thick * 0.2 - p.y) / s.y; var x := p.x + s.x * t + off.x; var z := p.z + s.z * t + off.y; var c := clampf((at(x, z) + (at((x + evo * 0.8) * 1.37, (z + evo * 0.6) * 1.37) - 0.5) * 0.20 - 1.0 + cov) / 0.26, 0.0, 1.0)
	return lerpf(1.0, 0.06, smoothstep(0.12, 0.55, c))
