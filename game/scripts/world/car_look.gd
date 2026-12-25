class_name CarLook
extends RefCounted
## Вид машин на стоянке: материалы по именам из исходных моделей (лак, стекло, фонари, хром, диски, шины) и номерные знаки Казахстана. Не зависит от мира — проверяется отдельно (scripts/dev/car_shot.gd)
static var maps = null      ## GroundMaps: карты отражений и дымки мира; без мира — нет
static func bind(m: ShaderMaterial) -> void: if maps != null: maps.bind(m)
static var _gl := {}
## Стекло машин и техники (shaders/car_glass.gdshader): t — пропускание, dust — запылённость
static func glass(t := Color(0.80, 0.87, 0.85), dust := 0.35, tex: Texture2D = null) -> ShaderMaterial:
	var k := "cg|%s|%s|%s" % [t, dust, tex.get_instance_id() if tex != null else 0]
	if not _gl.has(k):
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/car_glass.gdshader"); m.resource_name = "glass"; m.set_shader_parameter("tint", t); m.set_shader_parameter("dust", dust)
		if tex != null: m.set_shader_parameter("use_tex", 1.0); m.set_shader_parameter("tx_d", tex)
		_gl[k] = m
	return _gl[k]
## Лобовое стекло [низ y, низ z, вверх по стеклу y, z, полуширина, высота] — снято с моделей (tools/town/windscreen.py); по нему рисуются дуги дворников
const WS := {"cruze": [1.02, 1.122, 0.443, -0.897, 0.727, 0.86], "cx5": [1.098, 1.106, 0.452, -0.892, 0.735, 0.87], "damas": [1.212, 1.407, 0.748, -0.664, 0.65, 0.60], "duster": [1.125, 0.991, 0.506, -0.862, 0.711, 0.78], "logan": [1.014, 1.042, 0.529, -0.848, 0.724, 0.86], "malibu": [0.949, 1.177, 0.44, -0.898, 0.774, 0.90],
	"nexia": [0.93, 0.95, 0.505, -0.863, 0.70, 0.75], "niva": [1.257, 0.65, 0.769, -0.639, 0.689, 0.50], "passat": [0.999, 1.153, 0.451, -0.893, 0.723, 0.84], "sportage": [1.12, 1.072, 0.48, -0.877, 0.707, 0.82], "tucson": [1.109, 1.158, 0.455, -0.891, 0.76, 0.88], "vaz2106": [1.01, 1.009, 0.743, -0.669, 0.68, 0.56]}
static func wsglass(m: ShaderMaterial, kind: String) -> ShaderMaterial:
	if not WS.has(kind): return m
	var k := "ws|%s|%d" % [kind, m.get_instance_id()]
	if not _gl.has(k): var n := m.duplicate() as ShaderMaterial; var w: Array = WS[kind]; n.set_shader_parameter("ws", Vector4(w[0], w[1], w[2], w[3])); n.set_shader_parameter("ws_sz", Vector2(w[4], w[5])); _gl[k] = n
	return _gl[k]
## Номерные знаки: высота и вылет места под знак сняты с моделей (tools/town/plates.py); [y, z, наклон°] спереди и сзади, y от земли
const PLATE := {"cruze": [[0.45, 2.302, 0.8, 0.24], [0.855, 2.186, -2.6, 0.12]], "cx5": [[0.51, 2.277, -2.8, 0.21], [0.84, 2.167, -5.8, 0.06]], "damas": [[0.55, 1.742, 0.0, 0.05], [0.60, 1.681, 0.0, 0.0]], "duster": [[0.62, 2.154, -3.6, 0.25], [0.885, 2.083, -2.0, 0.0]], "logan": [[0.44, 2.120, 0.7, 0.17], [0.48, 2.108, -4.3, 0.17]], "malibu": [[0.50, 2.462, 0.0, 0.20], [0.49, 2.459, 1.3, 0.09]],
	"nexia": [[0.48, 2.233, 3.9, 0.35], [0.71, 2.098, -4.7, 0.0]], "niva": [[0.55, 1.842, 1.1, 0.0], [0.48, 1.794, 0.0, 0.0]], "pajero": [[0.60, 1.94, 0.0, 0.0], []], "passat": [[0.48, 2.354, -0.7, 0.32], [0.82, 2.250, -3.7, 0.10]], "sportage": [[0.525, 2.231, -4.1, 0.35], [0.690, 2.198, 3.2, 0.35]], "tucson": [[0.46, 2.253, -5.0, 0.35], [0.70, 2.220, -0.6, 0.26]], "vaz2106": [[0.43, 2.066, 0.0, 0.0], [0.60, 2.02, 0.0, 0.0]]}
## Пластина w × h, согнутая по бамперу: середина в нуле, края отстают на k·x²; t — загиб кромки назад, м
static func bent(w: float, h: float, k: float, t: float) -> ArrayMesh:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var N := 20; var P: Array[Vector3] = []; var Q: Array[Vector3] = []
	for i in N + 1: var x := (float(i) / N - 0.5) * w; x -= signf(x) * 2.0 * k * k * absf(x * x * x) / 3.0; P.append(Vector3(x, 0, -k * x * x)); Q.append(Vector3(2.0 * k * x, 0, 1).normalized())      # длина по дуге сохраняется
	var U := Vector3(0, h * 0.5, 0); var tri := func(a: Array) -> void: for v: Array in a: st.set_normal(v[1]); st.set_uv(v[2]); st.add_vertex(v[0])
	for i in N:
		var u0 := float(i) / N; var u1 := float(i + 1) / N; var A := P[i]; var B := P[i + 1]; var a := Q[i]; var b := Q[i + 1]
		tri.call([[A + U, a, Vector2(u0, 0)], [B + U, b, Vector2(u1, 0)], [B - U, b, Vector2(u1, 1)], [A + U, a, Vector2(u0, 0)], [B - U, b, Vector2(u1, 1)], [A - U, a, Vector2(u0, 1)]])
		if t > 0.0:
			for sg: float in [1.0, -1.0]:
				var nn := Vector3(0, sg, 0); var e := [[A + U * sg, nn, Vector2.ZERO], [A + U * sg - a * t, nn, Vector2.ZERO], [B + U * sg - b * t, nn, Vector2.ZERO], [A + U * sg, nn, Vector2.ZERO], [B + U * sg - b * t, nn, Vector2.ZERO], [B + U * sg, nn, Vector2.ZERO]]
				if sg < 0.0: e.reverse()
				tri.call(e)
	if t > 0.0:
		for q: int in [0, N]: var sg := -1.0 if q == 0 else 1.0; var nn := Vector3(sg, 0, 0); var e := [[P[q] + U, nn, Vector2.ZERO], [P[q] - U - Q[q] * t, nn, Vector2.ZERO], [P[q] - U, nn, Vector2.ZERO], [P[q] + U, nn, Vector2.ZERO], [P[q] + U - Q[q] * t, nn, Vector2.ZERO], [P[q] - U - Q[q] * t, nn, Vector2.ZERO]]; tri.call(e)
	st.generate_tangents(); return st.commit()
const NO_CABIN := ["cx5", "passat", "niva"]
static var _pl_m: Array = []; static var _pl_n := 0
## Дворники на лобовом там, где у исходной модели их нет, и хромированные зеркала «шестёрки»
const NO_WIPERS := ["cx5", "damas", "duster", "logan", "malibu", "passat", "vaz2106"]
static var _bl: Material = null
static func extras(nd: Node3D, kind: String) -> void:
	if _bl == null: var b := StandardMaterial3D.new(); b.albedo_color = Color(0.17, 0.17, 0.172); b.roughness = 0.55; _bl = b
	var put := func(ms: Mesh, xf: Transform3D, mt: Material) -> void:
		var mi := MeshInstance3D.new(); mi.mesh = ms; mi.material_override = mt; mi.transform = xf; mi.visibility_range_end = 90.0; mi.set_meta("plate", true); nd.add_child(mi)
	if NO_WIPERS.has(kind):
		var w: Array = WS[kind]; var up := Vector3(0, w[2], w[3]); var nr := Vector3(0, -w[3], w[2]); var o := Vector3(0, w[0], w[1]); var L := minf(w[5] * 0.86, w[4] * 0.86)
		for q: Array in [[w[4] * 0.70, L + 0.02, 0.10], [-w[4] * 0.10, L - 0.03, 0.09]]:      # ось поводка, длина, угол покоя — те же, что у дуг в шейдере стекла
			var d := (Vector3(-cos(q[2]), 0, 0) + up * sin(q[2])).normalized(); var p := o + Vector3(q[0], 0, 0) - up * 0.045; var s := nr.cross(d).normalized(); var B := Basis(d, nr, -s) if Basis(d, nr, -s).determinant() > 0.0 else Basis(d, nr, s)
			var arm := BoxMesh.new(); arm.size = Vector3(q[1] * 0.62, 0.010, 0.014); put.call(arm, Transform3D(B, p + d * q[1] * 0.31 + nr * 0.030), _bl)
			var bl := BoxMesh.new(); bl.size = Vector3(q[1] * 0.80, 0.014, 0.010); put.call(bl, Transform3D(B, p + d * q[1] * 0.60 + nr * 0.014), _bl)
			var cap := CylinderMesh.new(); cap.top_radius = 0.011; cap.bottom_radius = 0.014; cap.height = 0.03; put.call(cap, Transform3D(Basis(Vector3.RIGHT, nr, Vector3.RIGHT.cross(nr)), p + nr * 0.018), _bl)
	if kind == "vaz2106":
		var ch := metal(Color(0.86, 0.865, 0.87), 0.06, 0.12)
		for sx: float in [-1.0, 1.0]:
			var c := Vector3(-0.045 + sx * 0.80, 0.985, 0.62); var sp := SphereMesh.new(); sp.radius = 0.5; sp.height = 1.0; sp.radial_segments = 32; sp.rings = 16
			put.call(sp, Transform3D(Basis.from_scale(Vector3(0.135, 0.095, 0.075)), c + Vector3(sx * 0.045, 0.035, 0.0)), ch); var leg := CylinderMesh.new(); leg.top_radius = 0.008; leg.bottom_radius = 0.012; leg.height = 0.075; put.call(leg, Transform3D(Basis(Vector3.BACK, sx * 0.6), c + Vector3(sx * 0.005, -0.025, 0.0)), ch)
static func plates(nd: Node3D, kind: String) -> void:
	if _pl_m.is_empty():
		for i in 14: var m := StandardMaterial3D.new(); m.albedo_texture = load("res://assets/textures/plates/pl_%02d.png" % i); m.roughness = 0.38; m.metallic_specular = 0.5; m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; _pl_m.append(m)
		var f := StandardMaterial3D.new(); f.albedo_color = Color(0.05, 0.05, 0.052); f.roughness = 0.5; f.cull_mode = BaseMaterial3D.CULL_DISABLED; _pl_m.append(f)
	var id := _pl_n % 14; _pl_n += 1
	for e in 2:
		var q: Array = PLATE[kind][e]; if q.is_empty(): continue
		var B := Basis(Vector3.UP, 0.0 if e == 0 else PI) * Basis(Vector3.RIGHT, deg_to_rad(q[2])); var c := Vector3(0.0, q[0], q[1] if e == 0 else -q[1])
		for w: Array in [[0.532, 0.124, 0.012, 0.006, _pl_m[14]], [0.520, 0.112, 0.0, 0.0085, _pl_m[id]]]:      # рамка с загнутой кромкой и сама табличка
			var mi := MeshInstance3D.new(); mi.mesh = bent(w[0], w[1], q[3], w[2])
			mi.material_override = w[4]; mi.set_meta("plate", true); mi.visibility_range_end = 120.0; nd.add_child(mi); mi.transform = Transform3D(B, c + B.z * w[3])
## Металл с отражением лучом: диски, хром, зеркала
static func metal(c: Color, rough: float, dust: float, tex: Texture2D = null) -> ShaderMaterial:
	var k := "cm|%s|%s|%s|%s" % [c, rough, dust, tex.get_instance_id() if tex != null else 0]
	if not _gl.has(k):
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/car_metal.gdshader"); bind(m); m.set_shader_parameter("tone", c); m.set_shader_parameter("rough", rough); m.set_shader_parameter("dust", dust)
		if tex != null: m.set_shader_parameter("use_tex", 1.0); m.set_shader_parameter("tx_d", tex)
		_gl[k] = m
	return _gl[k]
static func mat(m: Material, paint: bool, c: Color, kind: String) -> Material:
	var o: BaseMaterial3D = m.duplicate() as BaseMaterial3D; if o == null: return m
	var n := m.resource_name.to_lower(); o.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if kind == "sportage" and n == "body_1": o.albedo_texture = null; o.albedo_color = Color(0.11, 0.11, 0.115); o.roughness = 0.5; return o      # в исходной модели здесь был чужой номерной знак
	if (kind == "cruze" and n == "material_25") or (kind == "passat" and n.begins_with("plate")): o.albedo_texture = null; o.albedo_color = Color(0, 0, 0, 0); o.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; o.alpha_scissor_threshold = 0.5; return o      # чужие номера исходных моделей сняты
	if paint or (kind in ["nexia", "logan", "pajero", "niva", "cruze"] and n in ["body", "kuzov1", "nivamat"]):      # кузов: эмаль под лаком
		var s := ShaderMaterial.new(); s.shader = load("res://shaders/car_paint.gdshader"); s.resource_name = m.resource_name; bind(s)
		if paint: s.set_shader_parameter("paint", c); s.set_shader_parameter("flake", 1.0 if c.v < 0.7 and c.s < 0.35 else 0.35 if c.s >= 0.35 else 0.0)
		else: s.set_shader_parameter("grey", 0.85 if kind in ["nexia", "pajero"] else 0.0); s.set_shader_parameter("use_tex", 1.0); s.set_shader_parameter("tx_d", o.albedo_texture); s.set_shader_parameter("use_mr", 1.0 if o.roughness_texture != null else 0.0); s.set_shader_parameter("tx_m", o.roughness_texture)
		return s
	if kind == "cruze":      # в этой модели имена материалов безымянные — назначение снято по месту деталей (tools/town/cruze_plate.py)
		match n:
			"material_18": return metal(Color(0.80, 0.58, 0.24), 0.14, 0.12)      # эмблема — золотистый металл
			"material_23": return metal(Color(0.62, 0.50, 0.38), 0.16, 0.05)      # поворотник за прозрачной крышкой: лампа янтарная, отражатель — нет
			"material_24": return glass(Color(0.80, 0.83, 0.84), 0.12)            # крышки фар и противотуманок
			"material_29": return wsglass(glass(Color(0.42, 0.49, 0.47), 0.30), kind)            # окна
			"material_26": o.albedo_color = Color(0.045, 0.045, 0.047); o.metallic = 0.0; o.metallic_specular = 0.5; o.roughness = 0.38; return o      # чёрные накладки: ножки зеркал, дворники, уплотнители
	if kind == "cruze" and n == "material_8": o.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; o.albedo_color = Color(0.42, 0.012, 0.016, 0.93); o.metallic = 0.0; o.roughness = 0.05; o.metallic_specular = 0.6; return o      # красный рассеиватель: сквозь прежний просвечивал белый отражатель
	if kind == "vaz2106" and n == "headlights": var hl := metal(Color(0.78, 0.79, 0.80), 0.09, 0.12, o.albedo_texture).duplicate() as ShaderMaterial; bind(hl); hl.set_shader_parameter("lamp", 1.0); hl.set_shader_parameter("z_cx", -0.045); return hl
	if kind == "vaz2106" and n == "plastic":      # решётка и ручки у «шестёрки» хромированы, остальное — чёрный пластик
		var gr := metal(Color(0.74, 0.745, 0.75), 0.16, 0.16).duplicate() as ShaderMaterial; bind(gr); gr.set_shader_parameter("zoned", 1.0); gr.set_shader_parameter("z_cx", -0.045)
		gr.set_shader_parameter("z_lo", PackedVector3Array([Vector3(-0.1, 0.57, 1.86), Vector3(0.745, 0.785, -0.95), Vector3(9, 9, 9)])); gr.set_shader_parameter("z_hi", PackedVector3Array([Vector3(0.325, 0.80, 2.03), Vector3(0.82, 0.885, 0.25), Vector3(9, 9, 9)])); return gr
	if kind == "vaz2106" and n == "chrome": return metal(Color(0.86, 0.865, 0.87), 0.06, 0.14)      # снимок модели запёк в хром серое небо — без него
	if kind == "vaz2106" and n == "seats": o.albedo_texture = null; o.albedo_color = Color(0.13, 0.12, 0.115); o.roughness = 0.85; return o      # в снимке модели белые засветы
	var sat := o.albedo_color.s > 0.5 and o.albedo_color.v > 0.2 and o.albedo_texture == null
	if n.contains("rubber") or n.contains("tyre") or n.contains("tire") or (kind == "sportage" and n == "wheel"):
		o.roughness = 0.88
		if o.albedo_texture == null: o.albedo_color = Color(0.205, 0.198, 0.188)      # шина: линейная яркость ≈ 0,024
	elif sat and (n.contains("light") or n.contains("lamp") or n.contains("blink") or n.contains("glass") or n.contains("red") or n.contains("marker") or n.contains("orange")): o.roughness = 0.06; o.metallic = 0.0; o.metallic_specular = 0.6; o.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED; o.albedo_color = Color(o.albedo_color, 1.0).darkened(0.35)      # рассеиватели фонарей
	elif n.contains("glass") and not n.contains("light"):
		if NO_CABIN.has(kind): return wsglass(glass(Color(0.030, 0.034, 0.035), 0.22), kind)      # салона в модели нет: заводская глухая тонировка
		return wsglass(glass(Color(0.50, 0.57, 0.55), 0.30), kind)
	elif o.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED and o.albedo_texture == null and o.albedo_color.a < 0.35 and o.albedo_color.s < 0.4: return wsglass(glass(Color(0.86, 0.90, 0.89), 0.18), kind if kind in ["damas", "sportage"] else "")      # безымянные окна и прозрачные крышки фар
	elif n.contains("light") or n.contains("lamp") or n.contains("lens"): o.roughness = 0.07; o.metallic = 0.25; o.metallic_specular = 0.65
	elif kind in ["duster", "tucson"] and n == "metal" or n.contains("rim") or n.contains("wheel_steel") or n == "wheels" and kind == "cx5": return metal(Color(0.74, 0.745, 0.75) if o.albedo_texture == null else Color(0.76, 0.76, 0.76), 0.26, 0.36, o.albedo_texture)      # диски — окрашенный алюминий с тормозной пылью
	elif n.contains("chrom") or n.contains("mirror") or n.contains("relfector"): return metal(Color(0.80, 0.81, 0.82) if o.albedo_texture == null else Color(0.85, 0.85, 0.86), 0.05, 0.10, o.albedo_texture)
	elif kind == "sportage" and o.albedo_texture == null and o.albedo_color.s < 0.15 and o.albedo_color.v < 0.62: o.albedo_color = Color(0.14, 0.14, 0.145) if n.contains("lastic") or n.contains("interior") else o.albedo_color.darkened(0.45); o.roughness = 0.45
	elif n.contains("plastic") or n.contains("panel"):
		o.roughness = 0.58; o.metallic = 0.0; o.metallic_specular = 0.4
		if o.albedo_texture == null and o.albedo_color.v < 0.45: o.albedo_color = Color(0.185, 0.183, 0.18)      # неокрашенный бампер и накладки: отражает около 3 % света
	return o
