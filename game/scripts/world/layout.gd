class_name Layout
## Генеральный план предприятия: карьер, забои, узлы и рёбра дорожной сети, площадки.
## Ось X — восток, ось Z — юг. Единицы — метры. Высота — ось Y.

const WORLD_MIN := -1000.0
const WORLD_MAX := 1000.0
## Карьер: вытянутый неровный контур, 8 уступов по 12 м
const PIT := {"cx": -420.0, "cz": -180.0, "rx": 420.0, "rz": 230.0, "bench_h": 12.0, "benches": 8, "floor_e": 0.28}
const PIT_BOX := {"x0": -880.0, "x1": 40.0, "z0": -450.0, "z1": 90.0}
const SPAN := 5.0   # разворот спирального съезда, рад
const R2_T := 0.6
const R2_TH0 := 1.15

static func depth() -> float:
	return PIT.bench_h * PIT.benches

static func pit_pt(e: float, th: float) -> Vector3:
	return Vector3(PIT.cx + e * PIT.rx * cos(th), 0.0, PIT.cz + e * PIT.rz * sin(th))

## Главный спиральный съезд: t∈[0..1] от бровки до дна
static func ramp_point(t: float) -> Vector3:
	var th := -t * SPAN
	var e: float = 1.0 - (1.0 - PIT.floor_e) * t
	var p := pit_pt(e, th)
	p.y = -depth() * t
	return p

## Второй (южный) съезд — альтернативный маршрут, примыкает к главному на гор. −57,6
static func ramp2_point(u: float) -> Vector3:
	var th1 := TAU - R2_T * SPAN
	var th := R2_TH0 + (th1 - R2_TH0) * u
	var e_end: float = 1.0 - (1.0 - PIT.floor_e) * R2_T
	var e: float = 1.0 - (1.0 - e_end) * u
	var p := pit_pt(e, th)
	p.y = -depth() * R2_T * u
	return p

static func _ramp_pts(t0: float, t1: float, n: int, which := 1) -> Array:
	var out := []
	for i in n + 1:
		var t := t0 + (t1 - t0) * i / n
		out.append(ramp_point(t) if which == 1 else ramp2_point(t))
	return out

static func _arc_pts(e: float, y: float, th0: float, th1: float, n: int) -> Array:
	var out := []
	for i in n + 1:
		var p := pit_pt(e, th0 + (th1 - th0) * i / n)
		p.y = y
		out.append(p)
	return out

# ---------- Забои ----------
# Локальная система забоя: f — направление на забой, s — сторона установки самосвала.
# Узел очереди Q находится на f = −33 от места погрузки S; экскаватор E сбоку от S.
const B36_T := 3.0 / 8.0
const E2_E := 0.83   # горизонт −36: дорога и забой №2 у борта, вне коридора спирального съезда (разнос ≥ 25 м)

static func _face_from_queue(q: Vector3, f: Vector3) -> Dictionary:
	var s := Vector3(-f.z, 0, f.x)
	var S := q + f * 33.0
	var E := S - s * 11.5 + f
	return {"E": E, "f": f, "s": s, "Q": q, "S": S}

static func faces() -> Dictionary:
	var b36_th := -B36_T * SPAN
	var eq_th := b36_th - 0.45   # забой №2 — дальше от спирального съезда (не пересекается с его выемкой)
	var q2 := pit_pt(E2_E, eq_th)
	var f2 := Vector3(PIT.rx * sin(eq_th), 0, -PIT.rz * cos(eq_th)).normalized()
	var q1 := Vector3(-470, 0, -150)
	var f1 := Vector3(-0.45, 0, -1).normalized()
	var ex1 := _face_from_queue(q1, f1)
	ex1.merge({"id": "EX1", "name": "Забой №1 (руда, дно карьера, гор. −96)", "material": "ore", "queue_node": "EX1_Q", "level": -depth(), "pad": [-50.0, 24.0, -16.0, 40.0]})
	var ex2 := _face_from_queue(q2, f2)
	ex2.merge({"id": "EX2", "name": "Забой №2 (вскрыша, гор. −36)", "material": "overburden", "queue_node": "B36_E", "level": -36.0, "pad": [-50.0, 26.0, -4.0, 46.0]})
	return {"EX1": ex1, "EX2": ex2}

static func face_local(F: Dictionary, fa: float, sa: float, origin = null) -> Vector3:
	var o: Vector3 = F.E if origin == null else origin
	return o + F.f * fa + F.s * sa

static func nodes() -> Dictionary:
	var F := faces()
	var r0 := ramp_point(0)
	var r2a := ramp2_point(0)
	var rj := ramp_point(R2_T)
	var b36 := ramp_point(B36_T)
	var pb := ramp_point(1)
	return {
		"PIT_TOP": Vector3(r0.x + 8, 0, r0.z), "B36": b36, "RJ57": rj, "PIT_BOT": pb,
		"FLOOR": Vector3(-430, -depth(), -135), "EX1_Q": Vector3(F.EX1.Q.x, -depth(), F.EX1.Q.z),
		"B36_E": Vector3(F.EX2.Q.x, -36, F.EX2.Q.z),
		"PIT_S": Vector3(r2a.x, 0, r2a.z + 10), "S_J": Vector3(-200, 0, 150),
		"HJ": Vector3(95, 0, -60), "DUMP_J": Vector3(95, 0, -480), "DUMP_IN": Vector3(-240, 0, -495),
		"ORE_J": Vector3(200, 0, -110), "ROM": Vector3(245, 0, -150),
		"J_F": Vector3(95, 0, 30), "FUEL": Vector3(150, 0, 30), "J_W": Vector3(95, 0, 110),
		"PARK": Vector3(40, 0, 130), "DISP": Vector3(265, 0, 88),
		"J_RMB": Vector3(165, 0, 110), "RMB_GATE": Vector3(165, 0, 140), "RMB_YARD": Vector3(165, 0, 165),
		"RMB_W": Vector3(112, 0, 165), "RMB_E": Vector3(228, 0, 165),
		"J_CAMP": Vector3(270, 0, 110), "CAMP": Vector3(285, 0, 138), "CAMP_N": Vector3(285, 0, 222),
		"GATE": Vector3(360, 0, 110), "J_LF": Vector3(620, 0, 110), "LF_TOP": Vector3(660, 0, 380), "LF": Vector3(690, -10, 445),
		"OUT": Vector3(1300, 0, 110),
	}

## [a, b, ширина, тип, промежуточные точки]
static func edges() -> Array:
	var b36_th := -B36_T * SPAN
	var eq_th := b36_th - 0.45   # забой №2 — дальше от спирального съезда (не пересекается с его выемкой)
	return [
		["PIT_TOP", "B36", 24.0, "haul", _ramp_pts(0.015, B36_T, 40)],
		["B36", "RJ57", 24.0, "haul", _ramp_pts(B36_T, R2_T, 30)],
		["RJ57", "PIT_BOT", 24.0, "haul", _ramp_pts(R2_T, 1.0, 40)],
		["PIT_BOT", "FLOOR", 24.0, "haul", []],
		["FLOOR", "EX1_Q", 24.0, "haul", []],
		["B36", "B36_E", 22.0, "haul", _arc_pts(E2_E, -36.0, b36_th, eq_th, 8)],
		["PIT_S", "RJ57", 20.0, "haul", _ramp_pts(0.02, 1.0, 50, 2)],
		["PIT_S", "S_J", 18.0, "haul", [Vector3(-260, 0, 120)]],
		["S_J", "PARK", 16.0, "service", [Vector3(-80, 0, 165)]],
		["PIT_TOP", "HJ", 24.0, "haul", [Vector3(60, 0, -140)]],
		["HJ", "DUMP_J", 24.0, "haul", [Vector3(125, 0, -270)]],
		["PIT_TOP", "DUMP_J", 24.0, "haul", [Vector3(40, 0, -150), Vector3(85, 0, -185), Vector3(115, 0, -260), Vector3(112, 0, -380)]],   # прямой выезд из карьера на отвал (без разворота на развилке HJ)
		["DUMP_J", "DUMP_IN", 24.0, "haul", [Vector3(-60, 0, -510)]],
		["HJ", "ORE_J", 24.0, "haul", []],
		["ORE_J", "ROM", 24.0, "haul", []],
		["J_CAMP", "DISP", 10.0, "service", []],
		["HJ", "J_F", 24.0, "haul", []],
		["J_F", "FUEL", 16.0, "service", []],
		["J_F", "J_W", 24.0, "haul", []],
		["J_W", "PARK", 16.0, "service", []],
		["J_W", "J_RMB", 16.0, "main", []],
		["J_RMB", "RMB_GATE", 16.0, "main", []],
		["RMB_GATE", "RMB_YARD", 18.0, "yard", []],
		["RMB_YARD", "RMB_W", 14.0, "yard", []],
		["RMB_YARD", "RMB_E", 14.0, "yard", []],
		["J_RMB", "J_CAMP", 12.0, "main", []],
		["J_CAMP", "CAMP", 10.0, "main", []],
		["CAMP", "CAMP_N", 8.0, "main", []],
		["J_CAMP", "GATE", 12.0, "main", []],
		["GATE", "J_LF", 12.0, "main", []],
		["J_LF", "OUT", 12.0, "main", []],
		["J_LF", "LF_TOP", 10.0, "service", [Vector3(640, 0, 250)]],
		["LF_TOP", "LF", 10.0, "service", []],
	]

## Площадки, выравниваемые на рельефе: [x, z, w, d, y]
const PADS := [
	[165.0, 188.0, 130.0, 96.0, 0.0],    # РМУ, склады, отходы, стоянка вспомогательной техники (компактно)
	[285.0, 180.0, 100.0, 100.0, 0.0],   # вахтовый городок «Ш» — вплотную к РМУ
	[150.0, 35.0, 70.0, 50.0, 0.0],      # АЗС
	[40.0, 160.0, 90.0, 70.0, 0.0],      # стоянка карьерной техники
	[265.0, 72.0, 64.0, 40.0, 0.0],      # АБК: администрация, диспетчерская, столовая
	[245.0, -160.0, 110.0, 90.0, 0.0],   # приёмный бункер / рудный склад
	[-450.0, -550.0, 460.0, 140.0, 0.0], # отвал вскрыши
	[360.0, 110.0, 40.0, 30.0, 0.0],     # КПП
]
const ROM_DUMP := Vector3(250, 0, -165)
const DUMP_ZONE := {"x0": -660.0, "x1": -260.0, "z0": -610.0, "z1": -505.0}
const LANDFILL := {"x": 700.0, "z": 470.0, "r": 55.0, "depth": 14.0}
