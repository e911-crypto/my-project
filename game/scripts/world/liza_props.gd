class_name LizaProps
extends RefCounted
## Предметы в руках и на столе диспетчера: носимая радиостанция, шариковая ручка, лист заявления.
## Рация и ручка собраны в осях кисти (в покое рука опущена: x — влево от неё, y — вверх, z — вперёд; пальцы — вниз, большой палец — вперёд).

static func _m(c: Color, rough: float, metal := 0.0, emit := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = rough; m.metallic = metal
	if emit > 0.0: m.emission_enabled = true; m.emission = c; m.emission_energy_multiplier = emit
	return m

static func _rrect(w: float, h: float, r: float, y0 := 0.0) -> PackedVector2Array:
	var p := PackedVector2Array()
	for c in [[w / 2 - r, y0 + h - r, 0.0], [-w / 2 + r, y0 + h - r, 90.0], [-w / 2 + r, y0 + r, 180.0], [w / 2 - r, y0 + r, 270.0]]:
		for k in 5: var a := deg_to_rad(float(c[2]) + 22.5 * k); p.append(Vector2(float(c[0]) + r * cos(a), float(c[1]) + r * sin(a)))
	return p

## Носимая радиостанция (корпус 58×118×34 мм): антенна, ручки канала и громкости, решётка динамика, экран, клавиша передачи сбоку,
## кнопки, клипса. Оси модели: y — вверх (антенна), z — лицевая сторона, x — ширина. Возврат — узел в осях кисти правой руки:
## задняя стенка в ладони, лицевая сторона — от ладони, антенна — в сторону большого пальца.
static func radio(tx := true) -> Node3D:
	var body := _m(Color(0.035, 0.036, 0.04), 0.55); var rub := _m(Color(0.018, 0.018, 0.02), 0.92); var knob := _m(Color(0.06, 0.06, 0.065), 0.45, 0.3)
	var grille := _m(Color(0.012, 0.012, 0.014), 0.7); var orange := _m(Color(0.9, 0.32, 0.04), 0.5); var steel := _m(Color(0.6, 0.61, 0.63), 0.3, 0.9)
	var lcd := _m(Color(0.55, 0.78, 0.62), 0.3, 0.0, 0.55); var led := _m(Color(1.0, 0.08, 0.04) if tx else Color(0.1, 0.9, 0.2), 0.3, 0.0, 2.2)
	var k := Kit.new()
	k.profile(body, _rrect(0.030, 0.118, 0.006, -0.059), 0.050, 0.0, 0.004)                      # корпус (профиль сбоку, выдавлен по ширине)
	k.box(rub, Vector3(0.0585, 0.050, 0.0345), Vector3(0, -0.030, 0))                             # резиновая накладка нижней части (аккумулятор)
	k.box(body, Vector3(0.052, 0.006, 0.030), Vector3(0, 0.0605, 0))                              # верхняя площадка
	k.cyl(rub, 0.0085, 0.0095, 0.014, Vector3(-0.017, 0.070, -0.002), Vector3.ZERO, 20)          # основание антенны
	k.cyl(rub, 0.0048, 0.0064, 0.082, Vector3(-0.017, 0.118, -0.002), Vector3.ZERO, 16)          # антенна
	k.sphere(rub, 0.0048, Vector3(-0.017, 0.159, -0.002))
	k.cyl(knob, 0.0068, 0.0072, 0.013, Vector3(0.0165, 0.0695, -0.001), Vector3.ZERO, 14)         # переключатель каналов
	k.cyl(steel, 0.0015, 0.0015, 0.0135, Vector3(0.0165 + 0.0058, 0.0695, -0.001))                # риска на ручке
	k.cyl(knob, 0.0056, 0.006, 0.010, Vector3(0.0015, 0.068, -0.001), Vector3.ZERO, 14)           # громкость
	k.cyl(orange, 0.0032, 0.0032, 0.004, Vector3(-0.004, 0.065, 0.009), Vector3.ZERO, 12)         # аварийная кнопка
	k.sphere(led, 0.0019, Vector3(0.010, 0.0635, 0.011))                                         # индикатор передачи
	for i in 8: k.box(grille, Vector3(0.034, 0.0019, 0.0012), Vector3(0, 0.046 - i * 0.0042, 0.0172))   # решётка динамика
	k.box(grille, Vector3(0.040, 0.037, 0.0006), Vector3(0, 0.0315, 0.0168))
	k.box(grille, Vector3(0.036, 0.018, 0.0010), Vector3(0, 0.001, 0.0170))                       # рамка экрана
	k.box(lcd, Vector3(0.031, 0.013, 0.0006), Vector3(0, 0.001, 0.0176))                          # экран
	for i in 3: k.box(rub, Vector3(0.009, 0.006, 0.0014), Vector3(-0.012 + i * 0.012, -0.0135, 0.0172))  # кнопки под экраном
	k.box(rub, Vector3(0.0035, 0.036, 0.015), Vector3(-0.0302, 0.022, 0.001))                     # клавиша передачи (слева)
	for i in 5: k.box(grille, Vector3(0.0042, 0.0012, 0.013), Vector3(-0.0303, 0.008 + i * 0.007, 0.001))
	for i in 2: k.box(rub, Vector3(0.003, 0.009, 0.010), Vector3(-0.0300, -0.006 - i * 0.013, 0.001))    # две кнопки под клавишей
	k.box(rub, Vector3(0.003, 0.016, 0.012), Vector3(0.0300, 0.020, 0.0))                         # заглушка разъёма гарнитуры (справа)
	k.box(body, Vector3(0.024, 0.068, 0.005), Vector3(0, -0.004, -0.0195))                        # клипса
	k.box(body, Vector3(0.024, 0.010, 0.008), Vector3(0, 0.028, -0.018))
	var mi := k.build()
	var txt := Label3D.new(); txt.text = "КАН 3"; txt.font_size = 40; txt.pixel_size = 0.00012; txt.modulate = Color(0.05, 0.1, 0.06); txt.outline_size = 0
	txt.position = Vector3(0, 0.001, 0.0181); mi.add_child(txt)
	# оси узла: x — лицевая сторона, z — верх (антенна), y — ширина; в руке узел ставится по LizaRig.RADIO_IN_HAND
	var n := Node3D.new(); n.add_child(mi)
	mi.transform = Transform3D(Basis(Vector3(0, 1, 0), Vector3(0, 0, 1), Vector3(1, 0, 0)), Vector3.ZERO)
	return n

## Шариковая ручка (длина 142 мм): корпус, резиновая накладка, металлический носик, клип, кнопка. Остриё — в начале координат,
## ручка идёт вверх по y. Возврат — узел в осях кисти правой руки (остриё у кончиков пальцев, корпус — к основанию большого пальца).
static func pen() -> Node3D:
	var blue := _m(Color(0.04, 0.10, 0.42), 0.35); var rub := _m(Color(0.03, 0.03, 0.035), 0.9); var steel := _m(Color(0.72, 0.73, 0.75), 0.25, 0.95)
	var k := Kit.new()
	k.cyl(steel, 0.0032, 0.0006, 0.012, Vector3(0, 0.006, 0), Vector3.ZERO, 14)                   # носик
	k.cyl(rub, 0.0046, 0.0034, 0.030, Vector3(0, 0.027, 0), Vector3.ZERO, 16)                     # накладка под пальцы
	k.cyl(blue, 0.0044, 0.0046, 0.088, Vector3(0, 0.086, 0), Vector3.ZERO, 16)                    # корпус
	k.cyl(steel, 0.0045, 0.0045, 0.003, Vector3(0, 0.0435, 0), Vector3.ZERO, 16)                  # кольцо
	k.cyl(steel, 0.0046, 0.0046, 0.004, Vector3(0, 0.131, 0), Vector3.ZERO, 16)
	k.cyl(steel, 0.0026, 0.0028, 0.009, Vector3(0, 0.1375, 0), Vector3.ZERO, 12)                  # кнопка
	k.box(steel, Vector3(0.0028, 0.040, 0.0012), Vector3(0, 0.110, 0.0054))                       # клип
	k.box(steel, Vector3(0.0028, 0.004, 0.003), Vector3(0, 0.129, 0.0045))
	var mi := k.build()
	var n := Node3D.new(); n.add_child(mi)
	return n

## Лист А4 с заявлением (текст печатный, подпись — от руки, не дописана). Лежит в плоскости xz; читающий сидит со стороны −z
## (верх листа — по +z, строка идёт от +x к −x). SIGN_AT — конец недописанной подписи в осях листа.
const SIGN_AT := Vector3(-0.0229, 0.0, -0.0465)
static func sheet(date_text := "5 декабря 2026 г.", signed := 0.55) -> Node3D:
	var n := Node3D.new()
	var vp := SubViewport.new(); vp.size = Vector2i(1050, 1485); vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; vp.transparent_bg = false; vp.disable_3d = true; n.add_child(vp)
	var bg := ColorRect.new(); bg.color = Color(0.965, 0.962, 0.95); bg.size = Vector2(vp.size); vp.add_child(bg)
	var ink := Color(0.08, 0.08, 0.1)
	var add := func(text: String, pos: Vector2, size: int, w := 900.0, align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
		var l := Label.new(); l.text = text; l.position = pos; l.size = Vector2(w, 10); l.add_theme_font_size_override("font_size", size); l.add_theme_color_override("font_color", ink)
		l.horizontal_alignment = align; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.add_theme_constant_override("line_spacing", 10); vp.add_child(l)
	add.call("Начальнику горного участка\nТОО «Горно-рудные технологии»\nпроект «Ёшлик-1»\nот горного диспетчера\nИвановой Елизаветы Владимировны", Vector2(560, 110), 27, 420.0)
	add.call("ЗАЯВЛЕНИЕ", Vector2(75, 430), 40, 900.0, HORIZONTAL_ALIGNMENT_CENTER)
	add.call("        Прошу предоставить мне ежегодный оплачиваемый отпуск продолжительностью 14 календарных дней с 14 декабря по 27 декабря 2026 года.", Vector2(110, 540), 29, 830.0)
	add.call("        График сменности с напарником согласован, дежурство на время отпуска передаётся горному диспетчеру второй бригады.", Vector2(110, 700), 29, 830.0)
	add.call(date_text, Vector2(110, 960), 28, 400.0)
	add.call("Иванова Е. В.", Vector2(760, 960), 28, 250.0)
	var ul := ColorRect.new(); ul.color = ink; ul.position = Vector2(520, 996); ul.size = Vector2(220, 2); vp.add_child(ul)
	add.call("(подпись)", Vector2(520, 1002), 18, 220.0, HORIZONTAL_ALIGNMENT_CENTER)
	# подпись от руки — синяя паста, выведена не до конца (signed — доля)
	var sig := Line2D.new(); sig.width = 3.2; sig.default_color = Color(0.07, 0.13, 0.5); sig.joint_mode = Line2D.LINE_JOINT_ROUND; sig.antialiased = true
	var pts := PackedVector2Array(); var total := 90
	for i in int(total * clampf(signed, 0.0, 1.0)):
		var u := float(i) / total
		pts.append(Vector2(535 + 190 * u + 16 * sin(u * 34.0) * (1.0 - 0.5 * u), 978 - 26 * absf(sin(u * 17.0)) * (1.0 - 0.6 * u) + 10 * sin(u * 5.0)))
	sig.points = pts; vp.add_child(sig)
	var mi := MeshInstance3D.new(); var q := PlaneMesh.new(); q.size = Vector2(0.210, 0.297); mi.mesh = q
	var m := StandardMaterial3D.new(); m.albedo_texture = vp.get_texture(); m.roughness = 0.85; m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	mi.material_override = m; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.rotation.y = PI; n.add_child(mi)
	return n
