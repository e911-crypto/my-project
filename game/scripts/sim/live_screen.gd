class_name LiveScreen
extends Control
## Экраны в кабинах: монитор экскаватора, экран бурения и уровнемер станка, щиток автогрейдера, радиостанция, магнитола.
## Рисуются на отдельный холст четыре раза в секунду и только у той машины, рядом с которой камера; все числа — из состояния машины.

const PX: float = 3600.0                  ## точек холста на метр экрана
const INK: Color = Color(0.86, 0.93, 0.95)
const DIM: Color = Color(0.42, 0.52, 0.56)
static var _off: StandardMaterial3D
var d: LiveDash
var page: String = ""
var hist: PackedFloat32Array = PackedFloat32Array()      ## скорость бурения по глубине, шаг 0,25 м
var _dp: float = 0.0
var _rate: float = 0.0
var _tt: float = 0.0
var _vp: SubViewport
var _mt: StandardMaterial3D
var _mi: MeshInstance3D

## Погашенный экран: тёмное стекло
static func off() -> StandardMaterial3D:
	if _off == null:
		_off = StandardMaterial3D.new()
		_off.albedo_color = Color(0.012, 0.014, 0.016)
		_off.roughness = 0.12
	return _off

static func make(m: MeshInstance3D, dash: LiveDash) -> LiveScreen:
	var s: LiveScreen = LiveScreen.new()
	s.d = dash
	s._mi = m
	s.page = str(m.get_meta("screen"))
	var q: Vector2 = (m.mesh as QuadMesh).size
	var k: float = clampf(1024.0 / (q.x * PX), 0.0, 1.0) * PX if q.x > 0.15 else PX * 1.4
	s._vp = SubViewport.new()
	s._vp.size = Vector2i(int(q.x * k) / 4 * 4, int(q.y * k) / 4 * 4)
	s._vp.disable_3d = true
	s._vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	s.size = Vector2(s._vp.size)
	s._vp.add_child(s)
	dash.add_child(s._vp)
	s._mt = StandardMaterial3D.new()
	s._mt.albedo_color = Color(0.012, 0.014, 0.016)
	s._mt.roughness = 0.14
	s._mt.emission_enabled = true
	s._mt.emission = Color.BLACK
	s._mt.emission_operator = BaseMaterial3D.EMISSION_OP_ADD
	s._mt.emission_texture = s._vp.get_texture()
	return s

## Питание есть — экран светится; яркость днём выше, ночью приглушена
func show_it(on: bool) -> void:
	if not on:
		_mi.material_override = off()
		_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	var e: EnvironmentCtrl = G.world.env_ctrl
	_mt.emission_energy_multiplier = lerpf(0.10, 0.85, clampf(e.daylight * 1.2, 0.0, 1.0))
	_mi.material_override = _mt
	queue_redraw()
	_vp.render_target_update_mode = SubViewport.UPDATE_ONCE

## Ход бурения запоминается, даже когда на экран никто не смотрит
func watch(dt: float) -> void:
	if page != "drill":
		return
	var h: float = float(d.v.call("depth"))
	_tt += dt
	if h < _dp - 2.0 and h < 0.2:
		hist.clear()
		_dp = 0.0
	if h > _dp + 0.25:
		_rate = (h - _dp) / maxf(_tt, 0.01) * 3600.0
		while hist.size() < int(h / 0.25):
			hist.append(_rate)
		_dp = h
		_tt = 0.0

func _t(p: Vector2, s: String, z: float, c: Color = INK, al: int = 0) -> void:
	var f: Font = ThemeDB.fallback_font
	var w: float = f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(z)).x
	draw_string(f, p - Vector2(w * 0.5 * al, -z * 0.36), s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(z), c)

static func num(a: float, n: int = 1) -> String:
	return String.num(a, n).pad_decimals(n).replace(".", ",")

static func clock() -> String:
	var m: int = int(G.minutes) + G.start_hour * 60
	return "%02d:%02d" % [(m / 60) % 24, m % 60]

## Дуговая шкала: k — доля, цвет рабочей зоны зелёный, край красный
func _arc(c: Vector2, r: float, k: float, name_: String, val: String, hot: float = 0.88) -> void:
	draw_arc(c, r, deg_to_rad(150), deg_to_rad(390), 48, Color(0.12, 0.17, 0.19), r * 0.20, true)
	draw_arc(c, r, deg_to_rad(150), deg_to_rad(150.0 + 240.0 * clampf(k, 0.01, 1.0)), 48, Color(0.86, 0.20, 0.13) if k > hot else Color(0.24, 0.74, 0.36), r * 0.20, true)
	draw_arc(c, r * 1.16, deg_to_rad(150.0 + 240.0 * hot), deg_to_rad(390), 24, Color(0.80, 0.18, 0.12), r * 0.05, true)
	for i: int in 9:
		var a: float = deg_to_rad(150.0 + i * 30.0)
		draw_line(c + Vector2.from_angle(a) * r * 0.78, c + Vector2.from_angle(a) * r * 0.88, DIM, r * 0.03, true)
	_t(c, val, r * 0.46, INK, 1)
	_t(c + Vector2(0, r * 0.78), name_, r * 0.27, DIM, 1)

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.018, 0.030, 0.036))
	match page:
		"monitor":
			_monitor()
		"drill":
			_drill()
		"level":
			_level()
		"grader":
			_grader()
		"radio":
			_radio()
		"led":
			_led()
		"tuner":
			_tuner()
		"trip":
			_trip()
		"media":
			_media()
		"clock":
			_t(size * 0.5, clock(), size.y * 0.92, Color(0.45, 0.80, 1.0), 1)
		"climate":
			_climate()
		"l200_trip", "l200_media", "l200_climate":
			LiveScreenL200.draw(self)

func _head(title: String) -> void:
	var h: float = size.y * 0.115
	draw_rect(Rect2(0, 0, size.x, h), Color(0.07, 0.17, 0.23))
	_t(Vector2(h * 0.35, h * 0.5), title, h * 0.56)
	_t(Vector2(size.x - h * 1.1, h * 0.5), clock(), h * 0.60, INK, 1)

func _monitor() -> void:
	var v: Node3D = d.v
	var s: Vector2 = size
	_head("%s   №%s" % [str(v.get("model_name")), str(v.get("number"))])
	var e: Vector2 = d.engine()
	var fuel: float = float(v.get("fuel"))
	_arc(Vector2(s.x * 0.18, s.y * 0.40), s.y * 0.17, (d.temp - 20.0) / 90.0, "ОЖ, °C", "%d" % int(d.temp), 0.92)
	_arc(Vector2(s.x * 0.50, s.y * 0.40), s.y * 0.17, (d.gear - 20.0) / 85.0, "МАСЛО, °C", "%d" % int(d.gear), 0.92)
	var fk: float = clampf(fuel / float(v.get("fuel_cap")), 0.0, 1.0)
	_arc(Vector2(s.x * 0.82, s.y * 0.40), s.y * 0.17, fk, "ТОПЛИВО, л", "%d" % int(fuel), 2.0)
	var y: float = s.y * 0.72
	_t(Vector2(s.x * 0.05, y), "ДВИГАТЕЛЬ", s.y * 0.050, DIM)
	_t(Vector2(s.x * 0.05, y + s.y * 0.085), "%d об/мин" % int(e.y * 1800.0), s.y * 0.080)
	_t(Vector2(s.x * 0.40, y), "НАГРУЗКА", s.y * 0.050, DIM)
	draw_rect(Rect2(s.x * 0.40, y + s.y * 0.055, s.x * 0.22, s.y * 0.055), Color(0.12, 0.17, 0.19))
	draw_rect(Rect2(s.x * 0.40, y + s.y * 0.055, s.x * 0.22 * clampf(e.x, 0.0, 1.0), s.y * 0.055), Color(0.92, 0.66, 0.16))
	_t(Vector2(s.x * 0.70, y), "МОТОЧАСЫ", s.y * 0.050, DIM)
	_t(Vector2(s.x * 0.70, y + s.y * 0.085), num(float(v.get("engine_hours"))), s.y * 0.080)
	draw_line(Vector2(0, s.y * 0.885), Vector2(s.x, s.y * 0.885), Color(0.10, 0.20, 0.25), 3.0)
	_t(Vector2(s.x * 0.05, s.y * 0.94), "РЕЖИМ P" if e.x > 0.35 else "РЕЖИМ E", s.y * 0.062, Color(0.92, 0.72, 0.20))
	_t(Vector2(s.x * 0.95, s.y * 0.94), "КОВШ %s т" % num(float(v.get("bucket_t"))), s.y * 0.062, INK, 2)

func _drill() -> void:
	var v: Node3D = d.v
	var s: Vector2 = size
	var e: Vector2 = d.engine()
	var h: float = float(v.call("depth"))
	var plan: float = float(v.get("plan"))
	var on: bool = v.get("drilling") == true
	_head("БУРЕНИЕ   %s   СКВ. №%d" % [str(v.get("number")), int(v.get("holes_done")) + 1])
	# колонка скважины: забой опускается вместе с долотом
	var x: float = s.x * 0.10
	var y0: float = s.y * 0.20
	var y1: float = s.y * 0.90
	draw_rect(Rect2(x - s.x * 0.045, y0, s.x * 0.09, y1 - y0), Color(0.23, 0.19, 0.15))
	var yb: float = lerpf(y0, y1, clampf(h / plan, 0.0, 1.0))
	draw_rect(Rect2(x - s.x * 0.022, y0, s.x * 0.044, yb - y0), Color(0.02, 0.03, 0.03))
	draw_rect(Rect2(x - s.x * 0.010, y0 - s.y * 0.03, s.x * 0.020, yb - y0 + s.y * 0.01), Color(0.55, 0.58, 0.60))
	draw_colored_polygon(PackedVector2Array([Vector2(x - s.x * 0.022, yb - s.y * 0.03), Vector2(x + s.x * 0.022, yb - s.y * 0.03), Vector2(x, yb)]), Color(0.92, 0.66, 0.16))
	_t(Vector2(s.x * 0.20, s.y * 0.20), "ГЛУБИНА, м", s.y * 0.050, DIM)
	_t(Vector2(s.x * 0.20, s.y * 0.31), num(h, 2), s.y * 0.150)
	_t(Vector2(s.x * 0.20, s.y * 0.42), "проект %s" % num(plan), s.y * 0.055, DIM)
	_t(Vector2(s.x * 0.20, s.y * 0.54), "СКОРОСТЬ, м/ч", s.y * 0.050, DIM)
	_t(Vector2(s.x * 0.20, s.y * 0.62), num(_rate if on else 0.0, 0), s.y * 0.095)
	_t(Vector2(s.x * 0.20, s.y * 0.74), "ВРАЩЕНИЕ, об/мин", s.y * 0.050, DIM)
	_t(Vector2(s.x * 0.20, s.y * 0.82), "%d" % int(e.y * 95.0 if on else 0.0), s.y * 0.095)
	# график скорости по глубине: крепкие прослои видны провалами
	var g: Rect2 = Rect2(s.x * 0.52, s.y * 0.20, s.x * 0.44, s.y * 0.42)
	draw_rect(g, Color(0.03, 0.05, 0.06))
	for i: int in 5:
		draw_line(Vector2(g.position.x, g.position.y + g.size.y * i / 4.0), Vector2(g.end.x, g.position.y + g.size.y * i / 4.0), Color(0.10, 0.15, 0.17), 2.0)
	var P: PackedVector2Array = PackedVector2Array()
	for i: int in hist.size():
		P.append(Vector2(g.position.x + g.size.x * minf(i * 0.25 / plan, 1.0), g.end.y - g.size.y * clampf(hist[i] / 220.0, 0.0, 1.0)))
	if P.size() > 1:
		draw_polyline(P, Color(0.30, 0.82, 0.42), 4.0, true)
	_t(g.position + Vector2(10, 22), "м/ч по глубине", s.y * 0.042, DIM)
	_t(Vector2(s.x * 0.52, s.y * 0.70), "ОСЕВОЕ УСИЛИЕ, кН", s.y * 0.050, DIM)
	_t(Vector2(s.x * 0.52, s.y * 0.78), "%d" % int(210.0 * e.x if on else 0.0), s.y * 0.085)
	_t(Vector2(s.x * 0.52, s.y * 0.90), str(v.get("status_text")).left(34), s.y * 0.052, Color(0.92, 0.72, 0.20))

## Уровнемер: пузырёк показывает настоящий крен и дифферент платформы
func _level() -> void:
	var b: Basis = d.v.global_transform.basis
	var rx: float = rad_to_deg(asin(clampf(b.x.y, -1.0, 1.0)))
	var rz: float = rad_to_deg(asin(clampf(b.z.y, -1.0, 1.0)))
	var c: Vector2 = Vector2(size.x * 0.33, size.y * 0.56)
	var r: float = size.y * 0.34
	_head("УРОВЕНЬ")
	for i: int in 3:
		draw_arc(c, r * (i + 1) / 3.0, 0.0, TAU, 64, Color(0.20, 0.34, 0.38), 3.0, true)
	draw_line(c - Vector2(r, 0), c + Vector2(r, 0), Color(0.20, 0.34, 0.38), 2.0)
	draw_line(c - Vector2(0, r), c + Vector2(0, r), Color(0.20, 0.34, 0.38), 2.0)
	var q: Vector2 = Vector2(rx, -rz) / 6.0
	if q.length() > 1.0:
		q = q.normalized()
	draw_circle(c + q * r, r * 0.13, Color(0.30, 0.82, 0.42) if q.length() < 0.35 else Color(0.90, 0.50, 0.12))
	_t(Vector2(size.x * 0.66, size.y * 0.34), "КРЕН", size.y * 0.070, DIM)
	_t(Vector2(size.x * 0.66, size.y * 0.46), num(rx) + "°", size.y * 0.125)
	_t(Vector2(size.x * 0.66, size.y * 0.66), "ДИФФЕРЕНТ", size.y * 0.070, DIM)
	_t(Vector2(size.x * 0.66, size.y * 0.78), num(rz) + "°", size.y * 0.125)

## Щиток автогрейдера: шкалы — стрелочные, под ними строка с числами
func _grader() -> void:
	var s: Vector2 = size
	draw_rect(Rect2(0, s.y * 0.76, s.x, s.y * 0.24), Color(0.05, 0.10, 0.12))
	var km: float = absf(float(d.v.call("speed"))) * 3.6 if d.v.has_method("speed") else 0.0
	_t(Vector2(s.x * 0.04, s.y * 0.88), "%s ч" % num(float(d.v.get("engine_hours"))), s.y * 0.13)
	_t(Vector2(s.x * 0.50, s.y * 0.88), "%s км/ч" % num(km), s.y * 0.15, Color(0.92, 0.72, 0.20), 1)
	_t(Vector2(s.x * 0.96, s.y * 0.88), clock(), s.y * 0.14, INK, 2)

func _radio() -> void:      # жидкокристаллический экран рации: тёмные знаки на янтарном
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.85, 0.40, 0.08))
	var ch: String = {"drill": "2 БУР", "excavator": "1 ГОРН", "dozer": "1 ГОРН", "haul": "1 ГОРН"}.get(str(d.v.get("kind")), "3 ВСПОМ")
	_t(Vector2(size.x * 0.05, size.y * 0.5), ch, size.y * 0.66, Color(0.06, 0.02, 0.0))
	_t(Vector2(size.x * 0.96, size.y * 0.5), clock(), size.y * 0.48, Color(0.06, 0.02, 0.0), 2)

func _tuner() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.05, 0.10))
	_t(Vector2(size.x * 0.04, size.y * 0.5), "FM1 102,4", size.y * 0.70, Color(0.35, 0.72, 1.0))
	_t(Vector2(size.x * 0.96, size.y * 0.5), clock(), size.y * 0.70, Color(0.35, 0.72, 1.0), 2)

## Бортовой компьютер легковой машины: часы, температура за бортом, запас хода, общий пробег
func _trip() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.004, 0.012, 0.016))
	var s: Vector2 = size
	var c: Color = Color(0.62, 0.90, 0.86)
	var o: float = float(d.v.get("odometer")) if d.v.get("odometer") != null else 0.0
	var f: float = float(d.v.get("fuel")) if d.v.get("fuel") != null else 0.0
	_t(Vector2(s.x * 0.50, s.y * 0.15), clock(), s.y * 0.24, c, 1)
	draw_line(Vector2(s.x * 0.06, s.y * 0.30), Vector2(s.x * 0.94, s.y * 0.30), c * 0.45, 2.0)
	var L: Array = [["за бортом", "%+d °C" % int(roundf(G.world.env_ctrl.temp))], ["запас хода", "%d км" % (int(f / 0.135 / 10.0) * 10)], ["пробег", "%06d" % int(float(abs(hash(d.v.get("number"))) % 60000) + 18000.0 + o)]]
	for i: int in 3:
		_t(Vector2(s.x * 0.06, s.y * (0.41 + i * 0.22)), L[i][0], s.y * 0.080, c * 0.62)
		_t(Vector2(s.x * 0.94, s.y * (0.50 + i * 0.22)), L[i][1], s.y * 0.135, c, 2)

## Климат-контроль: летом заданы 22 °C, на морозе — 24 °C; скорость вентилятора — по разнице с улицей
func _climate() -> void:
	var c: Color = Color(0.70, 0.90, 1.0)
	var o: float = G.world.env_ctrl.temp
	var w: float = 24.0 if o < 5.0 else 22.0
	var f: int = clampi(int(absf(o - w) / 6.0) + 1, 1, 6)
	_t(Vector2(size.x * 0.03, size.y * 0.5), "%d.0°" % int(w), size.y * 0.78, c)
	_t(Vector2(size.x * 0.97, size.y * 0.5), "%+d°" % int(roundf(o)), size.y * 0.62, c * 0.8, 2)
	for i: int in 6:
		var h: float = size.y * (0.22 + 0.10 * i)
		draw_rect(Rect2(size.x * (0.40 + 0.036 * i), size.y * 0.86 - h, size.x * 0.022, h), c if i < f else c * 0.18)

## Магнитола с большим экраном: станция, громкость, часы, погода
func _media() -> void:
	var s: Vector2 = size
	draw_rect(Rect2(Vector2.ZERO, s), Color(0.012, 0.022, 0.040))
	draw_rect(Rect2(0, 0, s.x, s.y * 0.14), Color(0.03, 0.06, 0.11))
	_t(Vector2(s.x * 0.03, s.y * 0.07), "FM 1", s.y * 0.075, DIM)
	_t(Vector2(s.x * 0.50, s.y * 0.07), clock(), s.y * 0.085, INK, 1)
	_t(Vector2(s.x * 0.97, s.y * 0.07), "%+d °C" % int(roundf(G.world.env_ctrl.temp)), s.y * 0.075, INK, 2)
	_t(Vector2(s.x * 0.50, s.y * 0.33), "102,4 МГц", s.y * 0.20, Color(0.55, 0.80, 1.0), 1)
	for i: int in 41:      # шкала станций
		var x: float = s.x * (0.08 + 0.84 * i / 40.0)
		draw_line(Vector2(x, s.y * (0.50 if i % 5 == 0 else 0.53)), Vector2(x, s.y * 0.57), DIM, 2.0)
	draw_line(Vector2(s.x * 0.61, s.y * 0.475), Vector2(s.x * 0.61, s.y * 0.60), Color(0.95, 0.35, 0.10), 5.0)
	var W: Array = ["88,1", "95,7", "99,3", "102,4", "104,8", "107,2"]
	for i: int in 6:
		var r: Rect2 = Rect2(s.x * (0.03 + 0.158 * i), s.y * 0.67, s.x * 0.148, s.y * 0.13)
		draw_rect(r, Color(0.10, 0.24, 0.42) if i == 3 else Color(0.045, 0.080, 0.135))
		_t(r.get_center(), W[i], s.y * 0.070, INK, 1)
	var B: Array = ["радио", "USB", "телефон", "звук", "настройки"]
	for i: int in 5:
		var r2: Rect2 = Rect2(s.x * (0.03 + 0.1896 * i), s.y * 0.84, s.x * 0.178, s.y * 0.125)
		draw_rect(r2, Color(0.06, 0.12, 0.20))
		_t(r2.get_center(), B[i], s.y * 0.060, INK if i == 0 else DIM, 1)

const SEG: Array[int] = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F]      ## семисегментные цифры: биты a…g

## Светодиодное табло: время и температура за бортом поочерёдно, погашенные сегменты чуть видны
func _led() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.035, 0.002, 0.002))
	var c: String = clock()
	var out: bool = int(Time.get_ticks_msec() / 6000.0) % 2 == 1
	if out:
		c = "%3d" % int(roundf(G.world.env_ctrl.temp)) + "°"
	var h: float = size.y * 0.72
	var w: float = h * 0.50
	var x: float = size.x * 0.5 - w * 2.9
	for i: int in 4:
		var ch: String = c.replace(":", "").rpad(4).substr(i, 1)
		var m: int = SEG[ch.to_int()] if ch.is_valid_int() else (0x40 if ch == "-" else 0x63 if ch == "°" else 0)
		_digit(Vector2(x, size.y * 0.14), w, h, m)
		x += w * (1.75 if i == 1 else 1.36)
	if not out:
		for y: float in [0.36, 0.64]:
			draw_circle(Vector2(size.x * 0.5 - w * 0.02, size.y * y), h * 0.055, Color(1.0, 0.10, 0.05))

func _digit(o: Vector2, w: float, h: float, m: int) -> void:
	var t: float = h * 0.105
	var g: float = t * 0.62
	var L: Array = [[Vector2(g, 0), Vector2(w - g, 0)], [Vector2(w, g), Vector2(w, h * 0.5 - g)], [Vector2(w, h * 0.5 + g), Vector2(w, h - g)], [Vector2(g, h), Vector2(w - g, h)],
		[Vector2(0, h * 0.5 + g), Vector2(0, h - g)], [Vector2(0, g), Vector2(0, h * 0.5 - g)], [Vector2(g, h * 0.5), Vector2(w - g, h * 0.5)]]
	for i: int in 7:
		var k: float = h * 0.10      # наклон знаков
		var a: Vector2 = L[i][0]
		var b: Vector2 = L[i][1]
		draw_line(o + a + Vector2(k * (1.0 - a.y / h), 0), o + b + Vector2(k * (1.0 - b.y / h), 0), Color(1.0, 0.10, 0.05) if m >> i & 1 else Color(0.10, 0.006, 0.005), t)
