# ---------- Свинёнок: модель ----------
const S := 0.75                 # масштаб модели: длина тела ≈ 9 см (как у взрослого джунгарика)
const FLOOR := Y0 + 0.007       # верх подстилки
const WHEEL_Y := Y0 + 0.019     # дно колеса
var tilt: Node3D                # шарнир у задних лап — хомяк садится/встаёт, не проваливаясь
var legs: Array = []            # [ПЛ, ПП, ЗЛ, ЗП] — шарниры в плечах/тазобедренных суставах
var _ph := 0.0                  # фаза шага

func _fur_shell(c: Color, layer: float) -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = """shader_type spatial;
render_mode cull_disabled, specular_disabled, diffuse_lambert_wrap;
uniform vec4 col : source_color;
uniform float layer;
uniform sampler2D tex : hint_default_black, filter_linear_mipmap, repeat_enable;
void fragment() {
	float n = texture(tex, UV * vec2(46.0, 23.0)).r;
	if (n < layer) discard;
	ALBEDO = col.rgb * (0.82 + 0.3 * layer);
	ROUGHNESS = 1.0;
}"""
	var m := ShaderMaterial.new(); m.shader = sh
	if _shell_tex == null:
		var n := FastNoiseLite.new(); n.noise_type = FastNoiseLite.TYPE_CELLULAR; n.cellular_return_type = FastNoiseLite.RETURN_CELL_VALUE; n.frequency = 0.3; n.seed = 7
		_shell_tex = NoiseTexture2D.new(); _shell_tex.noise = n; _shell_tex.seamless = true; _shell_tex.width = 256; _shell_tex.height = 256
	m.set_shader_parameter("col", c); m.set_shader_parameter("layer", layer); m.set_shader_parameter("tex", _shell_tex)
	return m
var _shell_tex: NoiseTexture2D

func _build_hamster() -> void:
	body = Node3D.new(); add_child(body)
	tilt = Node3D.new(); tilt.position = Vector3(0, 0.003, -0.024); body.add_child(tilt)
	var model := Node3D.new(); model.position = Vector3(0, -0.003, 0.024); tilt.add_child(model)
	var c_fur := Color(0.55, 0.47, 0.38); var c_belly := Color(0.95, 0.93, 0.89)
	var fur := _fur(c_fur); var belly := _fur(c_belly); var stripe := _fur(Color(0.24, 0.19, 0.15)); var dark := _fur(Color(0.4, 0.34, 0.28))
	var pink := _m(Color(0.93, 0.68, 0.66), 0.5); var claw := _m(Color(0.93, 0.91, 0.86), 0.3)
	var eye := _m(Color(0.008, 0.008, 0.01), 0.03); eye.metallic_specular = 1.0
	# объёмы тела: [белая?, r, центр, масштаб, поворот] — перекрываются, образуя единый силуэт
	var vols := [
		[false, 0.036, Vector3(0, 0.033, -0.022), Vector3(1.05, 0.9, 1.05), Vector3.ZERO],      # круп
		[false, 0.034, Vector3(0, 0.035, 0.004), Vector3(1.0, 0.92, 1.15), Vector3.ZERO],       # спина
		[false, 0.028, Vector3(0, 0.035, 0.028), Vector3(1.0, 0.9, 1.0), Vector3.ZERO],         # грудь, шея
		[false, 0.024, Vector3(0, 0.039, 0.046), Vector3(1.0, 0.92, 1.1), Vector3(0.15, 0, 0)], # голова
		[false, 0.013, Vector3(0, 0.032, 0.064), Vector3(1.05, 0.85, 1.0), Vector3(0.2, 0, 0)], # мордочка
		[true, 0.033, Vector3(0, 0.02, -0.004), Vector3(1.15, 0.6, 1.3), Vector3.ZERO],          # белое брюшко и нижние бока
		[true, 0.013, Vector3(0.014, 0.03, 0.054), Vector3(1.0, 0.85, 1.0), Vector3.ZERO],       # щёчки
		[true, 0.013, Vector3(-0.014, 0.03, 0.054), Vector3(1.0, 0.85, 1.0), Vector3.ZERO],
		[true, 0.011, Vector3(0, 0.027, 0.06), Vector3(1.0, 0.8, 1.0), Vector3.ZERO],            # подбородок
	]
	var k := Kit.new()
	for v in vols: k.ellipsoid(belly if v[0] else fur, v[1], v[2], v[3], v[4], 28)
	# тёмный ремень по хребту (характерная полоса джунгарика) — лежит на поверхности спины
	for sp in [[0.042, 0.0605], [0.028, 0.0605], [0.015, 0.0648], [0.0, 0.0658], [-0.015, 0.065], [-0.03, 0.0635], [-0.042, 0.0595], [-0.052, 0.0515]]:
		k.ellipsoid(stripe, 0.005, Vector3(0, sp[1] - 0.0012, sp[0]), Vector3(0.75, 0.4, 2.2), Vector3.ZERO, 12)
	# уши: основание утоплено в голову, внутри розовые
	for sx in [-1.0, 1.0]:
		var er := Vector3(-0.2, sx * 0.45, sx * 0.3); var ep := Vector3(sx * 0.0135, 0.0585, 0.037)
		k.ellipsoid(dark, 0.0085, ep, Vector3(1.0, 1.05, 0.36), er, 16)
		k.ellipsoid(pink, 0.0064, ep + Basis.from_euler(er) * Vector3(0, 0.0004, 0.0021), Vector3(1.0, 1.05, 0.25), er, 14)
		# глаза — выпуклые, с тёмным ободком и бликом
		var e := Vector3(sx * 0.0175, 0.046, 0.058)
		k.ellipsoid(dark, 0.0061, e - Vector3(sx * 0.0012, 0, 0.001), Vector3.ONE, Vector3.ZERO, 14)
		k.ellipsoid(eye, 0.0052, e, Vector3.ONE, Vector3.ZERO, 16)
		k.ellipsoid(_m(Color(1, 1, 1), 0.05), 0.0011, e + Vector3(sx * 0.0016, 0.0026, 0.0038), Vector3.ONE, Vector3.ZERO, 6)
		# усы из подушечек
		k.ellipsoid(belly, 0.0046, Vector3(sx * 0.0062, 0.0305, 0.0725), Vector3.ONE, Vector3.ZERO, 10)
		for j in 4:
			var o := Vector3(sx * 0.008, 0.031 + j * 0.0012, 0.074)
			k.tube(_m(Color(0.9, 0.9, 0.88), 0.4), [o, o + Vector3(sx * 0.014, 0.002 - j * 0.0018, 0.004 - j * 0.002), o + Vector3(sx * 0.028, 0.001 - j * 0.0045, 0.002 - j * 0.005)], 0.00022, 3)
	k.ellipsoid(pink, 0.0026, Vector3(0, 0.0345, 0.0765), Vector3(1.25, 0.8, 0.9), Vector3.ZERO, 10)   # нос
	k.box(_m(Color(0.6, 0.4, 0.38), 0.6), Vector3(0.0006, 0.0035, 0.0008), Vector3(0, 0.031, 0.0768))   # губка
	for sx in [-1.0, 1.0]: k.box(_m(Color(0.97, 0.95, 0.85), 0.3), Vector3(0.0011, 0.0026, 0.0007), Vector3(sx * 0.00065, 0.0285, 0.0762))   # резцы
	k.chain(fur, [Vector3(0, 0.022, -0.055), Vector3(0, 0.0195, -0.0625)], [0.0042, 0.0026], 10)   # хвостик
	for sx in [-1.0, 1.0]: k.ellipsoid(fur, 0.014, Vector3(sx * 0.022, 0.022, -0.026), Vector3(0.75, 1.0, 1.1), Vector3.ZERO, 16)   # бёдра
	k.build(model)
	# подшёрсток-оболочки: 4 слоя редеющих волосков — мягкий пушистый край
	for i in 4:
		var ks := Kit.new(); var g := 0.0011 * (i + 1)
		var mf := _fur_shell(c_fur, 0.3 + i * 0.16); var mb := _fur_shell(c_belly, 0.3 + i * 0.16)
		for v in vols: ks.ellipsoid(mb if v[0] else mf, v[1] + g, v[2], v[3], v[4], 24)
		ks.build(model, false)
	# лапки: каждая — сплошная цепочка плечо→локоть→запястье (белая шерсть) → ладонь → пальчики с коготками
	for side in 4:
		var sx := -1.0 if side % 2 == 0 else 1.0; var front := side < 2
		var piv := Node3D.new(); model.add_child(piv)
		var kl := Kit.new()
		var pts: Array; var rad: Array; var sole: Array; var toes := 4 if front else 5
		if front:
			piv.position = Vector3(sx * 0.015, 0.026, 0.03)
			pts = [Vector3(sx * 0.015, 0.026, 0.03), Vector3(sx * 0.0172, 0.0145, 0.0315), Vector3(sx * 0.0162, 0.0058, 0.0378)]; rad = [0.0078, 0.0047, 0.0033]
			sole = [Vector3(sx * 0.0162, 0.0042, 0.0388), Vector3(sx * 0.0162, 0.0027, 0.0442)]
		else:
			piv.position = Vector3(sx * 0.024, 0.02, -0.025)
			pts = [Vector3(sx * 0.024, 0.02, -0.025), Vector3(sx * 0.0268, 0.0095, -0.0272), Vector3(sx * 0.026, 0.0048, -0.031)]; rad = [0.0085, 0.0056, 0.0037]
			sole = [Vector3(sx * 0.026, 0.0036, -0.0322), Vector3(sx * 0.026, 0.0029, -0.0245), Vector3(sx * 0.026, 0.0026, -0.0185)]
		kl.chain(belly, pts.map(func(p): return p - piv.position), rad, 12)
		var srad := [0.0031, 0.0028, 0.0026].slice(0, sole.size())
		kl.chain(pink, sole.map(func(p): return p - piv.position), srad, 10)
		var tip: Vector3 = sole.back() - piv.position
		for t in toes:
			var dx := (float(t) - (toes - 1) / 2.0) * 0.0021
			var a := tip + Vector3(dx * 0.5, 0.0, -0.0006); var b := tip + Vector3(dx * 1.5, -0.0006, 0.0034 - absf(dx) * 0.25)
			kl.chain(pink, [a, b], [0.00105, 0.0009], 8)
			kl.ellipsoid(claw, 0.00055, b + Vector3(dx * 0.15, -0.0002, 0.0011), Vector3(0.6, 0.5, 1.5), Vector3(0.3, 0, 0), 6)
		kl.build(piv)
		legs.append(piv)
	body.position = Vector3(0.0, FLOOR, -0.082); body.scale = Vector3.ONE * S
