class_name PitDrain
extends Node
## Карьерный водоотлив. Вся вода с бортов и из трещин собирается в зумпф — впадину дна карьера; два насоса на понтоне гонят её по стальной трубе через борт
## в пруд-отстойник у северо-восточной бровки. Объём, уровень и зеркало считаются по настоящему рельефу (кривая «высота — объём» по клеткам карты высот),
## показываются тем же слоем воды, что лужи (GroundState): колёса в неё въезжают, мороз и испарение действуют. Насосы встали в ливень — дно затапливает.
## Насосы: рабочий и резервный, центробежные; напор — глубина карьера плюс потери в трубе. Приток, подача, водосбор, ёмкости — ОЦЕНКА.
const SUMP := Vector2(-345.0, -215.0)
const POND := Vector2(-40.0, -395.0)
const PA := 30.0             # полудлина дна пруда по x, м
const PB := 14.0              # полуширина дна по z, м
const DIG := 2.4             # выемка, м
const BERM := 1.1            # дамба над степью, м
const WALL := 2.0            # заложение откосов
const TOP_FLOOD := -93.6     # выше этого уровня дно карьера не считается, м
const Q1 := 160.0            # подача одного насоса, м³/ч
const GW := 38.0             # приток из трещин, м³/ч
const CATCH := 303000.0      # водосбор карьера, м²
const RUN := 0.35            # доля дождя, дошедшая до зумпфа
const LAG := 4.0             # ч, добегание с бортов
const ETA := 0.68
const KWH := 32.0            # ₸ за кВт·ч
class Pool:
	var b := GroundState.Basin.new()
	var cum := PackedFloat32Array()      # объём, если вода стоит на высоте клетки i, м³
	var on := 0                          # сколько клеток показано
static var me: PitDrain
var T: Terrain
var sump: Pool
var pond: Pool
var store := 0.0             # вода, ещё стекающая с бортов, м³
var auto := true
var run := [false, false]
var left := [0.0, 0.0]       # ремонт, ч
var hours := [0.0, 0.0]
var pumped := 0.0
var day := 0.0
var used := 0.0             # отдано на полив дорог и в оборот фабрики, м³
var kwh := 0.0
var _bill := 0.0
var _t := 0.0
var _warn := false
var _r := RandomNumberGenerator.new()
var view: PumpStation

## Чаша пруда — в рельефе: выемка, дамба из вынутого грунта. Вызывается при построении рельефа, до копии original
static func carve(t: Terrain) -> void:
	var y0 := t.height_at(POND.x, POND.y); var R := PA + (DIG + BERM) * WALL + 9.0
	t._for_box(POND.x - R, POND.y - R, POND.x + R, POND.y + R, func(k: int, x: float, z: float) -> void:
		var d := Vector2(absf(x - POND.x) - PA, absf(z - POND.y) - PB); var o := Vector2(maxf(d.x, 0.0), maxf(d.y, 0.0)).length() + minf(maxf(d.x, d.y), 0.0); var w := (DIG + BERM) * WALL
		if o < w + 4.0: t.zone[k] = 2      # чаша и гребень дамбы — укатанный грунт: ни травы, ни кустов, ни валунов
		if o < w: t.h[k] = y0 - DIG + maxf(o, 0.0) / WALL
		elif o < w + 4.0: t.h[k] = y0 + BERM
		elif o < w + 8.0: t.h[k] = lerpf(y0 + BERM, t.h[k], (o - w - 4.0) / 4.0))
func setup(t: Terrain) -> void:
	name = "PitDrain"; me = self; T = t; _r.seed = 77; G.day_passed.connect(func(_d) -> void: day = 0.0); var t0 := Time.get_ticks_msec(); var gs := GroundState.get_me()
	sump = _pool(_low(SUMP, 24.0), TOP_FLOOD, "pit"); pond = _pool(_low(POND, 10.0), T.height_at(POND.x, POND.y) + DIG + BERM - 0.5, "road")
	sump.b.vol = _vol_at(sump, sump.b.bed[0] + 1.25); pond.b.vol = pond.b.vmax * 0.52
	if gs != null: gs.adopt(sump.b); gs.adopt(pond.b)
	for p in [sump, pond]: level(p)
	view = PumpStation.make(self, T, self)
	print("водоотлив: зумпф до пола ", roundi(_vol_at(sump, -96.3)), " м³, дно до ", TOP_FLOOD, " — ", roundi(sump.b.vmax), " м³ (", sump.b.wet, " клеток); пруд ", roundi(pond.b.vmax), " м³; труба ", roundi(view.LEN), " м, напор ", snappedf(head(1), 0.1), " м, ", Time.get_ticks_msec() - t0, " мс")
func _low(c: Vector2, r: float) -> int:
	var best := T.idx(int((c.x + 1000.0) * 0.5), int((c.y + 1000.0) * 0.5))
	for j in range(-int(r * 0.5), int(r * 0.5) + 1):
		for i in range(-int(r * 0.5), int(r * 0.5) + 1): var k := T.idx(int((c.x + 1000.0) * 0.5) + i, int((c.y + 1000.0) * 0.5) + j); if T.h[k] < T.h[best]: best = k
	return best
## Связная область ниже уровня top от клетки k0
func _pool(k0: int, top: float, kind: String) -> Pool:
	var n := T.n; var q := PackedInt32Array([k0]); var seen := {k0: true}; var p := 0; var ring := []; var L := []
	while p < q.size():
		var k := q[p]; p += 1; L.append([T.h[k], k])
		for d: int in [-1, 1, -n, n]:
			var m := k + d; if m < 0 or m >= n * n or seen.has(m): continue
			seen[m] = true
			if T.h[m] < top: q.append(m)
			else: ring.append([T.h[m], m])
	L.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0]); var P := Pool.new(); var b := P.b; b.wet = L.size(); b.kind = kind; b.spill = top; b.catch = 0.0; P.cum.resize(L.size()); var s := 0.0
	for i in L.size():
		if i > 0: s += (L[i][0] - L[i - 1][0]) * i * 4.0
		P.cum[i] = s; b.bed.append(L[i][0]); b.cells.append(L[i][1])
	b.vmax = s + (top - L[-1][0]) * L.size() * 4.0
	for e in ring: b.bed.append(e[0]); b.cells.append(e[1])
	return P
func _vol_at(P: Pool, y: float) -> float: var i := clampi(P.b.bed.slice(0, P.b.wet).bsearch(y) - 1, 0, P.b.wet - 1); return maxf(0.0, P.cum[i] + (y - P.b.bed[i]) * (i + 1) * 4.0)
## Уровень по объёму и показ в общем слое воды
func level(P: Pool) -> void:
	var b := P.b; b.vol = clampf(b.vol, 0.0, b.vmax); var i := clampi(P.cum.bsearch(b.vol) - 1, 0, b.wet - 1); var L := b.bed[i] + (b.vol - P.cum[i]) / ((i + 1) * 4.0); if b.vol < 0.5: L = b.bed[0] - 1.0
	if absf(L - b.lvl) < 0.002: return
	b.lvl = L; b.area = (i + 1) * 4.0; var gs := GroundState.get_me(); if gs == null: return
	var m := 0; while m < b.wet and b.bed[m] < L + 0.6: gs.deep[b.cells[m]] = L - b.bed[m]; gs.lev[b.cells[m]] = L; m += 1
	for q in range(m, P.on): gs.deep.erase(b.cells[q]); gs.lev.erase(b.cells[q])
	P.on = m; if m == b.wet: for q in range(b.wet, b.cells.size()): gs.deep[b.cells[q]] = maxf(L - b.bed[q], -0.6); gs.lev[b.cells[q]] = L
	gs._dirty = true
## Рельеф дна изменился (навал, нож, обрушение) — кривая пересчитывается, объём воды прежний
func refit(r: Rect2) -> void:
	if sump == null: return
	for a: Array in [[sump, SUMP, TOP_FLOOD, "pit", 24.0], [pond, POND, 0.0, "road", 10.0]]:
		var P: Pool = a[0]; if not r.grow(4.0).intersects(Rect2(a[1].x - 130.0, a[1].y - 90.0, 260.0, 180.0) if a[0] == sump else Rect2(a[1].x - PA - 9.0, a[1].y - PB - 9.0, PA * 2.0 + 18.0, PB * 2.0 + 18.0)): continue
		var gs := GroundState.get_me(); if gs != null: gs.drop(P.b); for q in P.on: gs.deep.erase(P.b.cells[q]); gs.lev.erase(P.b.cells[q])
		var N := _pool(_low(a[1], a[4]), P.b.spill, a[3]); N.b.vol = minf(P.b.vol, N.b.vmax); N.b.ice = P.b.ice; if a[0] == sump: sump = N
		else: pond = N
		if gs != null: gs.adopt(N.b)
		level(N)
	if view != null: view.refit()

# ---------- ход времени ----------
func head(n: int) -> float:
	var q := Q1 * n / 3600.0; var D := 0.203; var v := q / (PI * D * D * 0.25); return view.top_y - sump.b.lvl + 0.021 * view.LEN / D * v * v / 19.62 + 2.5
func depth() -> float: return maxf(0.0, sump.b.lvl - sump.b.bed[0])
func _physics_process(dt: float) -> void:
	_t += dt; if _t < 2.0 or T == null: return
	step(_t / 3600.0, SlopeRadar.me._mm() if SlopeRadar.me != null and is_instance_valid(SlopeRadar.me) else 0.0); _t = 0.0
func step(h: float, mm: float) -> void:
	var e = G.world.env_ctrl; store += mm * 0.001 * CATCH * RUN * h; var a := store * (1.0 - exp(-h / LAG)); store -= a
	var ev := 0.0; var gs := GroundState.get_me(); if gs != null and e.get("daylight") != null: ev = gs.evap(e)
	sump.b.vol += a + GW * h * (0.6 if e.temp < -10.0 else 1.0) - (ev + 0.5) * 0.001 * sump.b.area * h; pond.b.vol += (mm - ev - 0.3) * 0.001 * pond.b.area * h
	var fill := pond.b.vol / pond.b.vmax; var u := lerpf(0.0, 175.0, smoothstep(0.28, 0.95, fill)) * h * (1.0 if e.temp > -15.0 else 0.5); u = minf(u, pond.b.vol); pond.b.vol -= u; used += u      # осветлённая вода: полив дорог, оборот фабрики — ОЦЕНКА
	var d := depth(); var full := pond.b.vol > pond.b.vmax * 0.97
	for i in 2:
		if left[i] > 0.0:
			left[i] = maxf(0.0, left[i] - h); run[i] = false
			if left[i] <= 0.0: G.add_log("Насосная", "Насос №%d отремонтирован" % (i + 1), "good")
			continue
		if auto: run[i] = not full and (d > 0.9 if run[i] else d > (1.6 if i == 0 or left[0] > 0.0 else 2.4))      # поплавки: рабочий с 1,6 м, резервный с 2,4 м, стоп на 0,9 м
		if run[i] and _r.randf() < h / 420.0: left[i] = _r.randf_range(1.0, 5.0); run[i] = false; G.add_log("Насосная", "Насос №%d остановлен: %s" % [i + 1, ["забита приёмная сетка", "подтекает торцовое уплотнение", "сработала тепловая защита"][_r.randi() % 3]], "warn")
	var n := int(run[0]) + int(run[1]); if n > 0:
		var v := minf(sump.b.vol, Q1 * (1.0 if n == 1 else 1.72) * h); sump.b.vol -= v; pond.b.vol += v * 0.995; pumped += v; day += v; for i in 2: if run[i]: hours[i] += h
		var P := v / h / 3600.0 * 9.81 * head(n) / ETA; kwh += P * h; _bill += P * h * KWH; if _bill > 30000.0: G.add_money("power", -_bill, "Электроэнергия водоотлива"); _bill = 0.0
	if gs != null: for P: Pool in [sump, pond]:      # лёд — та же формула Стефана
		if e.temp < 0.0 and P.b.vol > 1.0: P.b.ice = minf(sqrt(P.b.ice * P.b.ice + 4.4 * -e.temp * h * 3600.0 / (917.0 * 334000.0)), 0.8)
		else: P.b.ice = maxf(0.0, P.b.ice - 0.0004 * maxf(e.temp, 0.0) * h)
	level(sump); level(pond); var fl := sump.b.lvl > -95.85
	if fl != _warn: _warn = fl; G.add_log("Насосная", "Дно карьера затапливает: вода выше зумпфа, приток больше откачки" if fl else "Вода ушла с дна карьера в зумпф", "bad" if fl else "good")
	if view != null: view.state(n, sump.b.lvl, pond.b.lvl)
## Забор воды поливальной машиной
func draw(m3: float) -> float: var v := minf(m3, pond.b.vol); pond.b.vol -= v; level(pond); return v
func toggle() -> void:
	auto = not auto; if not auto: run = [false, false]
	G.add_log("Насосная", "Водоотлив: %s" % ("автоматический режим" if auto else "насосы остановлены вручную"), "info" if auto else "warn")
func render() -> String:
	var t := "\n[b]Водоотлив[/b] — %s\nЗумпф: глубина %.1f м, %d м³%s · пруд-отстойник %d %%\n" % ["автомат" if auto else "[color=#ff8a8a]отключён вручную[/color]", depth(), int(sump.b.vol), " · [color=#ff6b6b]ДНО ЗАТАПЛИВАЕТ[/color]" if _warn else "", int(100.0 * pond.b.vol / pond.b.vmax)]
	for i in 2: t += "Насос №%d: %s · %d ч   " % [i + 1, "[color=#8ee0b0]работает[/color]" if run[i] else ("[color=#ffb74d]ремонт %.1f ч[/color]" % left[i] if left[i] > 0.0 else "стоит"), int(hours[i])]
	return t + "\nПриток %d м³/ч · откачано за сутки %d м³ · %d кВт·ч\nОсветлённая вода на полив и в оборот фабрики: %d м³\n[url=drain:toggle][color=#9cc7ff]▶ %s[/color][/url]\n" % [int(GW + store / LAG), int(day), int(kwh), int(used), "Остановить насосы" if auto else "Включить автомат"]
func to_dict() -> Dictionary: return {"sump": sump.b.vol, "pond": pond.b.vol, "ice": [sump.b.ice, pond.b.ice], "store": store, "auto": auto, "run": run, "left": left, "hours": hours, "pumped": pumped, "day": day, "kwh": kwh, "used": used}
func from_dict(d: Dictionary) -> void:
	sump.b.vol = d.sump; pond.b.vol = d.pond; sump.b.ice = d.ice[0]; pond.b.ice = d.ice[1]; for k in ["store", "auto", "run", "left", "hours", "pumped", "day", "kwh", "used"]: set(k, d.get(k, get(k)))
	level(sump); level(pond)
