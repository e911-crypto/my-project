class_name SiteProps
extends Node3D
## Благоустройство промплощадки: дорожные знаки, указатели, плакаты и стенды по охране труда,
## флаги предприятия, скамейки, урны, фонари, пожарные щиты, пешеходные переходы, ограждения.

var M: Dictionary
var k: Kit
var m_red := _mat(Color(0.78, 0.08, 0.06)); var m_white := _mat(Color(0.93, 0.93, 0.93)); var m_blue := _mat(Color(0.1, 0.3, 0.68))
var m_yel := _mat(Color(0.96, 0.78, 0.1)); var m_green := _mat(Color(0.1, 0.5, 0.25)); var m_wood := _mat(Color(0.5, 0.36, 0.22), 0.9)
var m_conc := _mat(Color(0.62, 0.62, 0.6), 0.95); var m_lamp := _mat(Color(1.0, 0.95, 0.8))
var m_mesh := _mat(Color(0.55, 0.57, 0.6, 0.45))

static func _mat(c: Color, r := 0.7) -> StandardMaterial3D:
	var s := StandardMaterial3D.new(); s.albedo_color = c; s.roughness = r
	if c.a < 1.0: s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; s.cull_mode = BaseMaterial3D.CULL_DISABLED
	return s

## Высота опоры: рельеф, а в городке — верх тротуара, газона или асфальта
func _y(x: float, z: float) -> float:
	var t: float = TownGround.top(x, z); return G.world.terrain.height_at(x, z) + (t if t > 0.0 else 0.0)

func _text(text: String, pos: Vector3, rot_y: float, h: float, col := Color.BLACK, width := 0.0) -> void:
	var l := Label3D.new(); l.text = text; l.font_size = 64; l.pixel_size = h / 64.0; l.modulate = col; l.outline_size = 0
	l.position = pos; l.rotation.y = rot_y; l.double_sided = false
	if width > 0.0: l.width = width / l.pixel_size; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(l)

## Щит на двух стойках с текстом (плакат, стенд, указатель)
func board(x: float, z: float, rot: float, w: float, h: float, bg: Material, text: String, th: float, fg := Color.WHITE, y0 := 1.2) -> void:
	var y := _y(x, z); var b := Basis(Vector3.UP, rot)
	for sx in [-1.0, 1.0]: k.box(M.steel, Vector3(0.08, y0 + h, 0.08), Vector3(x, y + (y0 + h) / 2.0, z) + b * Vector3(sx * (w / 2.0 - 0.1), 0, -0.06), Vector3(0, rot, 0))
	k.box(bg, Vector3(w, h, 0.05), Vector3(x, y + y0 + h / 2.0, z), Vector3(0, rot, 0))
	k.box(M.steel_light, Vector3(w + 0.08, h + 0.08, 0.03), Vector3(x, y + y0 + h / 2.0, z) + b * Vector3(0, 0, -0.03), Vector3(0, rot, 0))
	_text(text, Vector3(x, y + y0 + h / 2.0, z) + b * Vector3(0, 0, 0.035), rot, th, fg, w - 0.3)

## Баннер: рама из профильной трубы, композитный лист с печатью (assets/banners), стойки на бетонных стаканах, сзади — рёбра и подкосы
static var _bmat := {}
func banner(x: float, z: float, rot: float, w: float, h: float, img: String, y0 := 1.2) -> void:
	var y := _y(x, z); var b := Basis(Vector3.UP, rot); var c := Vector3(x, y + y0 + h * 0.5, z); var r := Vector3(0, rot, 0); var big := w > 3.0; var t := 0.10 if big else 0.06
	if not _bmat.has(img):
		var m := StandardMaterial3D.new(); m.albedo_texture = load("res://assets/banners/%s.png" % img); m.roughness = 0.42; m.metallic_specular = 0.45; m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; _bmat[img] = m
	var q := QuadMesh.new(); q.size = Vector2(w, h); var mi := MeshInstance3D.new(); mi.mesh = q; mi.material_override = _bmat[img]; mi.transform = Transform3D(b, c + b * Vector3(0, 0, 0.0135)); add_child(mi)
	k.box(M.silver, Vector3(w, h, 0.025), c, r)                                                    # композитный лист
	for sy: float in [-1.0, 1.0]: k.box(M.steel_light, Vector3(w + 0.07, 0.035, 0.05), c + b * Vector3(0, sy * (h * 0.5 + 0.016), 0), r)
	for sx: float in [-1.0, 1.0]: k.box(M.steel_light, Vector3(0.035, h, 0.05), c + b * Vector3(sx * (w * 0.5 + 0.016), 0, 0), r)
	for i in 2: k.box(M.steel_light, Vector3(w - 0.05, 0.04, 0.04), c + b * Vector3(0, (i - 0.5) * h * 0.55, -0.035), r)
	var n := 3 if w > 4.5 else 2
	for i in n:
		var ox := (float(i) / (n - 1) - 0.5) * (w - 0.5); var hp := y0 + h * 0.92; k.box(M.steel_light, Vector3(t, hp, t), Vector3(x, y + hp * 0.5, z) + b * Vector3(ox, 0, -0.055 - t * 0.5), r)
		k.cyl(m_conc, 0.17, 0.19, 0.10, Vector3(x, y + 0.03, z) + b * Vector3(ox, 0, -0.055 - t * 0.5), Vector3.ZERO, 16); k.box(M.steel, Vector3(t + 0.10, 0.012, t + 0.10), Vector3(x, y + 0.086, z) + b * Vector3(ox, 0, -0.055 - t * 0.5), r)
		if big: k.chain(M.steel_light, [Vector3(x, y + hp * 0.62, z) + b * Vector3(ox, 0, -0.1), Vector3(x, y + 0.05, z) + b * Vector3(ox, 0, -0.9)], [0.022, 0.022], 6)      # подкос

## Дорожный знак на стойке: speed / stop / warn / info / park / cross
func rsign(x: float, z: float, rot: float, kind: String, text := "") -> void:
	var y := _y(x, z); var b := Basis(Vector3.UP, rot); var r := Vector3(0, rot, 0)
	k.cyl(M.steel_light, 0.038, 0.038, 3.0, Vector3(x, y + 1.5, z), Vector3.ZERO, 20); k.sphere(M.steel_light, 0.038, Vector3(x, y + 3.0, z), Vector3(1, 0.4, 1), 14); k.cyl(m_conc, 0.17, 0.20, 0.10, Vector3(x, y + 0.03, z), Vector3.ZERO, 20)
	var c := Vector3(x, y + 2.58, z) + b * Vector3(0, 0, 0.062); var id: String = {"speed": "speed" + text, "stop": "stop", "warn": "warn", "park": "park", "cross": "cross"}.get(kind, "")
	if id == "":      # указатель с надписью
		k.box(M.steel_light, Vector3(1.10, 0.50, 0.010), c, r); k.box(m_blue, Vector3(1.09, 0.49, 0.004), c + b * Vector3(0, 0, 0.0065), r); _rim(c, b, 1.10, 0.50); _text(text, c + b * Vector3(0, 0, 0.012), rot, 0.14, Color.WHITE, 1.02); return
	var w := 0.70; var q := QuadMesh.new(); q.size = Vector2(w, w); var mi := MeshInstance3D.new(); mi.mesh = q; mi.transform = Transform3D(b, c + b * Vector3(0, 0, 0.0065)); mi.material_override = _sign_mat(id, false); add_child(mi)
	var bk := MeshInstance3D.new(); bk.mesh = q; bk.transform = Transform3D(b * Basis(Vector3.UP, PI), c + b * Vector3(0, 0, -0.0065)); bk.material_override = _sign_mat(id, true); add_child(bk)      # тыльная сторона — голый металл
	for sy: float in [-0.17, 0.17]: k.box(M.steel_light, Vector3(w * (0.62 if kind == "warn" else 0.80), 0.030, 0.022), c + b * Vector3(0, sy - (0.06 if kind == "warn" else 0.0), -0.018), r); k.cyl(M.steel_light, 0.046, 0.046, 0.034, Vector3(x, c.y + sy - (0.06 if kind == "warn" else 0.0), z), Vector3.ZERO, 18)      # полки и хомуты
	if text != "" and kind != "speed":
		var p := c + Vector3(0, -0.52, 0); k.box(M.steel_light, Vector3(1.0, 0.26, 0.008), p, r); k.box(m_white, Vector3(0.99, 0.25, 0.003), p + b * Vector3(0, 0, 0.0055), r); _rim(p, b, 1.0, 0.26); _text(text, p + b * Vector3(0, 0, 0.010), rot, 0.095, Color(0.05, 0.05, 0.05), 0.92)
func _rim(c: Vector3, b: Basis, w: float, h: float) -> void:      # отбортовка щитка
	for s: float in [-1.0, 1.0]: k.box(M.steel_light, Vector3(w, 0.006, 0.024), c + b * Vector3(0, s * h * 0.5, -0.006), b.get_euler()); k.box(M.steel_light, Vector3(0.006, h, 0.024), c + b * Vector3(s * w * 0.5, 0, -0.006), b.get_euler())
static var _sm := {}
static func _sign_mat(id: String, back: bool) -> StandardMaterial3D:
	var key := id + str(back); if _sm.has(key): return _sm[key]
	var m := StandardMaterial3D.new(); m.albedo_texture = load("res://assets/textures/signs/%s.png" % id); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m.alpha_scissor_threshold = 0.5; m.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE; m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; m.roughness = 0.36; m.metallic_specular = 0.5
	if back:
		var im: Image = (m.albedo_texture as Texture2D).get_image(); if im.is_compressed(): im.decompress()
		im.clear_mipmaps(); im.resize(256, 256); im.convert(Image.FORMAT_RGBA8); for j in 256: for i in 256: im.set_pixel(i, j, Color(0.55, 0.56, 0.57, im.get_pixel(i, j).a))
		im.generate_mipmaps(); m.albedo_texture = ImageTexture.create_from_image(im); m.metallic = 0.8; m.roughness = 0.45
	_sm[key] = m; return m

## Табло «Экран безопасности»: дни без происшествий — от последнего акта о происшествии, без актов — от начала работы
func _safety_count(c: Vector3, rot: float, w: float, h: float) -> void:
	var last := 0.0
	for d: Dictionary in G.docs.docs: if str(d.get("type", "")).begins_with("incident"): last = maxf(last, float(d.get("m", 0.0)))
	var l := Label3D.new(); l.text = str(maxi(0, int((G.minutes - last) / 1440.0))); l.font_size = 160; l.pixel_size = 0.30 * h / 1.7 / 115.0 * 1.15; l.modulate = Color(1.0, 0.16, 0.08); l.outline_size = 0; l.double_sided = false
	l.position = c + Basis(Vector3.UP, rot) * Vector3((402.0 / 1300.0 - 0.5) * w, (0.5 - 350.0 / 850.0) * h, 0.02); l.rotation.y = rot; add_child(l)

func bench(x: float, z: float, rot: float) -> void: TownProps.ensure().add("bench", x, z, rot, 1.2)

func bin(x: float, z: float, _col: Material = null) -> void: TownProps.ensure().add("bin", x, z, x * 3.7, 0.6)

func lamp(x: float, z: float, rot: float, _light := true, path := false) -> void: TownProps.ensure().lamp(x, z, rot, path)

var flags: Array = []        # полотнища: разворот по ветру, ступень силы ветра, кадр движения ткани
const FLAG_U := [0.3, 2.0, 4.0, 6.5, 9.5, 13.0, 18.0]      # скорости ветра в расчёте ткани, м/с (assets/flags/cloth.bin)
static var _cloth: ImageTexture = null
static var _cloth_mesh: ArrayMesh = null
static func _flag_mesh() -> ArrayMesh:
	if _cloth_mesh != null: return _cloth_mesh
	var img := Image.create_from_data(1225, 672, false, Image.FORMAT_RGBAH, FileAccess.get_file_as_bytes("res://assets/flags/cloth.bin")); _cloth = ImageTexture.create_from_image(img)
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var ix := PackedInt32Array(); var nr := PackedVector3Array()
	for j in 25: for i in 49: var u := Vector2(i / 48.0, j / 24.0); uv.append(u); v.append(Vector3(u.x * 2.4, -u.y * 1.2, 0.0)); nr.append(Vector3.BACK)
	for j in 24: for i in 48: var a := j * 49 + i; ix.append_array([a, a + 1, a + 49, a + 1, a + 50, a + 49])
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = v; A[Mesh.ARRAY_TEX_UV] = uv; A[Mesh.ARRAY_NORMAL] = nr; A[Mesh.ARRAY_INDEX] = ix
	_cloth_mesh = ArrayMesh.new(); _cloth_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); return _cloth_mesh

func _process(dt: float) -> void:
	if flags.is_empty() or G.world == null or G.world.get("env_ctrl") == null: return
	var w: Vector3 = G.world.env_ctrl.wind_now
	var ws := Vector2(w.x, w.z).length()
	for f in flags:
		var mi: MeshInstance3D = f.mi; f.ws = lerpf(float(f.ws), ws, minf(1.0, dt * 0.8)); f.fr = fposmod(float(f.fr) + dt * 24.0 * f.rate, 96.0)
		if ws > 0.3: f.yaw = lerp_angle(float(f.yaw), atan2(-w.z, w.x) + sin(Time.get_ticks_msec() * 0.0004 + f.fr * 0.0 + float(f.ph)) * 0.10, minf(1.0, dt * (0.15 + 0.10 * ws)))
		mi.rotation.y = float(f.yaw)
		var best := 0
		for q in FLAG_U.size(): if absf(FLAG_U[q] - f.ws) < absf(FLAG_U[best] - f.ws): best = q
		if f.k <= 0.0 and best != f.a and absf(FLAG_U[best] - f.ws) + 0.25 < absf(FLAG_U[f.a] - f.ws): f.b = f.a + signi(best - f.a); f.k = 0.0001      # переход на соседнюю ступень
		if f.k > 0.0:
			f.k += dt / 1.8
			if f.k >= 1.0: f.a = f.b; f.k = 0.0
		mi.set_instance_shader_parameter("st", Vector4(f.a, f.b, smoothstep(0.0, 1.0, f.k), f.fr))

## Полотнище из ткани на готовом флагштоке: y — верхний люверс, size — длина × ширина, twin — надпись читается с обеих сторон
func cloth_flag(p: Vector3, img: String, size: Vector2, twin := false) -> void:
	var fm := ShaderMaterial.new(); fm.shader = load("res://shaders/flag.gdshader"); fm.set_shader_parameter("flag_tex", load("res://assets/flags/%s.png" % img if ResourceLoader.exists("res://assets/flags/%s.png" % img) else "res://assets/banners/%s.png" % img))
	var mi := MeshInstance3D.new(); mi.mesh = _flag_mesh(); fm.set_shader_parameter("cloth", _cloth); fm.set_shader_parameter("size", size); fm.set_shader_parameter("twin", twin); mi.material_override = fm
	mi.position = p; mi.custom_aabb = AABB(Vector3(-size.x * 1.1, -size.x * 1.25, -size.x * 1.1), Vector3(size.x * 2.2, size.x * 1.5, size.x * 2.2)); add_child(mi)
	var w: Vector3 = G.world.env_ctrl.wind_now if G.world.get("env_ctrl") != null else Vector3(3, 0, 0); var ws := Vector2(w.x, w.z).length(); var a := 0
	for q in FLAG_U.size(): if absf(FLAG_U[q] - ws) < absf(FLAG_U[a] - ws): a = q
	var n := flags.size(); flags.append({"mi": mi, "yaw": atan2(-w.z, w.x), "ws": ws, "a": a, "b": a, "k": 0.0, "fr": n * 37.0, "ph": n * 1.7, "rate": 0.94 + 0.04 * (n % 4)})

## Флагшток 9 м: бетонный стакан, фланец на болтах, коническая труба, шар, фал с карабинами
func flag(x: float, z: float, img: String, size := Vector2(2.0, 1.222), twin := true) -> void:
	var y := _y(x, z)
	k.cyl(m_conc, 0.30, 0.32, 0.12, Vector3(x, y + 0.05, z), Vector3.ZERO, 20); k.cyl(M.steel_light, 0.16, 0.16, 0.02, Vector3(x, y + 0.12, z), Vector3.ZERO, 20)
	for i in 6: k.cyl(M.steel, 0.012, 0.012, 0.05, Vector3(x + cos(i * TAU / 6) * 0.125, y + 0.15, z + sin(i * TAU / 6) * 0.125), Vector3.ZERO, 6)
	k.cyl(M.steel_light, 0.032, 0.062, 9.0, Vector3(x, y + 4.6, z), Vector3.ZERO, 16); k.sphere(m_yel, 0.075, Vector3(x, y + 9.15, z), Vector3.ONE, 16)
	k.cyl(m_white, 0.004, 0.004, 7.7, Vector3(x + 0.05, y + 5.1, z + 0.03), Vector3.ZERO, 5); k.box(M.steel_light, Vector3(0.03, 0.16, 0.03), Vector3(x + 0.06, y + 1.25, z + 0.02))
	cloth_flag(Vector3(x, y + 8.92, z), img, size, twin)

func fire_shield(x: float, z: float, rot: float) -> void:
	TownProps.ensure().add("fire_shield", x, z, rot, 1.5); var y := _y(x, z); var b := Basis(Vector3.UP, rot)
	_text("ПЕСОК", Vector3(x, y + 0.34, z) + b * Vector3(1.35, 0, 0.384), rot, 0.15, Color.WHITE); _text("ПОЖАРНЫЙ ЩИТ № 1", Vector3(x, y + 1.895, z) + b * Vector3(0, 0, 0.016), rot, 0.075, Color(0.7, 0.03, 0.02))



func fence(x0: float, z0: float, x1: float, z1: float) -> void: TownProps.ensure().fence([Vector2(x0, z0), Vector2(x1, z1)])

func wheel_stop(x: float, z: float) -> void: TownProps.ensure().add("wheel_stop", x, z, 0.0, 0.0, 0.0 if TownGround.top(x, z) > 0.0 else G.world.roads.town.road_y(x, z) - _y(x, z))

## Вдоль дорожки: через step метров, на off от оси, попеременно с двух сторон, лицом к дорожке; только на газоне
func along(pts: Array, step: float, off: float, put: Callable, first := 0.5, one_side := 0) -> void:
	var acc := step * first; var n := 0
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]; var b: Vector2 = pts[i + 1]; var L := a.distance_to(b); var d := (b - a) / L
		while acc < L:
			for s: float in ([1.0, -1.0] if (n % 2 == 0 and one_side == 0) or one_side > 0 else [-1.0, 1.0]):
				var o := Vector2(-d.y, d.x) * s; var p := a + d * acc + o * off
				if TownGround.kind_at(p.x, p.y) in [0, TownGround.LAWN]: put.call(p.x, p.y, atan2(-o.x, -o.y)); break
				if one_side != 0: break
			acc += step; n += 1
		acc -= L

func build() -> void:
	Kit.log_thin = true      # узкие кромки — под снег
	M = Kit.mats(); k = Kit.new(); var tp := TownProps.ensure(); var plamp := func(x: float, z: float, r: float) -> void: lamp(x, z, r, true, true)
	var S := PI   # лицом к дороге z = 140 (в сторону −z); знаки: встречным (едут −x) — rot +PI/2 на обочине −z, выезжающим (+x) — rot −PI/2 на обочине +z
	# --- КПП: стоп и предъявление пропуска — обоим направлениям, до шлагбаума ---
	rsign(340.6, 147.0, -PI / 2, "stop"); rsign(336.0, 147.0, -PI / 2, "info", "Предъяви пропуск")
	rsign(350.4, 132.7, PI / 2, "stop"); rsign(354.4, 132.7, PI / 2, "info", "Предъяви пропуск")
	banner(361.0, 130.4, PI / 2, 5.0, 1.6, "vezd", 1.8); rsign(334.0, 133.9, PI / 2, "speed", "20"); rsign(143.0, 134.0, PI / 2, "speed", "20"); rsign(222.0, 147.6, -PI / 2, "speed", "20")
	banner(318.0, 152.4, S, 4.2, 1.4, "bezopasnost")
	tp.fence([Vector2(345.0, 153.4), Vector2(345.0, 155.6), Vector2(341.4, 158.6), Vector2(341.4, 246.2), Vector2(240.6, 246.2), Vector2(240.6, 186.0), Vector2(98.6, 186.0), Vector2(98.6, 146.8)])
	tp.fence([Vector2(345.0, 134.0), Vector2(345.0, 131.7), Vector2(223.4, 131.7)])
	tp.signpost(335.6, 153.0, [["Городок", -PI / 2], ["Остановка", -PI / 2 - 0.03], ["Проходная", PI / 2], ["Стоянка работников", PI / 2]])
	# --- освещение улицы, стоянки служебных машин и дорожек ---
	for x: float in [152.0, 180.0, 194.6, 218.6, 234.0]: lamp(x, 147.6, PI)
	for x: float in [262.0, 284.5, 307.0, 329.5]: lamp(x, 152.0, PI)
	for x: float in [160.0, 188.5, 230.0, 251.0, 273.0, 295.0, 318.0]: lamp(x, 134.1, 0.0)
	for x: float in [111.0, 128.5, 146.0]: lamp(x, 163.1, PI)
	lamp(239.6, 178.6, -PI / 2); lamp(336.6, 178.0, PI / 2); lamp(336.6, 206.0, PI / 2); lamp(336.2, 234.4, PI / 2)
	for x: float in [159.6, 175.4, 221.6, 234.6]: plamp.call(x, 161.05, PI)
	along([Vector2(170.0, 131.0), Vector2(169.4, 125.4), Vector2(165.6, 120.6), Vector2(160.2, 117.6), Vector2(157.5, 112.6), Vector2(157.3, 106.0), Vector2(157.3, 93.1)], 11.0, 1.7, plamp)
	plamp.call(174.6, 119.6, PI - 0.5); plamp.call(192.6, 168.0, -PI / 2)
	# --- переход к ремонтной зоне: знаки обоим направлениям, указатели пешеходам на обеих сторонах ---
	rsign(172.6, 133.9, PI / 2, "cross"); rsign(167.4, 146.9, -PI / 2, "cross")
	tp.signpost(173.0, 148.3, [["АБК, медпункт", 0.0], ["Столовая", PI / 2 - 0.25], ["Диспетчерская", PI / 2 - 0.4], ["Городок, остановка", PI / 2], ["РМУ, склад", PI]])
	tp.signpost(167.0, 122.8, [["РМУ, склад", PI + 0.9], ["Площадка отходов", PI - 1.1], ["АБК, столовая", 0.15]])
	# --- площадь перед АБК: флаги на островке, стенды у входа, лавки и урны вдоль тротуара ---
	flag(153.4, 147.9, "flag_grt"); flag(156.2, 147.9, "flag_yosh"); flag(159.0, 147.9, "flag_ot")
	var yb := _y(177.0, 158.5) + 7.75; cloth_flag(Vector3(177.0, yb, 158.5), "kz", Vector2(2.4, 1.2)); cloth_flag(Vector3(179.4, yb, 158.5), "uz", Vector2(2.4, 1.2))      # флагштоки у входа — часть модели АБК
	banner(186.5, 160.9, S, 2.6, 1.7, "politika")
	banner(189.6, 160.9, S, 2.6, 1.7, "ekran"); _safety_count(Vector3(189.6, _y(189.6, 160.9) + 1.2 + 0.85, 160.9), S, 2.6, 1.7)
	banner(183.6, 160.9, S, 2.6, 1.7, "info")
	for x: float in [162.6, 176.9, 216.0, 222.9, 233.2]: bench(x, 160.05, S)
	for x: float in [164.1, 175.3, 217.5, 224.3, 234.6]: bin(x, 160.15)
	bin(195.2, 161.4); rsign(100.6, 147.2, S, "park", "Служебный транспорт")
	for st in G.world._lots.lv.stalls: wheel_stop(st[0], 160.15)
	# --- курительный дворик, хоздвор столовой, остановка ---
	tp.add("smoke", 190.6, 176.6, PI, 2.4); banner(187.6, 173.2, S, 1.5, 0.5, "kurenie", 2.0); bin(193.4, 174.4)
	tp.add("waste_bin", 214.4, 183.2, PI, 1.0); tp.add("waste_bin", 216.0, 183.2, PI, 1.0); for x: float in [214.2, 216.2]: tp.add("screen", x, 184.0, PI, 1.0)
	tp.add("shelter", 248.4, 150.45, PI, 0.0); banner(252.6, 150.9, S, 2.2, 1.0, "raspisanie", 1.0); bin(245.6, 150.9)
	# --- площадка ТБО городка: ограждение с трёх сторон, контейнеры лицом к проезду ---
	for z: float in [237.0, 239.0, 241.0]: tp.add("screen", 332.75, z, PI / 2, 1.0)
	tp.add("screen", 333.8, 235.95, 0.0, 1.0); tp.add("screen", 333.8, 242.05, PI, 1.0)
	for z: float in [236.9, 238.5, 240.1, 241.4]: if z < 241.0: tp.add("waste_bin", 333.6, z, PI / 2, 1.0)
	# --- колодцы ---
	for q: Array in [[159.0, 138.9], [201.5, 141.3], [262.0, 138.7], [309.0, 141.4], [211.0, 151.0], [338.8, 190.0]]: var yr: float = G.world.roads.town.road_y(q[0], q[1]); tp.put("s_manhole", Transform3D(Basis(Vector3.UP, float(q[0])), Vector3(q[0], yr - 0.034, q[1])))
	tp.add("s_ubox2", 185.36, 170.2, PI / 2, 0.8); tp.add("s_ubox1", 238.4, 171.6, PI / 2, 0.8); tp.add("s_ubox2", 217.55, 170.0, -PI / 2, 0.8)
	# --- городок «Ш» ---
	banner(280.4, 152.5, S, 3.6, 1.2, "gorodok"); tp.signpost(291.6, 152.8, [["Крылья 1–3", 0.0], ["Беседка, спортплощадка", PI / 2 - 0.2], ["Столовая, АБК", -PI / 2], ["Проходная", PI / 2]])
	for x: float in [262.0, 271.0, 303.0, 312.0]: bench(x, 154.1, 0.0); bin(x + 1.5, 154.05)
	for x: float in [267.0, 279.0, 295.0, 307.5, 319.0]: plamp.call(x, 153.1, 0.0)
	# --- магистраль и ремонтная зона ---
	banner(110.5, -18.0, -PI / 2, 5.0, 2.0, "vnimanie", 2.5)
	rsign(108.5, 28.0, -PI / 2, "speed", "20"); rsign(81.5, 100.0, PI / 2, "speed", "20")
	rsign(108.5, 48.0, -PI / 2, "warn", "Выезд спецтехники")
	# указатель направлений у развилки
	banner(112.0, 122.0, -PI / 2, 2.8, 2.0, "napravleniya")
	# площадка РМУ
	banner(120.0, 93.5, S, 3.2, 1.2, "rabotay", 2.4)
	fire_shield(156.5, 88.6, S); fire_shield(159.5, 91.6, S)
	rsign(133.0, 68.5, S, "info", "Пост ТО"); rsign(124.5, 88.0, S, "warn", "Работает кран")
	banner(197.5, 91.6, S, 1.6, 0.9, "ogne", 1.9)
	bin(155.4, 91.2); bench(122.5, 88.6, S)
	rsign(108.5, 51.5, PI / 2, "park", "Спецтехника")
	for st in G.world._lots.heavy.stalls: wheel_stop(st[0], 38.2)
	banner(178.4, 114.6, -PI / 2, 3.4, 1.0, "othody", 1.6)
	for x in range(120, 200, 26): lamp(float(x), 69.5, 0.0)
	lamp(108.5, 20.0, -PI / 2); lamp(108.5, 80.0, -PI / 2); lamp(108.5, 125.0, -PI / 2)
	# --- линия готовности самосвалов и АЗС ---
	banner(-2.0, 75.5, PI / 2, 4.0, 1.4, "liniya", 2.2)
	var nums := ["715", "716", "717", "718", "719", "720", "721", "722", "723", "724"]
	for i in 10:
		var x := 6.0 + i * 8.0
		StallMark.sign_(self, x, 75.0, S, nums[i])
		StallMark.beam(self, x, 72.5)
	lamp(20.0, 76.5, PI); lamp(60.0, 76.5, PI)
	banner(80.0, 24.0, S, 3.4, 1.3, "azs", 2.0)
	fire_shield(74.0, 23.0, S)
	fence(36.0, 21.0, 74.0, 21.0); fence(36.0, 31.5, 74.0, 31.5); fence(36.0, 21.0, 36.0, 31.5); fence(74.0, 21.0, 74.0, 31.5)
	k.build(self)
	Kit.log_thin = false
