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
	var y := _y(x, z); var b := Basis(Vector3.UP, rot)
	k.cyl(M.steel_light, 0.035, 0.035, 2.9, Vector3(x, y + 1.45, z))
	var c := Vector3(x, y + 2.55, z) + b * Vector3(0, 0, 0.05)
	match kind:
		"speed":
			k.cyl(m_red, 0.36, 0.36, 0.03, c, Vector3(PI / 2, rot, 0), 24); k.cyl(m_white, 0.28, 0.28, 0.035, c + b * Vector3(0, 0, 0.004), Vector3(PI / 2, rot, 0), 24)
			_text(text, c + b * Vector3(0, 0, 0.03), rot, 0.3, Color.BLACK)
		"stop":
			k.cyl(m_red, 0.4, 0.4, 0.03, c, Vector3(PI / 2, rot, PI / 8), 8)
			_text("STOP", c + b * Vector3(0, 0, 0.03), rot, 0.2, Color.WHITE)
		"warn":
			k.cyl(m_yel, 0.42, 0.42, 0.03, c, Vector3(PI / 2, rot, 0), 3)
			_text("!", c + b * Vector3(0, -0.05, 0.03), rot, 0.34, Color.BLACK)
			if text != "":
				k.box(m_white, Vector3(0.9, 0.3, 0.02), c + Vector3(0, -0.62, 0), Vector3(0, rot, 0)); _text(text, c + Vector3(0, -0.62, 0) + b * Vector3(0, 0, 0.02), rot, 0.11, Color.BLACK, 0.85)
		"park":
			k.box(m_blue, Vector3(0.6, 0.6, 0.03), c, Vector3(0, rot, 0)); _text("P", c + b * Vector3(0, 0, 0.03), rot, 0.42, Color.WHITE)
			if text != "":
				k.box(m_white, Vector3(1.1, 0.3, 0.02), c + Vector3(0, -0.5, 0), Vector3(0, rot, 0)); _text(text, c + Vector3(0, -0.5, 0) + b * Vector3(0, 0, 0.02), rot, 0.1, Color.BLACK, 1.05)
		"cross":
			k.box(m_blue, Vector3(0.6, 0.6, 0.03), c, Vector3(0, rot, 0)); k.cyl(m_white, 0.26, 0.26, 0.035, c + b * Vector3(0, 0, 0.003), Vector3(PI / 2, rot, 0), 3)
			k.box(M.dark_grey, Vector3(0.07, 0.2, 0.01), c + b * Vector3(0, -0.02, 0.035), Vector3(0, rot, 0)); k.sphere(M.dark_grey, 0.045, c + b * Vector3(0, 0.13, 0.035))
		_:
			k.box(m_blue, Vector3(1.1, 0.5, 0.03), c, Vector3(0, rot, 0)); _text(text, c + b * Vector3(0, 0, 0.03), rot, 0.14, Color.WHITE, 1.05)

## Табло «Экран безопасности»: дни без происшествий — от последнего акта о происшествии, без актов — от начала работы
func _safety_count(c: Vector3, rot: float, w: float, h: float) -> void:
	var last := 0.0
	for d: Dictionary in G.docs.docs: if str(d.get("type", "")).begins_with("incident"): last = maxf(last, float(d.get("m", 0.0)))
	var l := Label3D.new(); l.text = str(maxi(0, int((G.minutes - last) / 1440.0))); l.font_size = 160; l.pixel_size = 0.30 * h / 1.7 / 115.0 * 1.15; l.modulate = Color(1.0, 0.16, 0.08); l.outline_size = 0; l.double_sided = false
	l.position = c + Basis(Vector3.UP, rot) * Vector3((402.0 / 1300.0 - 0.5) * w, (0.5 - 350.0 / 850.0) * h, 0.02); l.rotation.y = rot; add_child(l)

func bench(x: float, z: float, rot: float) -> void:
	var y := _y(x, z); var b := Basis(Vector3.UP, rot)
	for sx in [-0.7, 0.7]:
		k.box(M.dark_grey, Vector3(0.08, 0.45, 0.5), Vector3(x, y + 0.24, z) + b * Vector3(sx, 0, 0), Vector3(0, rot, 0))
		k.box(M.dark_grey, Vector3(0.08, 0.5, 0.06), Vector3(x, y + 0.7, z) + b * Vector3(sx, 0, -0.24), Vector3(0, rot, 0))
	for i in 3: k.box(m_wood, Vector3(1.7, 0.04, 0.13), Vector3(x, y + 0.47, z) + b * Vector3(0, 0, -0.15 + i * 0.15), Vector3(0, rot, 0))
	for i in 2: k.box(m_wood, Vector3(1.7, 0.12, 0.04), Vector3(x, y + 0.68 + i * 0.17, z) + b * Vector3(0, 0, -0.26), Vector3(0, rot, 0))

func bin(x: float, z: float, col: Material = null) -> void:
	var y := _y(x, z)
	k.cyl(col if col else M.dark_grey, 0.22, 0.17, 0.6, Vector3(x, y + 0.42, z), Vector3.ZERO, 12)
	k.cyl(M.steel, 0.04, 0.04, 0.2, Vector3(x, y + 0.1, z)); k.cyl(M.steel_light, 0.24, 0.24, 0.03, Vector3(x, y + 0.73, z), Vector3.ZERO, 12)

func lamp(x: float, z: float, rot: float, light := true) -> void:
	var y := _y(x, z); var b := Basis(Vector3.UP, rot)
	k.cyl(M.steel_light, 0.07, 0.11, 8.0, Vector3(x, y + 4.0, z), Vector3.ZERO, 8)
	k.box(M.steel_light, Vector3(0.08, 0.08, 1.6), Vector3(x, y + 7.95, z) + b * Vector3(0, 0, 0.75), Vector3(0, rot, 0))
	k.box(M.dark_grey, Vector3(0.3, 0.12, 0.6), Vector3(x, y + 7.9, z) + b * Vector3(0, 0, 1.4), Vector3(0, rot, 0))
	k.box(m_lamp, Vector3(0.22, 0.03, 0.45), Vector3(x, y + 7.83, z) + b * Vector3(0, 0, 1.4), Vector3(0, rot, 0))
	if light:
		var L := OmniLight3D.new(); L.position = Vector3(x, y + 7.6, z) + b * Vector3(0, 0, 1.4); L.omni_range = 26.0; L.light_energy = 3.0
		L.light_color = Color(1.0, 0.93, 0.78); L.shadow_enabled = false; L.add_to_group("night_lights"); add_child(L)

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
	var y := _y(x, z); var b := Basis(Vector3.UP, rot)
	k.box(m_red, Vector3(1.4, 1.2, 0.05), Vector3(x, y + 1.5, z), Vector3(0, rot, 0))
	for sx in [-0.6, 0.6]: k.box(m_red, Vector3(0.06, 2.1, 0.06), Vector3(x, y + 1.05, z) + b * Vector3(sx, 0, -0.05), Vector3(0, rot, 0))
	k.box(M.steel, Vector3(0.04, 0.9, 0.03), Vector3(x, y + 1.5, z) + b * Vector3(-0.4, 0, 0.04), Vector3(0, rot, 0.5))            # багор
	k.box(M.steel, Vector3(0.04, 0.8, 0.03), Vector3(x, y + 1.5, z) + b * Vector3(-0.05, 0, 0.04), Vector3(0, rot, -0.4))          # лопата
	k.cyl(m_red, 0.14, 0.02, 0.3, Vector3(x, y + 1.35, z) + b * Vector3(0.4, 0, 0.1), Vector3(PI, rot, 0), 10)                     # ведро-конус
	for i in 2: k.cyl(m_red, 0.08, 0.08, 0.5, Vector3(x, y + 0.3, z) + b * Vector3(-0.2 + i * 0.4, 0, 0.15), Vector3.ZERO, 10)   # огнетушители
	k.box(m_red, Vector3(1.0, 0.6, 0.6), Vector3(x, y + 0.3, z) + b * Vector3(1.4, 0, 0), Vector3(0, rot, 0))                      # ящик с песком
	_text("ПЕСОК", Vector3(x, y + 0.35, z) + b * Vector3(1.4, 0, 0.31), rot, 0.16, Color.WHITE)
	_text("ПОЖАРНЫЙ ЩИТ", Vector3(x, y + 2.0, z) + b * Vector3(0, 0, 0.03), rot, 0.12, Color.WHITE)

func zebra(x: float, z0: float, z1: float) -> void:
	var n := int(absf(z1 - z0) / 1.0)
	for i in n:
		var z := z0 + (z1 - z0) * (i + 0.5) / n
		if i % 2 == 0: k.box(m_white, Vector3(3.0, 0.02, 0.5), Vector3(x, _y(x, z) + 0.15, z))

func fence(x0: float, z0: float, x1: float, z1: float) -> void:
	var L := Vector2(x1 - x0, z1 - z0).length(); var n := maxi(1, int(L / 3.0)); var rot := -atan2(z1 - z0, x1 - x0)
	for i in n + 1:
		var t := float(i) / n; var x := lerpf(x0, x1, t); var z := lerpf(z0, z1, t)
		k.cyl(M.steel_light, 0.035, 0.035, 2.2, Vector3(x, _y(x, z) + 1.1, z), Vector3.ZERO, 6)
	var mx := (x0 + x1) / 2.0; var mz := (z0 + z1) / 2.0; var y := _y(mx, mz)
	k.box(m_mesh, Vector3(L, 1.9, 0.02), Vector3(mx, y + 1.15, mz), Vector3(0, rot, 0))
	k.box(M.steel_light, Vector3(L, 0.05, 0.05), Vector3(mx, y + 2.15, mz), Vector3(0, rot, 0))

func wheel_stop(x: float, z: float) -> void:
	k.box(m_yel, Vector3(2.6, 0.18, 0.3), Vector3(x, _y(x, z) + 0.2, z))

func build() -> void:
	M = Kit.mats(); k = Kit.new()
	var S := PI   # лицом на юг (к дороге z=140 с севера)
	# --- въезд, КПП ---
	banner(338.0, 149.5, -PI / 2, 5.0, 1.6, "vezd")
	rsign(338.0, 133.0, -PI / 2, "stop"); rsign(332.0, 133.0, -PI / 2, "info", "Предъяви пропуск")
	rsign(326.0, 133.0, -PI / 2, "speed", "20")
	banner(318.0, 152.4, S, 4.2, 1.4, "bezopasnost")
	# --- внутренняя дорога: освещение, знаки, переходы ---
	for x in range(110, 340, 28): lamp(float(x), 147.2, PI)
	for x in [118.0, 205.0, 300.0]: rsign(x, 133.2, PI / 2, "speed", "20")
	for x in [170.0, 248.0]:
		zebra(x, 134.5, 145.5); rsign(x - 2.5, 146.8, PI / 2, "cross"); rsign(x + 2.5, 133.2, -PI / 2, "cross")
	# --- площадь перед АБК: флаги, стенды, скамейки, урны ---
	flag(152.0, 159.0, "flag_grt"); flag(155.0, 159.0, "flag_yosh"); flag(158.0, 159.0, "flag_ot")
	var yb := _y(177.0, 158.5) + 7.75; cloth_flag(Vector3(177.0, yb, 158.5), "kz", Vector2(2.4, 1.2)); cloth_flag(Vector3(179.4, yb, 158.5), "uz", Vector2(2.4, 1.2))      # флагштоки у входа — часть модели АБК
	banner(186.5, 160.9, S, 2.6, 1.7, "politika")
	banner(189.6, 160.9, S, 2.6, 1.7, "ekran"); _safety_count(Vector3(189.6, _y(189.6, 160.9) + 1.2 + 0.85, 160.9), S, 2.6, 1.7)
	banner(183.4, 160.9, S, 2.6, 1.7, "info")
	for x in [163.0, 177.0]: bench(x, 160.2, S);
	bin(165.0, 160.4); bin(175.0, 160.4); bin(196.0, 162.5); bin(236.5, 160.5); bin(219.0, 160.5)
	bench(215.0, 160.2, S); bench(222.0, 160.2, S)
	rsign(104.5, 147.5, S, "park", "Служебный транспорт")
	for st in G.world._lots.lv.stalls: wheel_stop(st[0], 160.3)
	# курилка у столовой — на удалении от входа
	banner(243.0, 158.0, S, 1.5, 0.5, "kurenie", 2.0)
	bench(243.0, 159.5, S); bin(244.6, 159.3, m_red)
	banner(252.2, 152.6, S, 2.2, 1.0, "raspisanie", 1.0)
	# --- городок «Ш» ---
	for x in [262.0, 275.0, 300.0, 312.0]: bench(x, 153.8, 0.0)
	for x in [268.0, 306.0]: bin(x, 153.8)
	banner(287.0, 157.6 - 6.4, S, 3.6, 1.2, "gorodok")
	fence(236.0, 153.0, 236.0, 246.0); fence(338.0, 153.0, 338.0, 246.0); fence(236.0, 246.0, 338.0, 246.0)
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
	bin(155.0, 88.5); bin(161.5, 91.5); bench(122.5, 88.6, S)
	rsign(108.5, 51.5, PI / 2, "park", "Спецтехника")
	for st in G.world._lots.heavy.stalls: wheel_stop(st[0], 38.2)
	banner(190.0, 127.5, S, 3.4, 1.0, "othody", 1.6)
	for x in range(120, 200, 26): lamp(float(x), 69.5, 0.0)
	lamp(108.5, 20.0, -PI / 2); lamp(108.5, 80.0, -PI / 2); lamp(108.5, 125.0, -PI / 2)
	# --- линия готовности самосвалов и АЗС ---
	banner(-2.0, 75.5, PI / 2, 4.0, 1.4, "liniya", 2.2)
	var nums := ["715", "716", "717", "718", "719", "720", "721", "722", "723", "724"]
	for i in 10:
		var x := 6.0 + i * 8.0
		board(x, 75.0, S, 0.9, 0.5, m_white, nums[i], 0.3, Color.BLACK, 1.6)
		k.box(m_conc, Vector3(4.5, 0.35, 0.5), Vector3(x, _y(x, 72.5) + 0.25, 72.5))
	lamp(20.0, 76.5, PI); lamp(60.0, 76.5, PI)
	banner(80.0, 24.0, S, 3.4, 1.3, "azs", 2.0)
	fire_shield(74.0, 23.0, S)
	fence(36.0, 21.0, 74.0, 21.0); fence(36.0, 31.5, 74.0, 31.5); fence(36.0, 21.0, 36.0, 31.5); fence(74.0, 21.0, 74.0, 31.5)
	k.build(self)
