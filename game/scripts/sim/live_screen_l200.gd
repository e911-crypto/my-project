class_name LiveScreenL200
extends RefCounted
## Экраны Mitsubishi L200: щиток между шкалами (привод, температура, топливо, передача, пробег), магнитола с красными вкладками, красный климат-контроль.
## Вид — по снимкам салона; значения берутся у самой машины и погоды.
const RED: Color = Color(0.95, 0.10, 0.06)
const WHT: Color = Color(0.93, 0.95, 0.96)

static func draw(s: LiveScreen) -> void:
	match s.page:
		"l200_trip":
			_trip(s)
		"l200_media":
			_media(s)
		"l200_climate":
			_climate(s)

static func _of(s: LiveScreen, nm: String, d: float) -> float:
	var x: Variant = s.d.v.get(nm)
	return float(x) if x != null else d

static func _trip(s: LiveScreen) -> void:
	var z: Vector2 = s.size
	var w: float = z.x
	s.draw_rect(Rect2(Vector2.ZERO, z), Color(0.004, 0.005, 0.007))
	var low: bool = absf(float(s.d.v.call("speed"))) < 2.0 and G.world.env_ctrl.snow_cover > 0.15      # полный привод включают на снегу
	s.draw_rect(Rect2(w * 0.06, z.y * 0.045, w * 0.34, z.y * 0.055), WHT)
	s._t(Vector2(w * 0.23, z.y * 0.073), "4H" if low else "2H", z.y * 0.046, Color(0.02, 0.02, 0.03), 1)
	s._t(Vector2(w * 0.94, z.y * 0.073), LiveScreen.clock(), z.y * 0.056, WHT, 2)
	for i: int in 9:      # сетка перспективы над и под схемой привода
		var x0: float = w * (0.10 + 0.10 * i)
		s.draw_line(Vector2(x0, z.y * 0.16), Vector2(w * 0.5 + (x0 - w * 0.5) * 0.62, z.y * 0.225), Color(0.05, 0.24, 0.20), 1.0)
		s.draw_line(Vector2(w * 0.5 + (x0 - w * 0.5) * 0.62, z.y * 0.555), Vector2(x0, z.y * 0.62), Color(0.05, 0.24, 0.20), 1.0)
	var gr: Color = Color(0.35, 0.86, 0.22)
	for e: Array in [[0.285, 0.20, low], [0.480, 0.28, true]]:      # колёса и мосты: ведущие — зелёные
		var y: float = z.y * float(e[0])
		var a: float = w * float(e[1])
		s.draw_line(Vector2(w * 0.5 - a, y), Vector2(w * 0.5 + a, y), Color(0.62, 0.65, 0.68), 5.0)
		s.draw_circle(Vector2(w * 0.5, y), w * 0.040, Color(0.62, 0.65, 0.68))
		for k: float in [-1.0, 1.0]:
			s.draw_rect(Rect2(w * 0.5 + k * a - w * 0.052, y - z.y * 0.040, w * 0.104, z.y * 0.080), gr if e[2] else Color(0.40, 0.42, 0.44))
	s.draw_line(Vector2(w * 0.5, z.y * 0.285), Vector2(w * 0.5, z.y * 0.48), Color(0.62, 0.65, 0.68), 6.0)
	s.draw_rect(Rect2(w * 0.42, z.y * 0.345, w * 0.16, z.y * 0.050), Color(0.95, 0.62, 0.08))
	var t: float = clampf((s.d.temp - 40.0) / 80.0, 0.03, 1.0)
	var f: float = clampf(_of(s, "fuel", 40.0) / maxf(_of(s, "fuel_cap", 75.0), 1.0), 0.0, 1.0)
	for e: Array in [[0.08, t, "H", "C"], [0.80, f, "F", "E"]]:      # столбики температуры и топлива
		var x: float = w * float(e[0])
		s.draw_rect(Rect2(x, z.y * 0.68, w * 0.11, z.y * 0.17), Color(0.10, 0.11, 0.13), false, 2.0)
		s.draw_rect(Rect2(x + 3.0, z.y * (0.85 - 0.17 * float(e[1])), w * 0.11 - 6.0, z.y * 0.17 * float(e[1])), Color(0.36, 0.48, 0.96) if float(e[1]) > 0.12 or e[2] == "H" else Color(0.95, 0.62, 0.08))
		var side: float = x + w * 0.17 if x < w * 0.5 else x - w * 0.06
		s._t(Vector2(side, z.y * 0.70), e[2], z.y * 0.046, WHT, 1)
		s._t(Vector2(side, z.y * 0.835), e[3], z.y * 0.046, WHT, 1)
	var sp: float = float(s.d.v.call("speed"))
	s._t(Vector2(w * 0.5, z.y * 0.73), "P" if absf(sp) < 0.05 else ("D" if sp > 0.0 else "R"), z.y * 0.115, WHT, 1)
	s._t(Vector2(w * 0.05, z.y * 0.93), "%06d" % int(float(abs(hash(s.d.v.get("number"))) % 60000) + 18000.0 + _of(s, "odometer", 0.0) / 1000.0), z.y * 0.056, WHT)
	s._t(Vector2(w * 0.95, z.y * 0.93), "%+d°C" % int(roundf(G.world.env_ctrl.temp)), z.y * 0.056, WHT, 2)

static func _media(s: LiveScreen) -> void:
	var z: Vector2 = s.size
	s.draw_rect(Rect2(Vector2.ZERO, z), Color(0.006, 0.006, 0.008))
	s.draw_rect(Rect2(0, z.y * 0.16, z.x, z.y * 0.42), Color(0.050, 0.010, 0.012))
	s._t(Vector2(z.x * 0.04, z.y * 0.075), "FM", z.y * 0.085, WHT)
	s._t(Vector2(z.x * 0.97, z.y * 0.075), LiveScreen.clock(), z.y * 0.090, WHT, 2)
	s._t(Vector2(z.x * 0.70, z.y * 0.075), "%+d°C" % int(roundf(G.world.env_ctrl.temp)), z.y * 0.070, WHT, 1)
	s.draw_line(Vector2(z.x * 0.04, z.y * 0.145), Vector2(z.x * 0.97, z.y * 0.145), Color(0.32, 0.34, 0.42), 2.0)
	s._t(Vector2(z.x * 0.05, z.y * 0.29), "Радио Астана", z.y * 0.125, WHT)
	s.draw_line(Vector2(z.x * 0.05, z.y * 0.39), Vector2(z.x * 0.45, z.y * 0.39), WHT * 0.8, 2.0)
	s._t(Vector2(z.x * 0.05, z.y * 0.46), "101,4 МГц", z.y * 0.075, WHT)
	for i: int in 3:
		s.draw_line(Vector2(z.x * 0.52, z.y * (0.29 + 0.095 * i)), Vector2(z.x * 0.96, z.y * (0.29 + 0.095 * i)), WHT * 0.55, 2.0)
	for i: int in 3:
		var r: Rect2 = Rect2(z.x * (0.03 + 0.145 * i), z.y * 0.535, z.x * 0.135, z.y * 0.10)
		s.draw_rect(r, Color(0.62, 0.05, 0.04) if i == 0 else Color(0.05, 0.05, 0.06))
		s.draw_rect(r, Color(0.36, 0.37, 0.42), false, 2.0)
		s._t(r.get_center(), str(i + 1), z.y * 0.072, WHT, 1)
	var L: Array[String] = ["98,5", "101,4", "103,5", "104,3", "105,8", "106,8"]
	for i: int in 6:
		var r: Rect2 = Rect2(z.x * (0.03 + 0.159 * i), z.y * 0.655, z.x * 0.145, z.y * 0.125)
		s.draw_rect(r, Color(0.50, 0.05, 0.04) if i == 1 else Color(0.020, 0.020, 0.024))
		s.draw_rect(r, Color(0.80, 0.81, 0.84), false, 2.0)
		s._t(r.get_center(), L[i], z.y * 0.078, WHT, 1)
	for e: Array in [[0.03, 0.22, "‹"], [0.27, 0.20, "Настройка"], [0.49, 0.22, "›"], [0.73, 0.24, "Станции"]]:
		var r: Rect2 = Rect2(z.x * float(e[0]), z.y * 0.83, z.x * float(e[1]), z.y * 0.115)
		if e[2] != "Настройка":
			s.draw_rect(r, Color(0.80, 0.81, 0.84), false, 2.0)
		s._t(r.get_center(), e[2], z.y * (0.110 if str(e[2]).length() == 1 else 0.068), WHT, 1)

## Климат: заданная температура слева и справа, скорость вентилятора — по разнице с улицей, снежинка — работает охлаждение
static func _climate(s: LiveScreen) -> void:
	var z: Vector2 = s.size
	var o: float = G.world.env_ctrl.temp
	var w: float = 23.5 if o < 5.0 else 21.5
	var f: int = clampi(int(absf(o - w) / 6.0) + 1, 1, 7)
	s.draw_rect(Rect2(Vector2.ZERO, z), Color(0.010, 0.002, 0.002))
	s._t(Vector2(z.x * 0.02, z.y * 0.52), ("%.1f" % w).replace(".", ","), z.y * 0.80, RED)
	s._t(Vector2(z.x * 0.98, z.y * 0.52), ("%.1f" % w).replace(".", ","), z.y * 0.80, RED, 2)
	if o > w:
		for k: int in 3:
			var a: Vector2 = Vector2.from_angle(PI / 3.0 * k) * z.y * 0.22
			s.draw_line(Vector2(z.x * 0.315, z.y * 0.5) - a, Vector2(z.x * 0.315, z.y * 0.5) + a, RED, 2.5)
	for i: int in 7:
		var h: float = z.y * (0.18 + 0.075 * i)
		s.draw_rect(Rect2(z.x * (0.40 + 0.033 * i), z.y * 0.82 - h, z.x * 0.021, h), RED if i < f else RED * 0.20)
