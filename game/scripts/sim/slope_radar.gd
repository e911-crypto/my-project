class_name SlopeRadar
extends Node
## Устойчивость бортов карьера и радар наблюдения за ними.
## Борт разбит на участки: 120 лучей от степи к чаше, на каждом — настоящие уступы по карте высот (бровка, подошва, высота, угол). Для участка считается
## коэффициент запаса плоского клина (Кулон — Мор с давлением воды в трещине). Дождь и талая вода поднимают воду в массиве, взрывы ослабляют сцепление;
## при запасе около единицы участок ползёт, сцепление по трещине теряется, ползучесть разгоняется — и клин уходит вниз: рельеф меняется, порода ложится
## на берму рыхлым слоем SpillWorld (масса сохраняется, её убирает та же техника), глыбы катятся телами.
## Радар видит только то, что в прямой видимости: сдвиг вдоль луча с шумом, скорость — по часу наблюдений, срок обрушения — по обратной скорости (Fukuzono; Rose, Hungr).
## Два уровня тревоги: наблюдение и вывод техники (ACG). Прочность, пороги, время скана, шум — ОЦЕНКА.
const AZ := 120
const V0 := 1.5              # скорость ползучести при запасе 1,0, мм/ч
const EK := 0.045            # крутизна зависимости скорости от запаса
const V_FAIL := 400.0        # мм/ч — клин ушёл
const S_FAIL := 1.1          # м — полная потеря связи по трещине
const TAU_H := 60.0          # ч, спад воды в массиве
const K_IN := 0.0042         # подъём уровня (доля высоты уступа) на 1 мм впитавшейся воды — ОЦЕНКА
const SOAK := 3.5            # мм/ч, больше трещины не принимают: остальное стекает по борту в зумпф — ОЦЕНКА
const SCAN := 180.0          # с, один проход по борту
const HIST := 40             # проходов в памяти — 2 ч
const Y_V := 2.0             # мм/ч — наблюдение
const R_V := 10.0            # мм/ч — вывод техники
const R_H := 6.0             # ч до расчётного обрушения — вывод техники
class Cell:
	var az := 0
	var k := 0
	var top := Vector3.ZERO
	var toe := Vector3.ZERO
	var f := Vector3.ZERO        # от борта в чашу
	var w := 16.0
	var h := 12.0
	var beta := 1.0
	var rock := true
	var c := 20.0                # сцепление по трещине, кПа
	var m := 0.1                 # вода в трещине, доля высоты
	var s := 0.0                 # сдвиг, м
	var v := 0.0                 # истинная скорость, мм/ч
	var back := 3.5              # насколько бровка может отступить: дальше дорога или вал
	var see := false
	var los := 1.0
	var d := PackedFloat32Array()     # измеренный сдвиг по проходам, мм
	var vm := 0.0                # измеренная скорость, мм/ч
	var tf := -1.0               # расчётный срок, ч
	var lv := 0
	var hold := 0
class Shut:
	var key := 0
	var e: Dictionary
	var a := 0
	var b := 0
	var slid := false
	var calm := 0.0
static var me: SlopeRadar
var T: Terrain
var cells: Array[Cell] = []
var shuts: Array[Shut] = []
var sites: Array[Vector3] = []
var site := 0
var rig: RadarRig
var level := 0
var slides: Array = []       # [время, место, м³]
var scans := 0
var _st := 0.0
var _pt := 0.0
var _r := RandomNumberGenerator.new()
var _rain := 0.0
var moving := 0.0            # радар перевозят, с

func setup(t: Terrain) -> void:
	name = "SlopeRadar"; me = self; T = t; _r.seed = 4107; var t0 := Time.get_ticks_msec(); _survey(); _sites()
	if DisplayServer.get_name() != "headless" or G.world.get("args") != null and G.world.args.has("radar"): rig = RadarRig.make(self, T, sites[site], look())
	see(); var mn := 9.0; for q in cells: mn = minf(mn, safety(q))
	print("борта карьера: участков ", cells.size(), ", радар видит ", cells.filter(func(q: Cell) -> bool: return q.see).size(), ", наименьший запас ", snappedf(mn, 0.01), ", слабых (< 1,25) ", cells.filter(func(q: Cell) -> bool: return safety(q) < 1.25).size(), ", стоянок ", sites.size(), ", ", Time.get_ticks_msec() - t0, " мс")
static func look() -> Vector3: return Vector3(Layout.PIT.cx, -30.0, Layout.PIT.cz)

# ---------- участки ----------
func _survey() -> void:
	cells.clear(); var nz := FastNoiseLite.new(); nz.seed = 611; nz.frequency = 0.012; nz.fractal_octaves = 2; var C := Vector2(Layout.PIT.cx, Layout.PIT.cz)
	for a in AZ: _ray(a, C, nz)
func _ray(a: int, C: Vector2, nz: FastNoiseLite) -> void:
	var n := PitEdge.line.size(); var i := a * n / AZ; var P := PitEdge.line[i] + PitEdge.out[i] * 6.0; var o := -PitEdge.out[i]; var R0 := PitEdge.line[i].distance_to(C); var wide := PitEdge.STEP * n / AZ
	var L := minf(R0 * 0.95, 330.0); var y0 := T.height_at(P.x, P.y); var on := false; var top := Vector3.ZERO; var k := 0; var u := 0.0; var fl := -Layout.depth() + 3.0; var pr := Vector3(P.x, y0, P.y)
	while u < L:
		u += 1.5; var q := P + o * u; var y := T.height_at(q.x, q.y); var now := Vector3(q.x, y, q.y); var g := (pr.y - y) / 1.5
		if not on and g > 0.62: on = true; top = pr
		elif on and g < 0.42:
			on = false
			if top.y - pr.y >= 5.0: _cell(a, k, top, pr, Vector3(o.x, 0, o.y), clampf(wide * q.distance_to(C) / R0, 7.0, 22.0), nz); k += 1
			if y < fl: break
		pr = now
func _cell(a: int, k: int, top: Vector3, toe: Vector3, f: Vector3, w: float, nz: FastNoiseLite) -> void:
	var c := Cell.new(); c.az = a; c.k = k; c.top = top; c.toe = toe; c.f = f; c.w = w; c.h = top.y - toe.y; c.beta = atan2(c.h, maxf(0.5, Vector2(top.x - toe.x, top.z - toe.z).length())); c.rock = toe.y < -16.0
	var side: RoadSide = G.world.roads.side if G.world.roads != null else null; c.back = 3.4 if k == 0 else 4.5
	if side != null: c.back = minf(c.back, side.sd_at(top.x, top.z) - 2.5)      # над уступом дорога — дальше неё бровка не отступает
	# уступ сегодня стоит, поэтому сцепление — обратным расчётом: сухой запас от 1,14 в ослабленных зонах до 2,6 в крепком массиве; слабых мест немного (ОЦЕНКА)
	var q := clampf(nz.get_noise_2d(top.x, top.z) * 1.1 + 0.55, 0.0, 1.0); var want := 1.14 + 1.46 * pow(q, 0.8); c.c = 2.0
	while c.c < 600.0 and _fs(c, c.c, 0.1) < want: c.c += 1.0
	cells.append(c)
## Запас плоского клина через подошву: плоскость посередине между откосом и углом трения; вода — треугольная эпюра
static func _fs(q: Cell, coh: float, m: float) -> float:
	var ph := deg_to_rad(36.0 if q.rock else 26.0); if q.beta < ph + 0.06: return 9.0
	var th := (q.beta + ph) * 0.5; var gm := 26.0 if q.rock else 19.0; var W := 0.5 * gm * q.h * q.h * sin(q.beta - th) / (sin(q.beta) * sin(th)); var U := 0.25 * 9.81 * q.h * q.h * m / sin(th)
	return (coh * q.h / sin(th) + maxf(0.0, W * cos(th) - U) * tan(ph)) / (W * sin(th))
static func safety(q: Cell) -> float: return _fs(q, q.c * (1.0 - 0.50 * (1.0 - exp(-q.s / 0.35))), q.m)

# ---------- стоянки радара ----------
## Места на бровке: ровная степь за валом и канавой, вне дорог; берутся три с лучшим обзором в разных частях контура
func _sites() -> void:
	var n := PitEdge.line.size(); var B := []; var side: RoadSide = G.world.roads.side if G.world.roads != null else null
	for a in 60:
		var i := a * n / 60; var p := PitEdge.line[i] + PitEdge.out[i] * 21.0; var y := T.height_at(p.x, p.y); if T.zone_at(p.x, p.y) != 0 or side != null and side.sd_at(p.x, p.y) < 9.0: continue
		var tilt := 0.0; for v: Vector2 in [Vector2(5, 0), Vector2(-5, 0), Vector2(0, 5), Vector2(0, -5)]: tilt = maxf(tilt, absf(T.height_at(p.x + v.x, p.y + v.y) - y))
		if tilt > 0.8: continue
		var e := Vector3(p.x, y + 4.4, p.y); var sc := 0.0; for q in range(0, cells.size(), 3): if _sight(e, cells[q]): sc += 1.0
		B.append([sc, a, Vector3(p.x, y, p.y)])
	B.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
	for b: Array in B:
		var far := true; for p in sites: if p.distance_to(b[2]) < 380.0: far = false
		if far: sites.append(b[2]); if sites.size() == 3: break
	if sites.is_empty(): var p := PitEdge.line[0] + PitEdge.out[0] * 21.0; sites.append(Vector3(p.x, T.height_at(p.x, p.y), p.y))
func _sight(e: Vector3, q: Cell) -> bool:
	var g := (q.top + q.toe) * 0.5 + q.f * 0.8 + Vector3(0, 0.8, 0); var L := e.distance_to(g); if L > 1100.0 or (e - g).dot(q.f) < 0.0: return false
	var n := int(L / 7.0); for i in range(2, n): var p := e.lerp(g, float(i) / n); if T.height_at(p.x, p.z) > p.y: return false
	return true
func see() -> void:
	var e := sites[site] + Vector3(0, 4.4, 0)
	for q in cells:
		q.see = _sight(e, q); q.d.clear(); q.vm = 0.0; q.tf = -1.0; q.hold = 0
		var th := (q.beta + 0.6) * 0.5; var mv := (q.f * cos(th) - Vector3(0, sin(th), 0)).normalized(); q.los = maxf(0.30, absf(mv.dot((e - (q.top + q.toe) * 0.5).normalized())))
func move_to(i: int) -> void:
	if i == site or i < 0 or i >= sites.size() or moving > 0.0: return
	site = i; moving = 1500.0; G.add_log("Геотехник", "Радар снят с точки: переезд на другую стоянку, около 25 минут без наблюдения", "warn")      # время — ОЦЕНКА

# ---------- ход времени ----------
func _physics_process(dt: float) -> void:
	if T == null or cells.is_empty(): return
	_pt += dt
	if _pt >= 10.0: step(_pt / 3600.0, _mm(), G.world.env_ctrl.temp); _pt = 0.0
	if moving > 0.0:
		moving -= dt
		if moving <= 0.0: see(); _st = 0.0; if rig != null: rig.put(sites[site], look()); G.add_log("Геотехник", "Радар развёрнут на новой точке, наблюдение возобновлено", "good")
		return
	_st += dt; if rig != null: rig.sweep(fposmod(_st / SCAN, 1.0), level)
	if _st >= SCAN: _st -= SCAN; scan()
## Приход воды, мм/ч: дождь и таяние (4 мм на градус-сутки — ОЦЕНКА)
func _mm() -> float:
	var r: float = WeatherFront.me.rain if WeatherFront.me != null else 0.0; var e = G.world.env_ctrl; var sn: float = float(e.get("snow_cover")) if e.get("snow_cover") != null else 0.0; if e.temp <= 0.0: return 0.0
	return r + (minf(e.temp, 15.0) * 4.0 / 24.0 if sn > 0.02 else 0.0)
func step(h: float, mm: float, temp: float) -> void:
	_rain = mm; var fallen: Cell = null
	for q in cells:
		q.m = clampf(q.m + K_IN * minf(mm, SOAK) * h * (0.6 if q.rock else 1.0) - (q.m - 0.1) * h / TAU_H * (0.3 if temp < -2.0 else 1.0), 0.0, 1.0)
		if q.back < 1.0: q.v = 0.0; continue
		q.v = clampf(V0 * exp(-(safety(q) - 1.0) / EK) - 0.1, 0.0, 2000.0); q.s += q.v * 0.001 * h
		if fallen == null and (q.v > V_FAIL or q.s > S_FAIL): fallen = q
	if fallen != null: slide(fallen)
	_watch_shut(h)
## Сотрясение от массового взрыва: ослабляет трещины рядом (закон — ОЦЕНКА: скорость колебаний падает как R^−1,6)
func shake(p: Vector3, kg: float) -> void:
	for q in cells:
		var R := maxf(12.0, q.toe.distance_to(p)); var ppv := 1100.0 * pow(R / sqrt(maxf(kg, 1.0)), -1.6); if ppv < 40.0: continue
		var k := clampf((ppv - 40.0) / 900.0, 0.0, 0.25); q.c *= 1.0 - k; if safety(q) < 1.25: q.s += k * 0.05

# ---------- измерение ----------
func scan() -> void:
	scans += 1; var wx := str(G.world.env_ctrl.get("weather")); var ns := 0.18 * (4.0 if wx in ["fog", "blizzard", "storm"] else (2.2 if _rain > 1.0 else 1.0)); var hi := 0; var worst: Cell = null
	for q in cells:
		if not q.see: q.lv = 0; continue
		q.d.append(q.s * 1000.0 * q.los + _r.randfn(0.0, ns)); if q.d.size() > HIST: q.d.remove_at(0)
		var n := mini(q.d.size(), 20); q.tf = -1.0; if n < 5: continue
		q.vm = maxf(0.0, _slope(q.d, q.d.size() - n, n)) / q.los
		if q.vm > 1.0 and q.d.size() >= 24:      # обратная скорость: по двум получасам
			var v1 := _slope(q.d, q.d.size() - 24, 12) / q.los; var v2 := _slope(q.d, q.d.size() - 12, 12) / q.los
			if v2 > v1 * 1.1 and v1 > 0.3: var a := (1.0 / v1 - 1.0 / v2) / (12.0 * SCAN / 3600.0); q.tf = (1.0 / v2) / a
		var sv := ns / (SCAN / 3600.0 * sqrt(n * (n * n - 1.0) / 12.0)) / q.los; var sure := q.vm - 3.0 * sv      # погрешность скорости от шума: тревога — только по уверенному движению
		var L := 2 if sure > R_V or q.tf > 0.0 and q.tf < R_H and sure > Y_V else (1 if sure > Y_V else 0)
		if L > q.lv: q.hold += 1; if q.hold >= 2: q.lv = L; q.hold = 0; if L == 2: _close(q, false)
		elif L < q.lv and q.vm < Y_V * 0.25: q.lv = 0; q.hold = 0
		if q.lv > hi or q.lv == hi and worst != null and q.vm > worst.vm: hi = q.lv; worst = q
	if hi > level and worst != null:
		var tx := "%s, гор. %d: сползание %.1f мм/ч%s" % [side_name(worst), int(worst.toe.y), worst.vm, "" if worst.tf < 0.0 else ", расчётный срок обрушения %.0f ч" % worst.tf]
		if hi == 2: G.add_log("Радар борта", "КРАСНАЯ тревога. " + tx + ". Технику и людей вывести, проезд закрыт", "bad"); if G.world.get("audio") != null and G.world.audio.has_method("siren"): G.world.audio.siren(worst.toe, "fire")
		else: G.add_log("Радар борта", "Жёлтая тревога, наблюдение. " + tx, "warn")
	elif hi < level and hi == 0: G.add_log("Радар борта", "Сползание прекратилось, тревога снята", "good")
	level = hi
static func _slope(d: PackedFloat32Array, a: int, n: int) -> float:      # мм/ч
	var mx := (n - 1) * 0.5; var my := 0.0; var sx := 0.0; var sy := 0.0
	for i in n: my += d[a + i] / n
	for i in n: sx += (i - mx) * (i - mx); sy += (i - mx) * (d[a + i] - my)
	return sy / sx / (SCAN / 3600.0)
static func side_name(q: Cell) -> String:
	var d := -q.f; return ["Восточный", "Юго-восточный", "Южный", "Юго-западный", "Западный", "Северо-западный", "Северный", "Северо-восточный"][posmod(roundi(atan2(d.z, d.x) / (PI / 4.0)), 8)] + " борт"

# ---------- закрытие проезда ----------
func _key(q: Cell) -> int: return q.az * 16 + q.k
func _close(q: Cell, slid: bool) -> void:
	for x in shuts: if x.key == _key(q): x.slid = x.slid or slid; x.calm = 0.0; return
	for e: Dictionary in G.world.roads.edges:
		var a := -1; var b := -1
		for i in e.pts.size():
			var p: Vector3 = e.pts[i]; var y := T.height_at(p.x, p.z); var d := Vector2(p.x - q.toe.x, p.z - q.toe.z); var t := Vector2(p.x - q.top.x, p.z - q.top.z)
			if d.length() < 26.0 and absf(y - q.toe.y) < 4.0 or t.length() < 11.0 and absf(y - q.top.y) < 3.0: a = i if a < 0 else a; b = i
		if a < 0: continue
		var x := Shut.new(); x.key = _key(q); x.e = e; x.a = maxi(0, a - 1); x.b = mini(e.pts.size() - 1, b + 1); x.slid = slid; shuts.append(x); e.blocked = true
	if G.world.get("mining") != null: for F in G.world.mining.faces.values(): if F.pile != null and (F.pile as Node3D).global_position.distance_to(q.toe) < 42.0: F["slope_hold"] = _key(q)
	mark()
## Закрытые участки дорог — в самих рёбрах: их видят водители (WheeledVehicle._check_traffic) и выбор пути (Roads.find_path)
func mark() -> void:
	for e: Dictionary in G.world.roads.edges: if e.has("shut"): e.erase("shut"); e.blocked = false
	for x in shuts: var L: Array = x.e.get("shut", []); L.append(Vector2i(x.a, x.b)); x.e["shut"] = L; x.e.blocked = true
static func closed(e: Dictionary, seg: int) -> bool:
	for q: Vector2i in e.get("shut", []): if seg >= q.x and seg <= q.y: return true
	return false
func _watch_shut(h: float) -> void:
	var ch := false
	for x in shuts.duplicate():
		var q := _by(x.key); var quiet := q == null or q.v < 0.5; var clean := true
		if x.slid and SpillWorld.get_me() != null: for i in range(x.a, x.b + 1): var p: Vector3 = x.e.pts[i]; if SpillWorld.get_me().thick(p.x, p.z) > 0.10: clean = false; break
		x.calm = x.calm + h if quiet and clean else 0.0
		if x.calm > (0.75 if x.slid else 2.0): shuts.erase(x); ch = true; G.add_log("Геотехник", "Участок осмотрен, проезд открыт", "good")
	if ch: mark()
	if G.world.get("mining") != null: for F in G.world.mining.faces.values():
		if F.has("slope_hold"): var q := _by(int(F.slope_hold)); if q == null or q.v < 0.5 and q.lv == 0: F.erase("slope_hold")
func _by(k: int) -> Cell:
	for q in cells: if _key(q) == k: return q
	return null

# ---------- обрушение ----------
func slide(q: Cell) -> void:
	var th := atan2(q.h, q.h / tan(q.beta) + q.back); var s := Vector3(-q.f.z, 0, q.f.x); var run := q.h / tan(th); var half := q.w * 0.5 + 2.0; var V := 0.0; var R := run + half + 6.0; var nz := FastNoiseLite.new(); nz.seed = _key(q); nz.frequency = 0.16
	var x0 := int((q.toe.x - R + 1000.0) / 2.0); var x1 := int((q.toe.x + R + 1000.0) / 2.0); var z0 := int((q.toe.z - R + 1000.0) / 2.0); var z1 := int((q.toe.z + R + 1000.0) / 2.0)
	for j in range(z0, z1 + 1):
		for i in range(x0, x1 + 1):
			var p := Vector3(i * 2.0 - 1000.0, 0, j * 2.0 - 1000.0); var d := p - Vector3(q.toe.x, 0, q.toe.z); var a := -d.dot(q.f); var l := absf(d.dot(s)); if a < -0.5 or a > run + 1.0 or l > half: continue
			var e := maxf(0.0, (l - half * 0.45) / (half * 0.55)); var y := q.toe.y + a * tan(th) + e * e * q.h * 0.9 + nz.get_noise_2d(p.x, p.z) * 0.8; var id := T.idx(i, j)
			if T.h[id] > y: V += (T.h[id] - y) * 4.0; T.h[id] = y
	if V < 1.0: q.s = 0.0; q.c *= 1.3; return
	var ro := 2650.0 if q.rock else 1950.0; var kg := V * ro; var sp := SpillWorld.get_me(); var c := (q.top + q.toe) * 0.5
	T._mark_dirty(q.toe.x - R, q.toe.z - R, q.toe.x + R, q.toe.z + R); T.refresh()
	if G.world.get("roads") != null: for n in T.find_children("CliffKit", "", true, false) + G.world.roads.find_children("CliffKit", "", true, false): n.changed(c, half + 6.0)
	if sp != null:
		var big := 0.0; var n := clampi(int(V / 16.0), 10, 60) if RockLoad._vol.size() > 0 else 0
		for i in n:      # глыбы: телами с откоса
			var k := _r.randi() % RockLoad.VARIANTS; var z := 0.25 + 1.0 * pow(_r.randf(), 2.2); var m: float = RockLoad._vol[k] * pow(z, 3) * RockLoad.DENSITY; big += m; var p := q.toe + s * _r.randf_range(-half * 0.7, half * 0.7) - q.f * _r.randf_range(1.0, run * 0.7); p.y = T.height_at(p.x, p.z) + z * 0.8
			sp.take(k, z, m, Transform3D(Basis(Vector3(_r.randf() - 0.5, _r.randf() - 0.5, _r.randf() - 0.5).normalized(), _r.randf() * TAU), p), q.f * _r.randf_range(2.0, 6.0) + Vector3(0, -2.0, 0) + s * _r.randf_range(-1.0, 1.0))
		var W := []; var tot := 0.0      # остальное — рыхлым конусом у подошвы
		for a in 7: for b in 5: var g := (1.0 - 0.13 * absf(a - 3.0)) * (1.0 - 0.16 * b); W.append([(a - 3.0) / 3.0 * half * 0.8, 0.5 + b * 2.1, g]); tot += g
		for w: Array in W: var p: Vector3 = q.toe + s * float(w[0]) + q.f * float(w[1]); sp.pour(p, maxf(0.0, kg - big) * w[2] / tot, 2.8)
		sp.slump(q.toe + q.f * 4.0, half + 8.0)
	for i in 14: G.world.fx.dust(q.toe + s * _r.randf_range(-half, half) + q.f * _r.randf_range(-run * 0.6, 9.0) + Vector3(0, _r.randf_range(1.0, q.h * 0.8), 0), 60, 6.0)
	if G.world.get("audio") != null and G.world.audio.has_method("boom"): G.world.audio.boom(c)
	slides.append([G.format_time(), "%s, гор. %d" % [side_name(q), int(q.toe.y)], V]); if slides.size() > 20: slides.pop_front()
	G.add_log("Геотехник", "Обрушение уступа: %s, гор. %d — %d м³ (%d т)%s" % [side_name(q), int(q.toe.y), int(V), int(kg / 1000.0), "" if q.see else ". Участок был вне обзора радара"], "bad")
	_hit(q, half, s); _close(q, true)
	q.top -= q.f * q.back; q.beta = th; q.back = 0.0; q.s = 0.0; q.v = 0.0; q.m = 0.1; q.lv = 0; q.d.clear(); q.vm = 0.0; q.tf = -1.0      # бровка отступила, откос лёг положе
## Техника под обвалом
func _hit(q: Cell, half: float, s: Vector3) -> void:
	for v in G.world.vehicles:
		if not is_instance_valid(v) or not v is Node3D: continue
		var d: Vector3 = (v as Node3D).global_position - q.toe; if absf(d.y) > 6.0 or absf(d.dot(s)) > half + 3.0 or d.dot(q.f) < -3.0 or d.dot(q.f) > 13.0: continue
		if v.get("fault") == null: v.fault = {"name": "Повреждение при обрушении уступа", "engine_off": true, "immobile": true}
		var a: Dictionary = G.docs.create("incident_act", {"unit": v.number, "fields": {"Происшествие": "обрушение уступа", "Место": side_name(q), "Причина": "участок не был закрыт" if q.lv < 2 else "техника не выведена по красной тревоге радара", "Меры": "осмотр, ремонт, внеочередной замер борта"}})
		G.add_log("Охрана труда", "№%s попал под обрушение уступа — акт %s" % [v.number, a.no], "bad")

# ---------- пульт ----------
## Развёртка борта: слева направо — обход контура, строки — уступы сверху вниз
func render() -> String:
	var G_ := {}; var K := 0; for q in cells: G_[q.az * 16 + q.k] = q; K = maxi(K, q.k + 1)
	var t := "[b][color=#f4b400]Радар устойчивости борта[/color][/b] · %s · проход %d · %d %%\n" % [["[color=#8ee0b0]спокойно[/color]", "[color=#ffb74d]НАБЛЮДЕНИЕ[/color]", "[color=#ff6b6b]ВЫВОД ТЕХНИКИ[/color]"][level] if moving <= 0.0 else "[color=#ffb74d]переезд, осталось %d мин[/color]" % ceili(moving / 60.0), scans, int(_st / SCAN * 100.0)]
	t += "Стоянка: "; for i in sites.size(): t += "[b]%d[/b]  " % (i + 1) if i == site else "[url=radar:%d][color=#9cc7ff]%d[/color][/url]  " % [i, i + 1]
	t += "\n[font_size=9]"
	for k in K:
		for a in range(0, AZ, 2):
			var q: Cell = G_.get(a * 16 + k); var q2: Cell = G_.get((a + 1) * 16 + k); if q == null or q2 != null and q2.vm > q.vm: q = q2
			t += "[color=#%s]█[/color]" % ("20262e" if q == null else ("4a5058" if not q.see else _col(q)))
		t += "\n"
	t += "[/font_size][color=#9ab]серое — радар не видит; синее — неподвижно; от жёлтого к красному — ползёт[/color]\n"
	var L := cells.filter(func(q: Cell) -> bool: return q.see and q.vm > 1.0); L.sort_custom(func(x: Cell, y: Cell) -> bool: return x.vm > y.vm)
	for q: Cell in L.slice(0, 5): t += "%s, гор. %d: [b]%.1f мм/ч[/b], сдвиг %d мм%s\n" % [side_name(q), int(q.toe.y), q.vm, int(q.d[-1] / q.los), "" if q.tf < 0.0 else ", до обрушения ≈ %.1f ч" % q.tf]
	if not shuts.is_empty(): t += "[color=#ff8a8a]Закрыто участков дорог: %d[/color]\n" % shuts.size()
	for x: Array in slides.slice(-3): t += "Обрушение %s · %s · %d м³\n" % [x[0], x[1], int(x[2])]
	return t
static func _col(q: Cell) -> String:
	var u := clampf(log(1.0 + q.vm) / log(1.0 + R_V * 2.0), 0.0, 1.0); return Color(0.16, 0.42, 0.70).lerp(Color(0.95, 0.80, 0.20), clampf(u * 2.0, 0.0, 1.0)).lerp(Color(0.93, 0.18, 0.12), clampf(u * 2.0 - 1.0, 0.0, 1.0)).to_html(false)

# ---------- сохранение ----------
func to_dict() -> Dictionary:
	var a := []; for q in cells: a.append([_key(q), snappedf(q.c, 0.1), snappedf(q.m, 0.001), snappedf(q.s, 0.0001), q.back, q.beta])
	return {"cells": a, "site": site, "scans": scans, "slides": slides, "moving": moving, "shut": shuts.map(func(x: Shut) -> Array: return [x.key, x.slid])}
func from_dict(d: Dictionary) -> void:
	var M := {}; for q in cells: M[_key(q)] = q
	for a: Array in d.get("cells", []): if M.has(int(a[0])): var q: Cell = M[int(a[0])]; q.c = a[1]; q.m = a[2]; q.s = a[3]; q.back = a[4]; q.beta = a[5]
	site = clampi(int(d.get("site", 0)), 0, sites.size() - 1); scans = int(d.get("scans", 0)); slides = d.get("slides", []); moving = float(d.get("moving", 0.0)); see(); if rig != null: rig.put(sites[site], look())
	shuts.clear(); for a: Array in d.get("shut", []): var q := _by(int(a[0])); if q != null: _close(q, bool(a[1]))
	mark()
