class_name Hamster
extends Node3D
## Джунгарский хомячок «Свинёнок» старшего механика Оппермана В.В. — детальная сцена: офисный стеллаж (кромка,
## папки, книги, календарь 2026, ключница с ключом), акриловый вольер (толстые кромки, винты, крышка с отверстиями,
## царапины), подстилка (стружка, клочки ваты), фиолетовое колесо с перекладинами и подставкой, домик из чёрного
## пористого материала с арочным входом, половинка варёного яйца, корм, семечки, мисочка с водой.
## Поведение: сон днём, бег в колесе вечером и ночью, обнюхивание, еда, охота на мотыльков, битва с богомолом.
## История: Владимир Владимирович спас Свинёнка совсем крохой от кошки и с тех пор заботится о нём.

const W := 0.62
const D := 0.34
const H := 0.34
const Y0 := 1.09
var body: Node3D
var wheel: Node3D
var food_mi: MeshInstance3D
var satiety := 0.8
var state := "sleep"
var target := Vector3.ZERO
var _t := 0.0
var last_fed := ""
var keeper := "Опперман Владимир Владимирович"
const STORY := "Владимир Владимирович спас Свинёнка совсем крохой, когда на него охотилась кошка, и с тех пор заботится о нём."
var rng := RandomNumberGenerator.new()
var prey: Node3D = null         # мотылёк или богомол
var prey_kind := ""
var leftovers: Array = []       # ножки богомола на подстилке
var trophies := {"moth": 0, "mantis": 0}

# ---------- материалы с текстурами ----------
func _m(c: Color, r := 0.6, met := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = r; m.metallic = met; return m

func _noise(freq: float, oct := 4, cell := false) -> NoiseTexture2D:
	var n := FastNoiseLite.new(); n.frequency = freq; n.fractal_octaves = oct; n.seed = rng.randi()
	if cell: n.noise_type = FastNoiseLite.TYPE_CELLULAR
	var t := NoiseTexture2D.new(); t.noise = n; t.seamless = true; t.width = 256; t.height = 256
	return t

func _wood() -> StandardMaterial3D:   # ЛДСП «дуб»: волокна
	var m := _m(Color(1, 1, 1), 0.7)
	var n := FastNoiseLite.new(); n.frequency = 0.02; n.fractal_octaves = 3; n.seed = 11
	var t := NoiseTexture2D.new(); t.noise = n; t.width = 512; t.height = 64; t.seamless = true
	var g := Gradient.new(); g.set_color(0, Color(0.72, 0.58, 0.4)); g.set_color(1, Color(0.95, 0.84, 0.66)); t.color_ramp = g
	m.albedo_texture = t; m.uv1_scale = Vector3(3, 1, 1); return m

func _fur(c: Color) -> StandardMaterial3D:   # шерсть: мелкий шум, матовая
	var m := _m(Color(1, 1, 1), 1.0); var t := _noise(0.35, 3)
	var g := Gradient.new(); g.set_color(0, c.darkened(0.25)); g.set_color(1, c.lightened(0.18)); t.color_ramp = g
	m.albedo_texture = t; m.uv1_scale = Vector3(6, 6, 6); return m

func _foam() -> StandardMaterial3D:   # чёрный пористый материал домика
	var m := _m(Color(1, 1, 1), 1.0); var t := _noise(0.6, 2, true)
	var g := Gradient.new(); g.set_color(0, Color(0.02, 0.02, 0.025)); g.set_color(1, Color(0.16, 0.16, 0.17)); t.color_ramp = g
	m.albedo_texture = t; m.uv1_scale = Vector3(5, 5, 5); return m

func _ready() -> void:
	rng.seed = 2026
	var k := Kit.new()
	var wood := _wood(); var edge := _m(Color(0.8, 0.68, 0.5), 0.5)
	# ---------- стеллаж ----------
	for sx in [-0.45, 0.45]:
		k.box(wood, Vector3(0.018, 2.0, 0.42), Vector3(sx, 1.0, 0)); k.box(edge, Vector3(0.019, 2.0, 0.004), Vector3(sx, 1.0, 0.21))
	for y in [0.02, 0.4, 1.08, 1.5, 1.98]:
		k.box(wood, Vector3(0.882, 0.018, 0.42), Vector3(0, y, 0)); k.box(edge, Vector3(0.882, 0.019, 0.004), Vector3(0, y, 0.21))
		for sx in [-0.43, 0.43]: k.cyl(_m(Color(0.7, 0.7, 0.72), 0.3, 0.8), 0.003, 0.003, 0.01, Vector3(sx, y - 0.012, 0.15), Vector3(0, 0, PI / 2), 6)
	k.box(wood, Vector3(0.9, 2.0, 0.008), Vector3(0, 1.0, -0.21))
	var cols := [Color(0.9, 0.88, 0.8), Color(0.86, 0.84, 0.76), Color(0.92, 0.9, 0.84)]
	for i in 6:   # папки-регистраторы
		var x := -0.33 + i * 0.105
		k.box(_m(cols[i % 3], 0.9), Vector3(0.095, 0.31, 0.3), Vector3(x, 1.665, 0.0))
		k.box(_m(Color(0.98, 0.98, 0.97), 0.8), Vector3(0.06, 0.07, 0.002), Vector3(x, 1.72, 0.151))
		k.box(_m(Color(0.15, 0.15, 0.17), 0.6), Vector3(0.018, 0.018, 0.003), Vector3(x, 1.59, 0.152))
	for i in 5: k.box(_m([Color(0.88, 0.86, 0.8), Color(0.8, 0.79, 0.74)][i % 2], 0.95), Vector3(0.36, 0.035, 0.27), Vector3(-0.2, 1.53 + i * 0.037, 0.02), Vector3(0, rng.randf_range(-0.05, 0.05), 0))
	k.box(_m(Color(0.1, 0.45, 0.78), 0.5), Vector3(0.38, 0.03, 0.28), Vector3(-0.2, 1.72, 0.02))
	k.box(_m(Color(0.96, 0.96, 0.95), 0.9), Vector3(0.28, 0.22, 0.2), Vector3(0.25, 2.1, 0.0), Vector3(0, 0, 0.12))
	k.box(_m(Color(0.97, 0.97, 0.96), 0.9), Vector3(0.3, 0.21, 0.002), Vector3(-0.15, 0.85, 0.212))   # календарь 2026
	for r in 3:
		for c in 4: k.box(_m(Color(0.5, 0.5, 0.52), 0.9), Vector3(0.058, 0.038, 0.001), Vector3(-0.26 + c * 0.072, 0.92 - r * 0.06, 0.2135))
	var steel := _m(Color(0.82, 0.83, 0.84), 0.35, 0.6)
	k.box(steel, Vector3(0.22, 0.3, 0.07), Vector3(0.24, 0.85, 0.18))   # ключница
	k.cyl(_m(Color(0.6, 0.6, 0.62), 0.25, 0.9), 0.012, 0.012, 0.012, Vector3(0.3, 0.93, 0.218), Vector3(PI / 2, 0, 0), 12)
	k.box(_m(Color(0.75, 0.72, 0.6), 0.3, 0.9), Vector3(0.008, 0.03, 0.003), Vector3(0.3, 0.905, 0.224))
	k.cyl(_m(Color(0.7, 0.7, 0.72), 0.3, 0.9), 0.012, 0.012, 0.002, Vector3(0.3, 0.88, 0.226), Vector3(PI / 2, 0, 0), 14)
	# ---------- акриловый вольер ----------
	var acr := _m(Color(0.88, 0.92, 0.96, 0.12), 0.04); acr.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var acr_edge := _m(Color(0.8, 0.88, 0.9, 0.5), 0.05); acr_edge.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var y0 := Y0
	for zz in [D / 2, -D / 2]: k.box(acr, Vector3(W, H, 0.006), Vector3(0, y0 + H / 2, zz))
	for xx in [-W / 2, W / 2]: k.box(acr, Vector3(0.006, H, D), Vector3(xx, y0 + H / 2, 0))
	k.box(acr, Vector3(W + 0.012, 0.006, D + 0.012), Vector3(0, y0 + H, 0))
	for e in [[Vector3(W, 0.008, 0.008), Vector3(0, y0 + H, D / 2)], [Vector3(W, 0.008, 0.008), Vector3(0, y0 + H, -D / 2)], [Vector3(0.008, 0.008, D), Vector3(W / 2, y0 + H, 0)], [Vector3(0.008, 0.008, D), Vector3(-W / 2, y0 + H, 0)],
			[Vector3(0.008, H, 0.008), Vector3(W / 2, y0 + H / 2, D / 2)], [Vector3(0.008, H, 0.008), Vector3(-W / 2, y0 + H / 2, D / 2)], [Vector3(0.008, H, 0.008), Vector3(W / 2, y0 + H / 2, -D / 2)], [Vector3(0.008, H, 0.008), Vector3(-W / 2, y0 + H / 2, -D / 2)]]:
		k.box(acr_edge, e[0], e[1])
	var screw := _m(Color(0.75, 0.75, 0.78), 0.3, 0.9)
	for sx in [-1, 1]:
		for sy in [0.04, H - 0.04]: k.cyl(screw, 0.004, 0.004, 0.003, Vector3(sx * (W / 2 - 0.02), y0 + sy, D / 2 + 0.004), Vector3(PI / 2, 0, 0), 10)
	for i in 14: k.cyl(_m(Color(0.25, 0.25, 0.28), 0.5), 0.004, 0.004, 0.008, Vector3(-0.26 + i * 0.04, y0 + H + 0.001, 0.1), Vector3.ZERO, 8)
	var scr := _m(Color(1, 1, 1, 0.22), 0.2); scr.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for i in 10: k.box(scr, Vector3(rng.randf_range(0.03, 0.12), 0.001, 0.0005), Vector3(rng.randf_range(-0.25, 0.25), y0 + rng.randf_range(0.05, 0.3), D / 2 + 0.0035), Vector3(0, 0, rng.randf_range(-0.6, 0.6)))
	# ---------- подстилка: бумага, стружка, плоские клочки ваты ----------
	k.box(_m(Color(0.93, 0.92, 0.88), 0.95), Vector3(W - 0.012, 0.006, D - 0.012), Vector3(0, y0 + 0.004, 0))
	var shav := [_m(Color(0.86, 0.72, 0.5), 0.9), _m(Color(0.78, 0.63, 0.42), 0.9), _m(Color(0.92, 0.82, 0.62), 0.9)]
	for i in 260:
		var p := Vector3(rng.randf_range(-0.28, 0.28), y0 + 0.008 + rng.randf() * 0.01, rng.randf_range(-0.15, 0.15))
		if p.x > 0.1 and p.z > 0.0: continue
		if absf(p.x) < 0.12 and p.z < -0.01: continue
		k.box(shav[i % 3], Vector3(rng.randf_range(0.006, 0.016), 0.0015, rng.randf_range(0.002, 0.005)), p, Vector3(rng.randf_range(-0.6, 0.6), rng.randf() * TAU, rng.randf_range(-0.6, 0.6)))
	var cotton := _m(Color(0.97, 0.97, 0.95), 1.0)
	for tuft in [Vector3(-0.05, 0, 0.09), Vector3(0.06, 0, -0.12), Vector3(-0.17, 0, -0.13)]:
		for j in 22: k.sphere(cotton, rng.randf_range(0.005, 0.011), Vector3(tuft.x + rng.randf_range(-0.035, 0.035), y0 + 0.008 + rng.randf() * 0.008, tuft.z + rng.randf_range(-0.025, 0.025)), Vector3(1.5, 0.35, 1.3), 10)
	# ---------- домик из пористого материала с арочным входом ----------
	var foam := _foam(); var hz := -0.085
	k.box(foam, Vector3(0.22, 0.012, 0.14), Vector3(0, y0 + 0.103, hz))
	k.box(foam, Vector3(0.22, 0.1, 0.012), Vector3(0, y0 + 0.05, hz - 0.064))
	for sx in [-1, 1]: k.box(foam, Vector3(0.012, 0.1, 0.13), Vector3(sx * 0.104, y0 + 0.05, hz))
	for sx in [-1, 1]: k.box(foam, Vector3(0.05, 0.1, 0.012), Vector3(sx * 0.085, y0 + 0.05, hz + 0.064))
	for i in 9:
		var top := 0.055 + sin(float(i) / 8.0 * PI) * 0.03
		k.box(foam, Vector3(0.0135, 0.1 - top, 0.012), Vector3(-0.06 + i * 0.015, y0 + top + (0.1 - top) / 2.0, hz + 0.064))
	# ---------- подставка колеса ----------
	var purple := _m(Color(0.45, 0.22, 0.78), 0.25); var purple_d := _m(Color(0.36, 0.17, 0.62), 0.3)
	k.box(purple_d, Vector3(0.012, 0.11, 0.03), Vector3(-0.22, y0 + 0.055, -0.08))
	k.box(purple_d, Vector3(0.07, 0.008, 0.06), Vector3(-0.22, y0 + 0.008, -0.08))
	k.build(self)
	wheel = Node3D.new(); wheel.position = Vector3(-0.22, y0 + 0.105, -0.045); add_child(wheel)
	var kw := Kit.new()
	kw.cyl(purple, 0.092, 0.092, 0.004, Vector3(0, 0, -0.032), Vector3(PI / 2, 0, 0), 40)
	for i in 40:
		var a := float(i) / 40.0 * TAU
		kw.box(purple, Vector3(0.016, 0.004, 0.064), Vector3(cos(a) * 0.092, sin(a) * 0.092, 0), Vector3(0, 0, a + PI / 2))
	for i in 24:
		var a := float(i) / 24.0 * TAU
		kw.box(purple_d, Vector3(0.003, 0.003, 0.06), Vector3(cos(a) * 0.088, sin(a) * 0.088, 0.0))
	kw.cyl(purple_d, 0.012, 0.012, 0.02, Vector3(0, 0, -0.04), Vector3(PI / 2, 0, 0), 16)
	kw.build(wheel)
	# ---------- еда: одна половинка варёного яйца, гранулы, семечки; мисочка с водой ----------
	var kf := Kit.new()
	kf.sphere(_m(Color(0.98, 0.97, 0.93), 0.35), 0.028, Vector3(0, 0.004, 0), Vector3(1.0, 0.55, 1.3), 24)
	kf.sphere(_m(Color(1.0, 0.78, 0.18), 0.6), 0.014, Vector3(0, 0.017, 0.004), Vector3(1.0, 0.45, 1.1), 18)
	for i in 26:
		var c: Color = [Color(0.55, 0.38, 0.2), Color(0.7, 0.55, 0.25), Color(0.35, 0.5, 0.25), Color(0.85, 0.5, 0.2)][i % 4]
		kf.cyl(_m(c, 0.9), 0.0035, 0.0035, 0.008, Vector3(rng.randf_range(0.045, 0.13), -0.004, rng.randf_range(-0.05, 0.05)), Vector3(PI / 2, rng.randf() * TAU, 0), 6)
	for i in 10: kf.sphere(_m(Color(0.08, 0.08, 0.09), 0.5), 0.004, Vector3(rng.randf_range(0.05, 0.13), -0.004, rng.randf_range(-0.05, 0.05)), Vector3(0.6, 0.4, 1.4), 8)
	food_mi = kf.build(self); food_mi.position = Vector3(0.14, y0 + 0.014, 0.07)
	var kb := Kit.new()
	kb.cyl(_m(Color(0.9, 0.9, 0.92), 0.2), 0.032, 0.026, 0.016, Vector3.ZERO, Vector3.ZERO, 24)
	var water := _m(Color(0.55, 0.75, 0.9, 0.6), 0.02); water.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	kb.cyl(water, 0.028, 0.028, 0.002, Vector3(0, 0.006, 0), Vector3.ZERO, 24)
	var bowl := kb.build(self); bowl.position = Vector3(-0.2, y0 + 0.012, 0.1)
	# ---------- Свинёнок (джунгарский хомячок) ----------
	body = Node3D.new(); add_child(body)
	var kh := Kit.new()
	var fur := _fur(Color(0.52, 0.45, 0.37)); var belly := _fur(Color(0.95, 0.93, 0.89)); var stripe := _fur(Color(0.27, 0.22, 0.18))
	var pink := _m(Color(0.93, 0.66, 0.66), 0.6); var eye := _m(Color(0.01, 0.01, 0.01), 0.05)
	kh.sphere(fur, 0.036, Vector3(0, 0.032, -0.006), Vector3(1.0, 0.85, 1.3), 28)
	kh.sphere(fur, 0.03, Vector3(0, 0.028, -0.03), Vector3(1.05, 0.85, 0.9), 24)
	kh.sphere(belly, 0.031, Vector3(0, 0.02, 0.0), Vector3(1.05, 0.62, 1.25), 24)
	kh.sphere(stripe, 0.012, Vector3(0, 0.061, -0.008), Vector3(0.35, 0.25, 3.2), 16)   # тёмная полоса по спине (джунгарик)
	kh.sphere(fur, 0.024, Vector3(0, 0.037, 0.04), Vector3(1.0, 0.95, 1.05), 24)
	for sx in [-1.0, 1.0]:
		kh.sphere(belly, 0.015, Vector3(sx * 0.017, 0.029, 0.049), Vector3(1, 0.9, 0.95), 16)
		kh.cyl(_fur(Color(0.42, 0.36, 0.3)), 0.0085, 0.0085, 0.003, Vector3(sx * 0.013, 0.058, 0.036), Vector3(-0.3, 0, sx * 0.4), 16)
		kh.cyl(pink, 0.006, 0.006, 0.0032, Vector3(sx * 0.013, 0.058, 0.0375), Vector3(-0.3, 0, sx * 0.4), 16)
		kh.sphere(eye, 0.0055, Vector3(sx * 0.0135, 0.044, 0.058), Vector3.ONE, 12)
		kh.sphere(_m(Color(1, 1, 1), 0.1), 0.0013, Vector3(sx * 0.0125, 0.0465, 0.0625), Vector3.ONE, 6)
		for j in 3: kh.cyl(_m(Color(0.85, 0.85, 0.85), 0.5), 0.0003, 0.0003, 0.028, Vector3(sx * 0.016, 0.032 + j * 0.003, 0.062), Vector3(0, 0, sx * (1.35 + j * 0.15)), 4)
		for zz in [0.035, -0.03]: kh.sphere(pink, 0.0055, Vector3(sx * 0.02, 0.004, zz), Vector3(1.2, 0.5, 1.5), 10)
	kh.sphere(pink, 0.0035, Vector3(0, 0.034, 0.064), Vector3.ONE, 8)
	kh.sphere(pink, 0.004, Vector3(0, 0.025, -0.06), Vector3(1, 0.8, 1.4), 8)
	for i in 50:
		var a := rng.randf() * TAU; var b := rng.randf_range(0.2, 1.2)
		kh.sphere(fur, rng.randf_range(0.004, 0.007), Vector3(cos(a) * sin(b) * 0.036, 0.032 + cos(b) * 0.03, sin(a) * sin(b) * 0.046 - 0.006), Vector3.ONE, 8)
	kh.build(body)
	body.position = Vector3(0.0, y0 + 0.012, -0.06); body.scale = Vector3.ONE * 1.5
	# ---------- табличка с именем и свет ----------
	var plate := Label3D.new(); plate.text = "СВИНЁНОК"; plate.font_size = 48; plate.pixel_size = 0.0007
	plate.modulate = Color(0.15, 0.12, 0.1); plate.outline_size = 0; plate.position = Vector3(0.19, y0 + 0.05, D / 2 + 0.005); add_child(plate)
	var pb := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(0.1, 0.03, 0.002); bm.material = _m(Color(0.95, 0.88, 0.62), 0.35, 0.6); pb.mesh = bm; pb.position = plate.position - Vector3(0, 0, 0.002); add_child(pb)
	var lamp := OmniLight3D.new(); lamp.position = Vector3(0.0, 2.4, 0.9); lamp.light_color = Color(1.0, 0.92, 0.8); lamp.light_energy = 1.1; lamp.omni_range = 4.5; lamp.shadow_enabled = true; add_child(lamp)
	var spot := OmniLight3D.new(); spot.position = Vector3(0.05, 1.4, 0.3); spot.light_energy = 0.35; spot.omni_range = 1.0; add_child(spot)
	G.hour_passed.connect(_on_hour)

# ---------- насекомые ----------
func _moth() -> Node3D:
	var n := Node3D.new(); var k := Kit.new()
	var b := _m(Color(0.55, 0.48, 0.38), 0.9)
	k.sphere(b, 0.004, Vector3.ZERO, Vector3(0.8, 0.8, 2.6), 8); k.sphere(b, 0.003, Vector3(0, 0.001, 0.01), Vector3.ONE, 6)
	k.build(n)
	for sx in [-1.0, 1.0]:
		var wn := Node3D.new(); wn.name = "w%d" % int(sx); n.add_child(wn)
		var kw := Kit.new(); var wm := _m(Color(0.72, 0.66, 0.55, 0.9), 0.95); wm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; wm.cull_mode = BaseMaterial3D.CULL_DISABLED
		kw.box(wm, Vector3(0.014, 0.0005, 0.012), Vector3(sx * 0.008, 0, -0.001)); kw.build(wn)
	return n

func _mantis() -> Node3D:
	var n := Node3D.new(); var k := Kit.new()
	var g := _m(Color(0.42, 0.66, 0.22), 0.55); var gd := _m(Color(0.32, 0.52, 0.16), 0.6)
	k.sphere(g, 0.005, Vector3(0, 0.012, -0.012), Vector3(1.0, 0.9, 4.2), 12)    # брюшко
	k.sphere(g, 0.0035, Vector3(0, 0.016, 0.02), Vector3(0.9, 0.9, 4.0), 10)      # переднегрудь
	k.sphere(gd, 0.005, Vector3(0, 0.024, 0.036), Vector3(1.4, 0.9, 0.8), 10)     # треугольная голова
	for sx in [-1.0, 1.0]:
		k.sphere(_m(Color(0.75, 0.8, 0.35), 0.3), 0.0022, Vector3(sx * 0.0055, 0.026, 0.036), Vector3.ONE, 6)   # глаза
		for zz in [-0.004, -0.016]:   # ходильные ножки (останутся несъеденными)
			k.cyl(gd, 0.0007, 0.0007, 0.024, Vector3(sx * 0.009, 0.006, zz), Vector3(0.4, 0, sx * 1.1), 4)
	k.build(n)
	for sx in [-1.0, 1.0]:   # хватательные передние лапы
		var leg := Node3D.new(); leg.name = "r%d" % int(sx); leg.position = Vector3(sx * 0.003, 0.016, 0.03); n.add_child(leg)
		var kl := Kit.new(); kl.cyl(gd, 0.0011, 0.0011, 0.016, Vector3(0, 0.006, 0.004), Vector3(-0.6, 0, 0), 5); kl.cyl(g, 0.0009, 0.0009, 0.012, Vector3(0, 0.012, 0.012), Vector3(0.9, 0, 0), 5); kl.build(leg)
	return n

## Ночью на свет залетает мотылёк — Свинёнок охотится
func spawn_moth() -> void:
	if prey: return
	prey = _moth(); prey_kind = "moth"; add_child(prey)
	prey.position = Vector3(rng.randf_range(-0.2, 0.2), Y0 + 0.28, rng.randf_range(-0.1, 0.1))
	state = "hunt"; _t = 40.0

## Редкое событие: в вольер попал богомол — почти равная битва
func spawn_mantis() -> void:
	if prey: return
	prey = _mantis(); prey_kind = "mantis"; add_child(prey)
	prey.position = Vector3(0.12, Y0 + 0.011, -0.02); prey.rotation.y = -PI / 2
	state = "fight"; _t = 50.0
	G.add_log("РМУ", "В вольер к Свинёнку пробрался богомол! Хомяк встал в стойку...", "warn")

func _hunt(dt: float) -> void:
	var t := Time.get_ticks_msec() * 0.001
	if prey_kind == "moth":
		for c in prey.get_children(): c.rotation.z = sin(t * 60.0) * 0.9 * (1.0 if c.name == "w1" else -1.0)   # машет крыльями
		var drift := Vector3(sin(t * 1.7) * 0.004, sin(t * 2.3) * 0.003 - 0.0012, cos(t * 1.3) * 0.004)
		prey.position = (prey.position + drift * dt * 60.0).clamp(Vector3(-0.28, Y0 + 0.02, -0.14), Vector3(0.28, Y0 + 0.31, 0.14))
		var to := Vector3(prey.position.x - body.position.x, 0, prey.position.z - body.position.z)
		body.rotation.y = lerp_angle(body.rotation.y, atan2(to.x, to.z), dt * 6.0)
		if to.length() > 0.03: body.position += to.normalized() * dt * 0.1
		body.rotation.x = -0.35 if prey.position.y < Y0 + 0.1 else -0.1   # встаёт на задние лапки, следит
		if prey.position.y < Y0 + 0.07 and to.length() < 0.045:   # прыжок — поймал!
			prey.queue_free(); prey = null; trophies.moth += 1; state = "eat"; _t = 20.0; body.rotation.x = 0.0
			satiety = minf(1.0, satiety + 0.05)
			G.add_log("РМУ", "Свинёнок подпрыгнул и поймал мотылька — хрум-хрум! (мотыльков за всё время: %d)" % trophies.moth, "good")
	elif prey_kind == "mantis":
		# кружат друг вокруг друга, выпады, богомол бьёт хватательными лапами
		var c := (body.position + prey.position) * 0.5
		var ang := t * 1.6
		body.position = Vector3(c.x + cos(ang) * 0.035, body.position.y, c.z + sin(ang) * 0.035)
		prey.position = Vector3(c.x - cos(ang) * 0.035, prey.position.y, c.z - sin(ang) * 0.035)
		body.look_at(prey.global_position, Vector3.UP, true); prey.look_at(body.global_position, Vector3.UP, true)
		for leg in prey.get_children(): leg.rotation.x = -0.8 + sin(t * 9.0) * 0.7   # удары
		body.rotation.x = sin(t * 7.0) * 0.25   # выпады хомяка
		if _t < 10.0:   # победа Свинёнка: съедает богомола, кроме ножек
			var p := prey.position
			prey.queue_free(); prey = null; trophies.mantis += 1; state = "eat"; _t = 30.0; body.rotation.x = 0.0
			var kl := Kit.new(); var gd := _m(Color(0.32, 0.52, 0.16), 0.6)
			for i in 6: kl.cyl(gd, 0.0007, 0.0007, rng.randf_range(0.012, 0.024), Vector3(p.x + rng.randf_range(-0.02, 0.02), Y0 + 0.012, p.z + rng.randf_range(-0.02, 0.02)), Vector3(PI / 2, rng.randf() * TAU, 0), 4)
			var lo := kl.build(self); leftovers.append(lo)
			satiety = 1.0
			G.add_log("РМУ", "Почти равная битва! Богомол отбивался хватательными лапами, но Свинёнок победил и съел его — остались только ножки.", "good")

func _process(dt: float) -> void:
	_t -= dt
	if prey:
		_hunt(dt)
		if prey and _t <= 0.0 and prey_kind == "moth": prey.queue_free(); prey = null; state = "sniff"   # улетел
		return
	var h: float = G.hour_f()
	var active := (h >= 18.0 or h < 6.0) and satiety > 0.15
	if _t <= 0.0:
		_t = randf_range(4.0, 12.0)
		if satiety < 0.45 and food_mi.visible: state = "eat"; target = food_mi.position + Vector3(-0.045, 0, 0)
		elif not active: state = "sleep"; target = Vector3(0.0, body.position.y, -0.085)
		else:
			var r := randf()
			state = "wheel" if r < 0.45 else ("sniff" if r < 0.85 else "eat")
			target = (wheel.position + Vector3(0, -0.09, 0)) if state == "wheel" else Vector3(randf_range(-0.25, 0.25), body.position.y, randf_range(-0.12, 0.13))
			if state == "eat": target = food_mi.position + Vector3(-0.045, 0, 0)
	var d := Vector3(target.x - body.position.x, 0, target.z - body.position.z)
	if d.length() > 0.01:
		body.position += d.normalized() * minf(d.length(), dt * 0.12)
		body.rotation.y = lerp_angle(body.rotation.y, atan2(d.x, d.z), dt * 8.0)
		body.position.y = Y0 + 0.011 + absf(sin(Time.get_ticks_msec() * 0.03)) * 0.004
	else:
		match state:
			"wheel": wheel.rotate_z(dt * 9.0); body.position.y = Y0 + 0.011 + absf(sin(Time.get_ticks_msec() * 0.05)) * 0.006
			"eat":
				body.rotation.x = sin(Time.get_ticks_msec() * 0.02) * 0.08
				satiety = minf(1.0, satiety + dt * 0.01)
			"sleep": body.scale = Vector3.ONE * 1.5 * (1.0 + sin(Time.get_ticks_msec() * 0.004) * 0.03)
			_: body.rotation.y += sin(Time.get_ticks_msec() * 0.01) * dt * 2.0

func _on_hour(d: Dictionary) -> void:
	satiety = maxf(0.0, satiety - 0.035)
	if d.hour in [8, 19]: _feed()
	if satiety < 0.2: G.add_log("РМУ", "Свинёнок голодный — некому покормить!", "warn")
	var night: bool = d.hour >= 20 or d.hour < 5
	if night and randf() < 0.25: spawn_moth()
	if night and randf() < 0.015: spawn_mantis()
	if randf() < 0.03:
		var o := G.staff.on_duty("Старший механик")
		if o.get("name", "") == keeper: G.add_log(G.staff.short(o), "«Опять эта кошка у РМУ крутится! Брысь! ...Крышку проверил — Свинёнок в безопасности.»", "info")
		else: G.add_log("РМУ", "У РМУ замечена кошка — механики проверили крышку вольера Свинёнка.", "info")

func _feed() -> void:
	var p := G.staff.on_duty("Старший механик")
	var own: bool = p.get("name", "") == keeper
	if p.is_empty(): return
	var w := Warehouse.Worker.new(p, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1)); get_parent().add_child(w)
	w.global_position = global_position + Vector3(-3.0, 0, 1.5)
	await w.walk_to(w.position + Vector3(2.4, 0, -1.0))
	w.look_at(global_position, Vector3.UP)
	await w.work(90.0)
	for lo in leftovers: if is_instance_valid(lo): lo.queue_free()   # убрал ножки богомола
	if not leftovers.is_empty() and own: G.add_log(G.staff.short(p), "«Опять богомола слопал, разбойник? Ножки только оставил...»", "info")
	leftovers.clear()
	food_mi.visible = true; satiety = maxf(satiety, 0.7); state = "eat"; target = food_mi.position + Vector3(-0.045, 0, 0); _t = 15.0
	last_fed = "%s, %s" % [G.format_time(), G.staff.short(p)]
	if own: G.add_log(G.staff.short(p), ["«Ну что, Свинёнок, проголодался? Держи яичко.»", "«Кушай, кушай, мой хороший.»", "«Поменял тебе водичку, не балуйся.»",
		"«Помнишь, малыш, как я тебя от кошки отбил? Совсем крохой был...»", "«Вон какой вырос, а был — с напёрсток.»"][randi() % 5], "good")
	else: G.add_log(G.staff.short(p), ["«Покормил вашего Свинёнка, Владимир Владимирович, как просили.»", "«Ладно уж, ешь, пушистый.»"][randi() % 2], "info")
	await get_tree().create_timer(30.0, false).timeout
	w.queue_free()

func status() -> String:
	var s := "сыт" if satiety > 0.6 else ("проголодался" if satiety > 0.25 else "голодный!")
	var a: String = {"sleep": "спит в домике", "wheel": "бегает в колесе", "eat": "грызёт корм", "sniff": "обнюхивает углы", "hunt": "охотится на мотылька", "fight": "сражается с богомолом!"}.get(state, "")
	return "Свинёнок (джунгарский хомячок Оппермана В.В.): %s, %s · мотыльков поймано: %d, богомолов побеждено: %d%s\n[i]%s[/i]" % [s, a, trophies.moth, trophies.mantis, (" · покормили: " + last_fed) if last_fed != "" else "", STORY]
