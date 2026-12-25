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
	var m := _m(c, 1.0); var t := _noise(0.35, 3)   # базовый цвет + текстура-множитель (до загрузки текстуры цвет верный)
	var g := Gradient.new(); g.set_color(0, Color(0.78, 0.78, 0.78)); g.set_color(1, Color(1.15, 1.15, 1.15)); t.color_ramp = g
	m.albedo_texture = t; m.uv1_scale = Vector3(6, 6, 6)
	var nt := _noise(0.9, 2); nt.as_normal_map = true; nt.bump_strength = 4.0   # ворс: микрорельеф шерсти
	m.normal_enabled = true; m.normal_texture = nt; m.normal_scale = 0.6
	m.rim_enabled = true; m.rim = 0.5; m.rim_tint = 0.6   # мягкий ореол по краю силуэта
	return m

func _foam() -> StandardMaterial3D:   # чёрный пористый материал домика
	var m := _m(Color(0.055, 0.055, 0.06), 1.0); var t := _noise(0.6, 2, true)
	var g := Gradient.new(); g.set_color(0, Color(0.3, 0.3, 0.3)); g.set_color(1, Color(1.4, 1.4, 1.4)); t.color_ramp = g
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
	var acr := ShaderMaterial.new(); acr.shader = load("res://shaders/acrylic.gdshader"); var acr_edge: ShaderMaterial = acr.duplicate(); acr_edge.set_shader_parameter("edge", 1.0)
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
	# ---------- подстилка, корм, яйцо, мисочка, домик, колесо: модели tools/town/ham_cage.py ----------
	k.build(self)
	var pur := _m(Color(0.23, 0.075, 0.46), 0.22); pur.backlight_enabled = true; pur.backlight = Color(0.20, 0.05, 0.42); pur.clearcoat_enabled = true; pur.clearcoat = 0.5; pur.clearcoat_roughness = 0.12
	var por := ShaderMaterial.new(); por.shader = load("res://shaders/porous.gdshader"); var L := {"plastic": pur, "foam": por}
	for q: Array in [["egg", 0.28, 0.45], ["yolk", 0.8, 0.3], ["glaze", 0.12, 0.5]]: var m := _m(Color.WHITE, q[1]); m.vertex_color_use_as_albedo = true; m.vertex_color_is_srgb = true; m.metallic_specular = q[2]; L[q[0]] = m
	for q: Array in [["dust", 0.95, 0.2, Vector3.ZERO], ["shaving", 0.72, 0.3, Vector3(0.42, 0.26, 0.12)], ["food", 0.5, 0.4, Vector3.ZERO]]: var m := ShaderMaterial.new(); m.shader = load("res://shaders/vcol.gdshader"); m.set_shader_parameter("rough", q[1]); m.set_shader_parameter("spec", q[2]); m.set_shader_parameter("through", q[3]); L[q[0]] = m      # тонкая стружка просвечивает
	L.egg.subsurf_scatter_enabled = true; L.egg.subsurf_scatter_strength = 0.35; var wa := ShaderMaterial.new(); wa.shader = load("res://shaders/acrylic.gdshader"); wa.set_shader_parameter("tint", Vector3(0.7, 0.85, 0.9)); L["water"] = wa
	var cage := (load(HamsterBody.DIR + "cage.glb") as PackedScene).instantiate(); add_child(cage); cage.position.y = y0; var wh := (load(HamsterBody.DIR + "wheel.glb") as PackedScene).instantiate(); add_child(wh); wh.position = Vector3(-0.22, y0, -0.045)
	for g: Node in [cage, wh]:
		for mi: MeshInstance3D in g.find_children("*", "MeshInstance3D", true, false):
			mi.set_meta("rt", false); mi.visibility_range_end = 14.0
			for i in mi.mesh.get_surface_count(): mi.set_surface_override_material(i, L[mi.mesh.surface_get_material(i).resource_name])
			if str(mi.name).begins_with("food"): food_mi = mi
			if str(mi.name).begins_with("stand"): mi.position = Vector3(0, 0, -0.048)
			if str(mi.name).begins_with("wheel"): wheel = mi; mi.position.y = 0.105
	for q: Array in [[Vector3(0, 0, -0.012), 0.058, 0.85], [Vector3(0, 0, 0.018), 0.048, 0.7]]:      # затенение подстилки под зверьком
		var dc := Decal.new(); dc.size = Vector3(q[1], 0.03, q[1] * 1.25); dc.texture_albedo = _blob(); dc.modulate = Color(0.05, 0.035, 0.02); dc.albedo_mix = q[2]; dc.cull_mask = 1; dc.position = q[0]; dc.upper_fade = 0.6; dc.lower_fade = 0.6; _shade.append(dc)
	_build_hamster()
	# ---------- табличка с именем и свет ----------
	var plate := Label3D.new(); plate.text = "СВИНЁНОК"; plate.font_size = 48; plate.pixel_size = 0.00028
	plate.modulate = Color(0.15, 0.12, 0.1); plate.outline_size = 0; plate.position = Vector3(W / 2 - 0.048, y0 + 0.013, D / 2 + 0.005); add_child(plate)
	var pb := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(0.075, 0.022, 0.002); bm.material = _m(Color(0.95, 0.88, 0.62), 0.35, 0.6); pb.mesh = bm; pb.position = plate.position - Vector3(0, 0, 0.002); add_child(pb)
	var lamp := OmniLight3D.new(); lamp.position = Vector3(0.0, 2.4, 0.9); lamp.light_color = Color(1.0, 0.92, 0.8); lamp.light_energy = 1.1; lamp.omni_range = 4.5; lamp.shadow_enabled = true; add_child(lamp)
	var spot := OmniLight3D.new(); spot.position = Vector3(0.05, 1.4, 0.3); spot.light_energy = 0.35; spot.omni_range = 1.0; add_child(spot)
	G.hour_passed.connect(_on_hour)

# ---------- Свинёнок: модель ----------
const WHEEL_W := 5.0             # колесо, рад/с: ≈ 0,44 м/с по ободу
const FLOOR := Y0 + 0.007       # верх подстилки
const WHEEL_Y := Y0 + 0.019     # дно колеса
var rig: HamsterBody            # тело со скелетом и шерстью
var _shade: Array = []          # мягкая тень под телом
var _pitch := 0.0               # насколько привстал: 0…1
var _px := Vector3.ZERO; var _yaw := 0.0; var _sm := 0.0; var _tn := 0.0
static func _blob() -> GradientTexture2D:
	var g := Gradient.new(); g.offsets = PackedFloat32Array([0.0, 0.35, 0.7, 1.0]); g.colors = PackedColorArray([Color(1, 1, 1, 0.95), Color(1, 1, 1, 0.62), Color(1, 1, 1, 0.16), Color(1, 1, 1, 0)]); var t := GradientTexture2D.new(); t.gradient = g; t.fill = GradientTexture2D.FILL_RADIAL; t.fill_from = Vector2(0.5, 0.5); t.fill_to = Vector2(1.0, 0.5); t.width = 128; t.height = 128; return t

func _build_hamster() -> void:
	body = Node3D.new(); add_child(body); rig = HamsterBody.new(); body.add_child(rig); rig.visible = true
	for d: Decal in _shade: body.add_child(d)
	body.position = Vector3(0.0, FLOOR, -0.082); _px = body.position

# ---------- насекомые ----------
func _moth() -> Node3D:
	var n := Node3D.new(); var k := Kit.new()
	var b := _fur(Color(0.55, 0.48, 0.38))
	k.chain(b, [Vector3(0, 0, -0.009), Vector3(0, 0, -0.003), Vector3(0, 0.0005, 0.004), Vector3(0, 0.001, 0.008)], [0.0012, 0.0026, 0.0028, 0.0022], 10)
	for sx in [-1.0, 1.0]:
		k.tube(_m(Color(0.4, 0.34, 0.26), 0.8), [Vector3(sx * 0.001, 0.0015, 0.009), Vector3(sx * 0.004, 0.004, 0.014), Vector3(sx * 0.007, 0.005, 0.018)], 0.00025, 3)
	k.build(n)
	for sx in [-1.0, 1.0]:
		var wn := Node3D.new(); wn.name = "w%d" % int(sx); wn.position = Vector3(sx * 0.002, 0.001, 0.002); n.add_child(wn)
		var kw := Kit.new(); var wm := _m(Color(0.72, 0.66, 0.55, 0.92), 0.95); wm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; wm.cull_mode = BaseMaterial3D.CULL_DISABLED
		kw.ellipsoid(wm, 0.008, Vector3(sx * 0.008, 0, -0.002), Vector3(1.0, 0.04, 0.75), Vector3(0, sx * 0.3, 0), 12)
		kw.ellipsoid(_m(Color(0.45, 0.38, 0.3, 0.9), 0.95), 0.0016, Vector3(sx * 0.009, 0.0004, 0.0), Vector3(1, 0.05, 1), Vector3.ZERO, 6)   # пятнышко
		kw.build(wn)
	return n

## Членистая ножка богомола: тазик → бедро (вверх к колену) → голень (вниз к опоре) → лапка
func _mleg(k: Kit, m: Material, pts: Array) -> void:
	k.chain(m, pts, [0.00105, 0.00085, 0.0006, 0.0004].slice(0, pts.size()), 8)

func _mantis() -> Node3D:
	var n := Node3D.new(); var k := Kit.new()
	var g := _m(Color(0.45, 0.68, 0.24), 0.5); var gd := _m(Color(0.34, 0.54, 0.17), 0.55); var gl := _m(Color(0.66, 0.82, 0.38), 0.45)
	var wing := _m(Color(0.5, 0.74, 0.3, 0.8), 0.3); wing.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; wing.cull_mode = BaseMaterial3D.CULL_DISABLED
	# брюшко — сужается к концу, с кольцами сегментов
	k.chain(g, [Vector3(0, 0.012, -0.002), Vector3(0, 0.0125, -0.012), Vector3(0, 0.013, -0.022), Vector3(0, 0.0135, -0.031), Vector3(0, 0.014, -0.038), Vector3(0, 0.0155, -0.043)], [0.0042, 0.0056, 0.006, 0.0052, 0.0036, 0.0018], 12)
	for sg in [[-0.008, 0.0051, 0.0124], [-0.016, 0.0058, 0.0128], [-0.024, 0.0059, 0.0132], [-0.032, 0.005, 0.0136]]:
		k.ellipsoid(gd, sg[1] + 0.00015, Vector3(0, sg[2], sg[0]), Vector3(1, 1, 0.1), Vector3.ZERO, 12)
	# сложенные крылья и надкрылья с жилками
	k.ellipsoid(wing, 0.0062, Vector3(0, 0.0178, -0.019), Vector3(1.0, 0.2, 4.0), Vector3(-0.03, 0, 0), 14)
	for sx in [-1.0, 1.0]: k.box(gd, Vector3(0.0004, 0.0004, 0.042), Vector3(sx * 0.0022, 0.019, -0.019), Vector3(-0.03, 0, 0))
	# грудь и длинная переднеспинка (приподнята — боевая стойка)
	k.chain(g, [Vector3(0, 0.012, -0.002), Vector3(0, 0.0125, 0.007)], [0.0042, 0.0033], 12)
	k.chain(gl, [Vector3(0, 0.0125, 0.007), Vector3(0, 0.016, 0.016), Vector3(0, 0.0205, 0.026)], [0.0027, 0.0021, 0.0025], 10)
	# треугольная голова, большие глаза с ложным зрачком, усики
	k.ellipsoid(g, 0.0042, Vector3(0, 0.0235, 0.0295), Vector3(1.55, 1.0, 0.75), Vector3(0.3, 0, 0), 14)
	k.ellipsoid(gd, 0.0018, Vector3(0, 0.0203, 0.0318), Vector3(1.2, 1.3, 0.8), Vector3.ZERO, 8)
	for sx in [-1.0, 1.0]:
		var e := Vector3(sx * 0.0058, 0.0256, 0.0295)
		k.ellipsoid(gl, 0.0024, e, Vector3(0.9, 1.1, 1.0), Vector3.ZERO, 10)
		k.ellipsoid(_m(Color(0.05, 0.08, 0.03), 0.3), 0.0007, e + Vector3(sx * 0.0012, 0.0002, 0.0017), Vector3.ONE, Vector3.ZERO, 6)
		k.tube(gd, [Vector3(sx * 0.0012, 0.027, 0.031), Vector3(sx * 0.004, 0.032, 0.04), Vector3(sx * 0.008, 0.036, 0.052), Vector3(sx * 0.012, 0.037, 0.063)], 0.00028, 3)
		# ходильные ноги — сплошные, с коленом выше спины
		_mleg(k, gd, [Vector3(sx * 0.003, 0.0115, 0.004), Vector3(sx * 0.014, 0.0185, 0.008), Vector3(sx * 0.021, 0.0006, 0.014), Vector3(sx * 0.023, 0.0004, 0.018)])
		_mleg(k, gd, [Vector3(sx * 0.003, 0.0115, -0.001), Vector3(sx * 0.015, 0.019, -0.012), Vector3(sx * 0.024, 0.0006, -0.026), Vector3(sx * 0.025, 0.0004, -0.031)])
	k.build(n)
	# хватательные передние ноги — на шарнирах, тазик → бедро с шипами → сложенная голень
	for sx in [-1.0, 1.0]:
		var leg := Node3D.new(); leg.name = "r%d" % int(sx); leg.position = Vector3(sx * 0.0022, 0.019, 0.022); n.add_child(leg)
		var kl := Kit.new()
		kl.chain(gl, [Vector3.ZERO, Vector3(sx * 0.0012, -0.006, 0.006)], [0.0016, 0.0015], 8)
		kl.chain(g, [Vector3(sx * 0.0012, -0.006, 0.006), Vector3(sx * 0.0014, -0.001, 0.0095), Vector3(sx * 0.0014, 0.004, 0.012)], [0.0014, 0.0019, 0.0012], 8)
		kl.chain(gd, [Vector3(sx * 0.0014, 0.004, 0.012), Vector3(sx * 0.0013, -0.003, 0.0102), Vector3(sx * 0.0012, -0.005, 0.013)], [0.0009, 0.0007, 0.0003], 8)
		for j in 4: kl.cyl(_m(Color(0.25, 0.3, 0.12), 0.5), 0.0, 0.0003, 0.0016, Vector3(sx * 0.0014, -0.004 + j * 0.002, 0.0078 + j * 0.0011) + Vector3(0, -0.0008, -0.0008), Vector3(PI * 0.8, 0, 0), 4)
		kl.build(leg)
	return n

## Остатки богомола — несъеденные членистые ножки на подстилке
func _leg_remains(p: Vector3) -> MeshInstance3D:
	var k := Kit.new(); var gd := _m(Color(0.34, 0.54, 0.17), 0.55)
	for i in 4:
		var bs := Basis(Vector3.UP, rng.randf() * TAU); var o := Vector3(p.x + rng.randf_range(-0.02, 0.02), FLOOR, p.z + rng.randf_range(-0.02, 0.02))
		var pts := [Vector3(0, 0.0009, 0), Vector3(0.011, 0.0016, 0.003), Vector3(0.019, 0.0009, -0.004), Vector3(0.0215, 0.0006, -0.007)]
		_mleg(k, gd, pts.map(func(v): return o + bs * v))
	return k.build(self)

## Ночью на свет залетает мотылёк — Свинёнок охотится
func spawn_moth() -> void:
	if prey: return
	prey = _moth(); prey_kind = "moth"; add_child(prey)
	prey.position = Vector3(rng.randf_range(-0.2, 0.2), Y0 + 0.28, rng.randf_range(-0.1, 0.1))
	state = "hunt"; _t = 40.0; path.clear()

## Редкое событие: в вольер попал богомол — почти равная битва
func spawn_mantis() -> void:
	if prey and prey_kind == "mantis": return
	if prey: prey.queue_free(); prey = null   # мотылёк улетает — не до него
	prey = _mantis(); prey_kind = "mantis"; add_child(prey)
	fight_c = Vector3(-0.01, 0, 0.085)
	prey.position = Vector3(fight_c.x + 0.04, FLOOR, fight_c.z); prey.rotation.y = -PI / 2
	path.clear(); path = _plan(body.position, Vector3(fight_c.x - 0.045, 0, fight_c.z))
	state = "fight"; _t = 50.0
	G.add_log("РМУ", "В вольер к Свинёнку пробрался богомол! Хомяк встал в стойку...", "warn")
var fight_c := Vector3.ZERO

# ---------- навигация: стенки вольера, домик, колесо, мисочка, яйцо — сквозь предметы не проходит ----------
const HOUSE := Rect2(-0.11, -0.155, 0.22, 0.14)        # (x, z) внешний контур домика
const WHEEL_BOX := Rect2(-0.315, -0.112, 0.19, 0.1)    # колесо с подставкой
const DOOR_OUT := Vector3(0, 0, 0.032); const DOOR_IN := Vector3(0, 0, -0.082)
## точка бега в колесе — ближе к открытой стороне: тело ≈ 9 см длиннее глубины колеса (6,4 см), и при развороте на месте
## (вход носом в колесо, выход) голова или круп не проходят сквозь заднюю стенку (центр тела в 4,3 см от неё)
const WHEEL_OUT := Vector3(-0.22, 0, 0.036); const WHEEL_IN := Vector3(-0.22, 0, -0.033)
const BOWL := Vector3(-0.2, 0, 0.1); const EGG := Vector3(0.14, 0, 0.07)
const EAT_P := Vector3(0.068, 0, 0.07)
var path: Array = []     # [{p, free}] — free: проход через арку/в колесо без расталкивания
var _stuck := 0.0

func _zone(p: Vector3) -> String:
	if absf(p.x) < 0.098 and p.z < -0.027 and p.z > -0.143: return "house"
	if p.x > -0.31 and p.x < -0.13 and p.z < -0.013 and p.z > -0.077: return "wheel"
	return "open"

func _plan(from: Vector3, to: Vector3) -> Array:
	var zf := _zone(from); var zt := _zone(to); var res := []
	if zf == zt: return [{"p": to, "free": zf != "open"}]
	if zf == "house": res += [{"p": DOOR_IN, "free": true}, {"p": DOOR_OUT, "free": true}]
	elif zf == "wheel": res += [{"p": WHEEL_IN, "free": true}, {"p": WHEEL_OUT, "free": true}]
	if zt == "house": res += [{"p": DOOR_OUT, "free": false}, {"p": DOOR_IN, "free": true}, {"p": to, "free": true}]
	elif zt == "wheel": res += [{"p": WHEEL_OUT, "free": false}, {"p": WHEEL_IN, "free": true}]
	else: res.append({"p": to, "free": false})
	return res

func _go(st: String, dest: Vector3) -> void:
	state = st; path = _plan(body.position, dest); _stuck = 0.0

## Тело — два круга (голова и круп); каждый выталкивается из стенок и предметов
func _resolve(p: Vector3, fwd: Vector3) -> Vector3:
	var zone := _zone(p)
	for it in 3:
		for off in [0.021, -0.013]:
			var r := 0.018
			var c: Vector3 = p + fwd * float(off)
			var push := Vector3.ZERO
			if zone == "house":
				push = Vector3(clampf(c.x, -0.092 + r, 0.092 - r), 0, clampf(c.z, -0.137 + r, -0.027 - r * 0.3)) - Vector3(c.x, 0, c.z)
			else:
				push = Vector3(clampf(c.x, -0.307 + r, 0.307 - r), 0, clampf(c.z, -0.167 + r, 0.167 - r)) - Vector3(c.x, 0, c.z)
				for rc in [HOUSE, WHEEL_BOX]: push += _rect_push(c + push, r, rc)
				for ob in [[BOWL, 0.034], [EGG, 0.029]]:
					var oc: Vector3 = ob[0]; var d := Vector3(c.x + push.x - oc.x, 0, c.z + push.z - oc.z); var L := d.length(); var need: float = float(ob[1]) + r
					if L < need: push += (d / maxf(L, 0.0001)) * (need - L)
			p += push
	return p

func _rect_push(c: Vector3, r: float, rc: Rect2) -> Vector3:
	var q := Vector2(clampf(c.x, rc.position.x, rc.end.x), clampf(c.z, rc.position.y, rc.end.y))
	var d := Vector2(c.x, c.z) - q; var L := d.length()
	if L > 0.0001:
		return Vector3(d.x, 0, d.y) / L * maxf(0.0, r - L)
	# центр внутри — к ближайшей кромке
	var opts := [Vector2(rc.position.x - r - c.x, 0), Vector2(rc.end.x + r - c.x, 0), Vector2(0, rc.position.y - r - c.z), Vector2(0, rc.end.y + r - c.z)]
	opts.sort_custom(func(a, b): return a.length() < b.length())
	return Vector3(opts[0].x, 0, opts[0].y)

func _rand_open() -> Vector3:
	for i in 20:
		var p := Vector3(rng.randf_range(-0.27, 0.27), 0, rng.randf_range(-0.13, 0.13))
		if _zone(p) == "open" and _resolve(p, Vector3.FORWARD).distance_to(p) < 0.001: return p
	return DOOR_OUT

func _fwd() -> Vector3: return Vector3(sin(body.rotation.y), 0, cos(body.rotation.y))

## Шаг по маршруту: сначала разворот, затем движение; в открытой части — с выталкиванием из препятствий
func _step(dt: float, spd := 0.075) -> bool:
	var wp: Dictionary = path[0]; var p: Vector3 = wp.p
	var d := Vector3(p.x - body.position.x, 0, p.z - body.position.z); var L := d.length()
	if L < 0.003:
		path.pop_front(); return not path.is_empty()
	var dir := d / L
	body.rotation.y = lerp_angle(body.rotation.y, atan2(dir.x, dir.z), minf(1.0, dt * 9.0))
	var fwd := _fwd()
	var mv := minf(L, dt * spd) * clampf(fwd.dot(dir) * 1.4 - 0.4, 0.0, 1.0)
	var np := body.position + dir * mv
	if not wp.free: np = _resolve(np, fwd)
	if mv > 0.0 and (np - body.position).length() < mv * 0.25:
		_stuck += dt
		if _stuck > 1.5:   # упёрся — обходит спереди
			_stuck = 0.0; path.push_front({"p": Vector3(body.position.x, 0, 0.06), "free": false})
	else: _stuck = 0.0
	body.position.x = np.x; body.position.z = np.z
	return true

func _hunt(dt: float) -> bool:
	var t := Time.get_ticks_msec() * 0.001
	if prey_kind == "moth":
		for c in prey.get_children():
			if str(c.name).begins_with("w"): c.rotation.z = sin(t * 60.0) * 0.9 * (1.0 if c.name == "w1" else -1.0)   # машет крыльями
		var drift := Vector3(sin(t * 1.7) * 0.004, sin(t * 2.3) * 0.003 - 0.0012, cos(t * 1.3) * 0.004)
		prey.position = (prey.position + drift * dt * 60.0).clamp(Vector3(-0.28, Y0 + 0.02, -0.14), Vector3(0.28, Y0 + 0.31, 0.14))
		prey.rotation.y = atan2(drift.x, drift.z)
		if _zone(body.position) != "open" and path.is_empty(): path = _plan(body.position, Vector3(body.position.x, 0, 0.06))
		if not path.is_empty(): return _step(dt, 0.1)
		var to := Vector3(prey.position.x - body.position.x, 0, prey.position.z - body.position.z)
		body.rotation.y = lerp_angle(body.rotation.y, atan2(to.x, to.z), dt * 6.0)
		var moving := false
		if to.length() > 0.035:
			var np := _resolve(body.position + to.normalized() * dt * 0.1, _fwd())
			moving = np.distance_to(body.position) > dt * 0.02
			body.position.x = np.x; body.position.z = np.z
		_pitch = 0.95 if prey.position.y < Y0 + 0.14 else 0.35; rig.free_look = false; rig.look = Vector2(clampf(wrapf(atan2(to.x, to.z) - body.rotation.y, -PI, PI), -0.7, 0.7), clampf((prey.position.y - body.position.y - 0.03) * 4.0, -0.2, 0.6))   # встаёт на задние лапки, следит
		if prey.position.y < Y0 + 0.07 and to.length() < 0.05:   # прыжок — поймал!
			prey.queue_free(); prey = null; trophies.moth += 1; state = "eat"; _t = 20.0
			satiety = minf(1.0, satiety + 0.05)
			G.add_log("РМУ", "Свинёнок подпрыгнул и поймал мотылька — хрум-хрум! (мотыльков за всё время: %d)" % trophies.moth, "good")
		return moving
	# богомол: сначала хомяк выходит к нему, богомол в угрожающей позе
	for leg in prey.get_children():
		if str(leg.name).begins_with("r"): leg.rotation.x = -0.9 + sin(t * 3.0) * 0.15
	if not path.is_empty():
		return _step(dt, 0.1)
	# кружат друг вокруг друга, выпады, богомол бьёт хватательными лапами
	var ang := t * 1.2 + PI
	var lunge := absf(sin(t * 3.1)) * 0.008
	var np2 := fight_c + Vector3(cos(ang), 0, sin(ang)) * (0.045 - lunge)
	np2 = _resolve(np2, _fwd())
	body.position.x = np2.x; body.position.z = np2.z
	prey.position = Vector3(fight_c.x - cos(ang) * 0.037, FLOOR, fight_c.z - sin(ang) * 0.037)
	var to2 := prey.position - body.position
	body.rotation.y = atan2(to2.x, to2.z); prey.rotation.y = atan2(-to2.x, -to2.z)
	for leg in prey.get_children():
		if str(leg.name).begins_with("r"): leg.rotation.x = -0.8 + sin(t * 9.0) * 0.7   # удары
	prey.rotation.z = sin(t * 4.0) * 0.08
	_pitch = absf(sin(t * 7.0)) * 0.55   # выпады хомяка
	if _t < 10.0:   # победа Свинёнка: съедает богомола, кроме ножек
		var p := prey.position
		prey.queue_free(); prey = null; trophies.mantis += 1; state = "eat"; _t = 30.0
		leftovers.append(_leg_remains(p))
		satiety = 1.0
		G.add_log("РМУ", "Почти равная битва! Богомол отбивался хватательными лапами, но Свинёнок победил и съел его — остались только ножки.", "good")
	return true

## Отладка: фиксированная поза для крупного плана («eat» — сидит у яйца с едой в лапках, «stride» — шаг сбоку)
var debug_hold := ""
func debug_pose(kind: String) -> void:
	debug_hold = kind; path.clear(); if prey: prey.queue_free(); prey = null
	if kind == "eat": state = "eat"; body.position = Vector3(EAT_P.x, FLOOR, EAT_P.z); body.rotation.y = atan2(EGG.x - EAT_P.x, EGG.z - EAT_P.z)
	elif kind.begins_with("wheel"):   # «wheel_in» — вошёл в колесо носом к задней стенке (момент разворота), «wheel_run» — бежит
		state = "wheel"; body.position = Vector3(WHEEL_IN.x, WHEEL_Y, WHEEL_IN.z); body.rotation.y = PI if kind == "wheel_in" else -PI / 2
	elif kind == "sleep": state = "sleep"; body.position = Vector3(DOOR_IN.x, FLOOR, DOOR_IN.z); body.rotation.y = 0.4
	else: state = "sniff"; body.position = Vector3(-0.03, FLOOR, 0.075); body.rotation.y = 0.75 if kind == "front" else -PI / 2

func _process(dt: float) -> void:
	_t -= dt
	if debug_hold == "eat": _t = 99.0; _animate(dt, false); return
	if debug_hold.begins_with("wheel"): _t = 99.0; _animate(dt, false); return
	if debug_hold != "": rig.speed = 0.08 if debug_hold == "stride" else 0.0; rig.eat = 0.0; rig.rear = 1.0 if debug_hold == "rear" else 0.0; rig.sleep = 1.0 if debug_hold == "sleep" else 0.0; return
	var moving := false
	if prey:
		moving = _hunt(dt)
		if prey and _t <= 0.0 and prey_kind == "moth": prey.queue_free(); prey = null; state = "sniff"   # улетел
	else:
		moving = _behave(dt)
	_animate(dt, moving)

func _behave(dt: float) -> bool:
	var h: float = G.hour_f()
	var active := (h >= 18.0 or h < 6.0) and satiety > 0.15
	if _t <= 0.0 and path.is_empty():
		_t = randf_range(5.0, 14.0)
		if satiety < 0.45 and food_mi.visible: _go("eat", EAT_P)
		elif not active: _go("sleep", DOOR_IN)
		else:
			var r := randf()
			if r < 0.4: _go("wheel", WHEEL_IN)
			elif r < 0.85: _go("sniff", _rand_open())
			else: _go("eat", EAT_P)
	if not path.is_empty(): return _step(dt)
	match state:
		"wheel": wheel.rotate_z(dt * WHEEL_W); body.rotation.y = lerp_angle(body.rotation.y, -PI / 2, dt * 10.0)
		"eat":
			if body.position.distance_to(Vector3(EAT_P.x, body.position.y, EAT_P.z)) < 0.01:
				body.rotation.y = lerp_angle(body.rotation.y, atan2(EGG.x - body.position.x, EGG.z - body.position.z), dt * 6.0)
				satiety = minf(1.0, satiety + dt * 0.01)
		"sniff": body.rotation.y += sin(Time.get_ticks_msec() * 0.004) * dt * 1.5
	return false

## Управление телом: скорость и поворот — по настоящему перемещению, позы — по занятию; сами движения считает HamsterBody
func _animate(dt: float, moving: bool) -> void:
	var in_wheel := _zone(body.position) == "wheel"; var running := in_wheel and state == "wheel" and path.is_empty() and not prey
	var v := Vector3(body.position.x - _px.x, 0, body.position.z - _px.z) / maxf(dt, 0.001); var w := wrapf(body.rotation.y - _yaw, -PI, PI) / maxf(dt, 0.001); _px = body.position; _yaw = body.rotation.y
	_sm = lerpf(_sm, WHEEL_W * 0.088 if running else minf(v.length(), 0.5), 1.0 - exp(-dt * 10.0)); _tn = lerpf(_tn, clampf(w, -6.0, 6.0), 1.0 - exp(-dt * 10.0)); rig.speed = _sm; rig.turn = _tn
	var eating := state == "eat" and path.is_empty() and not prey and body.position.distance_to(Vector3(EAT_P.x, body.position.y, EAT_P.z)) < 0.01; var zz := state == "sleep" and path.is_empty() and not prey
	if not prey: rig.free_look = true; _pitch = 0.0
	if state == "sniff" and not moving and not prey and debug_hold == "": _pitch = 0.9 if fposmod(Time.get_ticks_msec() * 0.001, 11.0) < 2.6 else 0.0      # изредка встаёт столбиком и нюхает воздух
	rig.eat = move_toward(rig.eat, 1.0 if eating else 0.0, dt * 2.2); rig.rear = move_toward(rig.rear, 0.0 if eating else _pitch, dt * 3.0); rig.sleep = move_toward(rig.sleep, 1.0 if zz else 0.0, dt * 0.7); rig.alert = lerpf(rig.alert, 0.95 if prey else (0.7 if running else (0.15 if eating else 0.4)), dt * 2.0)
	body.position.y = lerpf(body.position.y, WHEEL_Y if in_wheel else FLOOR - 0.0010, minf(1.0, dt * 12.0))
	for d: Decal in _shade: d.visible = not in_wheel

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
	# вход через дверь кабинета (западная перегородка), затем к стеллажу с вольером — не сквозь стены
	w.global_position = Vector3(global_position.x - 5.6, global_position.y - 0.2, global_position.z - 3.0)
	await w.walk_path([w.position + Vector3(1.6, 0, 0), Vector3(global_position.x - 0.6, w.position.y, global_position.z - 1.1)])
	w.look_at(global_position, Vector3.UP)
	await w.work(90.0)
	for lo in leftovers: if is_instance_valid(lo): lo.queue_free()   # убрал ножки богомола
	if not leftovers.is_empty() and own: G.add_log(G.staff.short(p), "«Опять богомола слопал, разбойник? Ножки только оставил...»", "info")
	leftovers.clear()
	food_mi.visible = true; satiety = maxf(satiety, 0.7); _go("eat", EAT_P); _t = 15.0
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
