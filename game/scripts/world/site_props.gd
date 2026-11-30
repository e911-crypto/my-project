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

func _y(x: float, z: float) -> float:
	return G.world.terrain.height_at(x, z)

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

var flags: Array = []        # полотнища: разворот по ветру и сила ветра для шейдера
func _process(dt: float) -> void:
	if flags.is_empty() or G.world == null or G.world.get("env_ctrl") == null: return
	var w: Vector3 = G.world.env_ctrl.wind_now
	var ws := Vector2(w.x, w.z).length()
	for f in flags:
		var mi: MeshInstance3D = f.mi
		if ws > 0.3:
			var tgt := atan2(-w.z, w.x) + sin(Time.get_ticks_msec() * 0.0007 + float(f.yaw)) * 0.12 / maxf(1.0, ws * 0.3)   # полотнище по ветру, рыскает на порывах
			f.yaw = lerp_angle(float(f.yaw), tgt, minf(1.0, dt * 1.2))
		mi.rotation.y = float(f.yaw)
		f.ws = lerpf(float(f.ws), ws, minf(1.0, dt * 2.0))
		mi.set_instance_shader_parameter("wind_s", f.ws)

## Флагшток с полотнищем (флаг предприятия — с логотипом)
func flag(x: float, z: float, cloth: Material, logo := false, caption := "") -> void:
	var y := _y(x, z)
	k.cyl(m_conc, 0.3, 0.35, 0.3, Vector3(x, y + 0.15, z), Vector3.ZERO, 10)
	k.cyl(M.steel_light, 0.045, 0.07, 9.0, Vector3(x, y + 4.5, z), Vector3.ZERO, 8)
	k.sphere(m_yel, 0.09, Vector3(x, y + 9.05, z))
	# полотнище — ткань с физикой ветра (шейдер flag): рисунок (цвет, логотип или надпись) — на самой ткани
	var col: Color = (cloth as BaseMaterial3D).albedo_color if cloth is BaseMaterial3D else Color.WHITE
	var vp := SubViewport.new(); vp.size = Vector2i(512, 312); vp.render_target_update_mode = SubViewport.UPDATE_ONCE; vp.transparent_bg = false
	var bg := ColorRect.new(); bg.color = col; bg.size = Vector2(512, 312); vp.add_child(bg)
	if logo and ResourceLoader.exists("res://assets/logo.jpg"):
		var tr := TextureRect.new(); tr.texture = load("res://assets/logo.jpg"); tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; tr.position = Vector2(56, 40); tr.size = Vector2(400, 232); vp.add_child(tr)
	elif caption != "":
		var lb := Label.new(); lb.text = caption; lb.add_theme_font_size_override("font_size", 46); lb.add_theme_color_override("font_color", Color.WHITE)
		lb.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; lb.vertical_alignment = VERTICAL_ALIGNMENT_CENTER; lb.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		lb.position = Vector2(24, 20); lb.size = Vector2(464, 272); vp.add_child(lb)
	add_child(vp)
	var q := QuadMesh.new(); q.size = Vector2(1.8, 1.1); q.subdivide_width = 28; q.subdivide_depth = 16; q.center_offset = Vector3(0.9, 0, 0)
	var fm := ShaderMaterial.new(); fm.shader = load("res://shaders/flag.gdshader"); fm.set_shader_parameter("flag_tex", vp.get_texture())
	fm.set_shader_parameter("L", 1.8); fm.set_shader_parameter("H", 1.1)
	var mi := MeshInstance3D.new(); mi.mesh = q; mi.material_override = fm; mi.position = Vector3(x + 0.05, y + 8.3, z)
	mi.set_instance_shader_parameter("phase", randf() * 10.0); add_child(mi)
	flags.append({"mi": mi, "yaw": 0.12, "ws": 3.0})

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
	board(338.0, 149.5, -PI / 2, 5.0, 1.6, m_blue, "ТОО «Горно-рудные технологии»\nПроект «Ёшлик-1»", 0.3)
	rsign(338.0, 133.0, -PI / 2, "stop"); rsign(332.0, 133.0, -PI / 2, "info", "Предъяви пропуск")
	rsign(326.0, 133.0, -PI / 2, "speed", "20")
	board(318.0, 149.5, S, 4.2, 1.4, m_green, "Безопасность — прежде всего!\nНулевой травматизм — наша цель", 0.2)
	# --- внутренняя дорога: освещение, знаки, переходы ---
	for x in range(110, 340, 28): lamp(float(x), 147.2, PI)
	for x in [118.0, 205.0, 300.0]: rsign(x, 133.2, PI / 2, "speed", "20")
	for x in [170.0, 248.0]:
		zebra(x, 134.5, 145.5); rsign(x - 2.5, 146.8, PI / 2, "cross"); rsign(x + 2.5, 133.2, -PI / 2, "cross")
	# --- площадь перед АБК: флаги, стенды, скамейки, урны ---
	flag(152.0, 159.0, m_white, true); flag(155.0, 159.0, m_blue, false, "ЁШЛИК-1"); flag(158.0, 159.0, m_green, false, "Безопасный труд")
	board(186.5, 160.5, S, 2.6, 1.7, m_white, "ПОЛИТИКА\nв области охраны труда,\nпромышленной безопасности\nи охраны окружающей среды", 0.15, Color(0.1, 0.2, 0.45))
	board(189.6, 160.5, S, 2.6, 1.7, m_white, "ЭКРАН БЕЗОПАСНОСТИ\nДней без происшествий: 0\nРекорд: 0", 0.17, Color(0.1, 0.4, 0.2))
	board(183.4, 160.5, S, 2.6, 1.7, m_white, "ИНФОРМАЦИЯ\nГрафик смен · Приказы\nПлан эвакуации\nТелефоны экстренных служб", 0.15, Color(0.15, 0.15, 0.15))
	for x in [163.0, 177.0]: bench(x, 160.2, S);
	bin(165.0, 160.4); bin(175.0, 160.4); bin(196.0, 162.5); bin(236.5, 160.5); bin(219.0, 160.5)
	bench(215.0, 160.2, S); bench(222.0, 160.2, S)
	rsign(104.5, 147.5, S, "park", "Служебный транспорт")
	for st in G.world._lots.lv.stalls: wheel_stop(st[0], 160.3)
	# курилка у столовой — на удалении от входа
	board(243.0, 158.0, S, 1.5, 0.5, m_white, "Место для курения", 0.13, Color.BLACK, 2.0)
	bench(243.0, 159.5, S); bin(244.6, 159.3, m_red)
	board(250.0, 153.2, S, 2.2, 1.0, m_white, "РАСПИСАНИЕ ВАХТОВОГО ТРАНСПОРТА\nДень 07:15 · Ночь 19:15", 0.11, Color.BLACK, 1.0)
	# --- городок «Ш» ---
	for x in [262.0, 275.0, 300.0, 312.0]: bench(x, 153.8, 0.0)
	for x in [268.0, 306.0]: bin(x, 153.8)
	board(287.0, 152.6, S, 3.6, 1.2, m_blue, "Вахтовый городок\nТишина с 21:00 до 07:00 · Курить в отведённых местах", 0.14)
	fence(236.0, 153.0, 236.0, 246.0); fence(338.0, 153.0, 338.0, 246.0); fence(236.0, 246.0, 338.0, 246.0)
	# --- магистраль и ремонтная зона ---
	board(110.5, -18.0, -PI / 2, 5.0, 2.0, m_yel, "ВНИМАНИЕ! ВЫЕЗД КАРЬЕРНОЙ ТЕХНИКИ\nПреимущество — у гружёного самосвала", 0.24, Color.BLACK, 2.5)
	rsign(108.5, 28.0, -PI / 2, "speed", "20"); rsign(81.5, 100.0, PI / 2, "speed", "20")
	rsign(108.5, 48.0, -PI / 2, "warn", "Выезд спецтехники")
	# указатель направлений у развилки
	board(112.0, 122.0, -PI / 2, 2.8, 2.0, m_blue, "Прямо — карьер, АЗС\nНаправо — РМУ, склад\nНалево — АБК, столовая,\nгородок, КПП", 0.19)
	# площадка РМУ
	board(120.0, 93.5, S, 3.2, 1.2, m_green, "Работай безопасно!\nНе уверен — не начинай", 0.17, Color.WHITE, 2.4)
	fire_shield(156.5, 88.6, S); fire_shield(159.5, 91.6, S)
	rsign(133.0, 68.5, S, "info", "Пост ТО"); rsign(124.5, 88.0, S, "warn", "Работает кран")
	board(197.5, 91.6, S, 1.6, 0.9, m_red, "ОГНЕОПАСНО\nКурить запрещено", 0.13, Color.WHITE, 1.9)
	bin(155.0, 88.5); bin(161.5, 91.5); bench(122.5, 88.6, S)
	rsign(108.5, 51.5, PI / 2, "park", "Спецтехника")
	for st in G.world._lots.heavy.stalls: wheel_stop(st[0], 38.2)
	board(190.0, 127.5, S, 3.4, 1.0, m_white, "Площадка временного хранения отходов\nРаздельный сбор · Ответственный: механик РМУ", 0.12, Color.BLACK, 1.6)
	for x in range(120, 200, 26): lamp(float(x), 69.5, 0.0)
	lamp(108.5, 20.0, -PI / 2); lamp(108.5, 80.0, -PI / 2); lamp(108.5, 125.0, -PI / 2)
	# --- линия готовности самосвалов и АЗС ---
	board(-2.0, 75.5, PI / 2, 4.0, 1.4, m_yel, "ЛИНИЯ ГОТОВНОСТИ\nОсмотр и ЕО перед выездом обязательны", 0.2, Color.BLACK, 2.2)
	var nums := ["715", "716", "717", "718", "719", "720", "721", "722", "723", "724"]
	for i in 10:
		var x := 6.0 + i * 8.0
		board(x, 75.0, S, 0.9, 0.5, m_white, nums[i], 0.3, Color.BLACK, 1.6)
		k.box(m_conc, Vector3(4.5, 0.35, 0.5), Vector3(x, _y(x, 72.5) + 0.25, 72.5))
	lamp(20.0, 76.5, PI); lamp(60.0, 76.5, PI)
	board(80.0, 24.0, S, 3.4, 1.3, m_red, "АЗС · Заглуши двигатель\nКурение и открытый огонь ЗАПРЕЩЕНЫ", 0.16, Color.WHITE, 2.0)
	fire_shield(74.0, 23.0, S)
	fence(36.0, 21.0, 74.0, 21.0); fence(36.0, 31.5, 74.0, 31.5); fence(36.0, 21.0, 36.0, 31.5); fence(74.0, 21.0, 74.0, 31.5)
	k.build(self)
