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
	var E := S - s * 9.8 + f      # PC1250SP-7 достаёт до середины кузова на высоте разгрузки 7,6…8,5 м при вылете ≤ 10,3 м
	return {"E": E, "f": f, "s": s, "Q": q, "S": S}

static func faces() -> Dictionary:
	var b36_th := -B36_T * SPAN
	var eq_th := b36_th - 0.45   # забой №2 — дальше от спирального съезда (не пересекается с его выемкой)
	var q2 := pit_pt(E2_E, eq_th)
	var f2 := Vector3(PIT.rx * sin(eq_th), 0, -PIT.rz * cos(eq_th)).normalized()
	var q1 := Vector3(-472, 0, -172)      # западная часть дна: у прежнего места (−470, −150) откос насыпи съезда засыпал и развал, и экскаватор
	var f1 := (q1 - Vector3(-425, 0, -165)).normalized()   # забой №1 — по оси подъезда FLOOR → очередь (без излома)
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
		"FLOOR": Vector3(-425, -depth(), -165), "EX1_Q": Vector3(F.EX1.Q.x, -depth(), F.EX1.Q.z),
		"B36_E": Vector3(F.EX2.Q.x, -36, F.EX2.Q.z),
		"PIT_S": Vector3(r2a.x, 0, r2a.z + 10), "S_J": Vector3(-200, 0, 150),
		"HJ": Vector3(95, 0, -60), "DUMP_J": Vector3(95, 0, -480), "DUMP_IN": Vector3(-240, 0, -495), "DUMP_1": Vector3(-340, 0, -495), "DUMP_2": Vector3(-440, 0, -495), "DUMP_3": Vector3(-540, 0, -495), "DUMP_4": Vector3(-640, 0, -495),
		# дорога на верхнюю площадку отвала (по съездам) и проезд вдоль фронта отсыпки
		"DR_A0": Vector3(-232, 0, -612), "DR_B0": Vector3(-400, 15, -642), "DR_C0": Vector3(-590, 30, -744),
		"DT_1": Vector3(-600, 42, -780), "DT_2": Vector3(-510, 42, -780), "DT_3": Vector3(-420, 42, -780), "DT_4": Vector3(-330, 42, -780),
		"ORE_J": Vector3(200, 0, -110), "ROM": Vector3(245, 0, -150), "FAB": Vector3(752, 0, -252),
		# тяжёлая промзона у выезда из карьера (магистраль x = 95)
		"J_F": Vector3(95, 0, 10), "FUEL": Vector3(55, 0, 8), "J_M": Vector3(95, 0, 60), "J_PK": Vector3(95, 0, 84), "J_W": Vector3(95, 0, 110),
		"PARK": Vector3(42, 0, 40),
		"RMB_W": Vector3(112, 0, 60), "RMB_YARD": Vector3(150, 0, 60), "RMB_E": Vector3(200, 0, 60),
		# внутренняя дорога лёгкого транспорта и автобусов (z = 140), административная и жилая зоны севернее
		"J_A": Vector3(130, 0, 140), "J_A2": Vector3(212, 0, 140), "DISP": Vector3(200, 0, 154),
		"J_CAMP": Vector3(250, 0, 140), "CAMP": Vector3(287, 0, 150), "CAMP_N": Vector3(287, 0, 150),
		"GATE": Vector3(345, 0, 140), "J_LF": Vector3(620, 0, 110), "LF_TOP": Vector3(660, 0, 380), "LF": Vector3(690, -10, 445),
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
		["PIT_BOT", "FLOOR", 24.0, "haul", [Vector3(-362, -96, -130), Vector3(-345, -96, -148), Vector3(-345, -96, -168), Vector3(-365, -96, -180), Vector3(-395, -96, -176)]],   # петля разворота на дне (R≈25 м): съезд приходит на восток, забой — на западе
		["FLOOR", "EX1_Q", 24.0, "haul", []],
		["B36", "B36_E", 22.0, "haul", _arc_pts(E2_E, -36.0, b36_th, eq_th, 8)],
		["PIT_S", "RJ57", 20.0, "haul", _ramp_pts(0.02, 1.0, 50, 2)],
		["PIT_S", "S_J", 18.0, "haul", [Vector3(-260, 0, 120)]],
		["S_J", "PARK", 16.0, "service", [Vector3(-80, 0, 165)]],
		["PIT_TOP", "HJ", 24.0, "haul", [Vector3(60, 0, -140)]],
		["HJ", "DUMP_J", 24.0, "haul", [Vector3(125, 0, -270)]],
		["PIT_TOP", "DUMP_J", 24.0, "haul", [Vector3(40, 0, -150), Vector3(85, 0, -185), Vector3(115, 0, -260), Vector3(112, 0, -380)]],   # прямой выезд из карьера на отвал (без разворота на развилке HJ)
		["DUMP_J", "DUMP_IN", 24.0, "haul", [Vector3(-60, 0, -510)]],
		["DUMP_IN", "DUMP_1", 24.0, "haul", []],   # проезд вдоль фронта отсыпки отвала
		["DUMP_1", "DUMP_2", 24.0, "haul", []],
		["DUMP_2", "DUMP_3", 24.0, "haul", []],
		["DUMP_3", "DUMP_4", 24.0, "haul", []],
		["DUMP_IN", "DR_A0", 24.0, "haul", []],
		["DR_A0", "DR_B0", 22.0, "haul", _ramp_line(Vector3(-232, 0, -612), Vector3(-400, 15, -642))],
		["DR_B0", "DR_C0", 22.0, "haul", _ramp_line(Vector3(-400, 15, -642), Vector3(-590, 30, -688)) + [DUMP_HAIRPIN[0], DUMP_HAIRPIN[1], DUMP_HAIRPIN[2], DUMP_HAIRPIN[3]]],
		["DR_C0", "DT_3", 22.0, "haul", _ramp_line(Vector3(-590, 30, -744), Vector3(-450, 40, -752)) + [Vector3(-450, 40, -752)] + _ramp_line(Vector3(-450, 40, -752), Vector3(-420, 42, -780), 12.0)],
		["DT_1", "DT_2", 22.0, "haul", []],
		["DT_2", "DT_3", 22.0, "haul", []],
		["DT_3", "DT_4", 22.0, "haul", []],
		["HJ", "ORE_J", 24.0, "haul", []],
		["ORE_J", "ROM", 24.0, "haul", []],
		["ROM", "FAB", 9.0, "service", [Vector3(318, 0, -166), Vector3(336, 0, -205), Vector3(352, 0, -252), Vector3(500, 0, -279), Vector3(648, 0, -305), Vector3(706, 0, -272)]],      # дорога вдоль магистрального конвейера к фабрике
		["HJ", "J_F", 24.0, "haul", []],
		["J_A2", "DISP", 10.0, "service", []],
		["J_F", "FUEL", 16.0, "service", []],
		["J_F", "PARK", 16.0, "service", []],
		["J_F", "J_M", 24.0, "haul", []],
		["J_M", "J_PK", 24.0, "haul", []],
		["J_PK", "J_W", 24.0, "haul", []],
		["J_M", "RMB_W", 16.0, "yard", []],
		["RMB_W", "RMB_YARD", 16.0, "yard", []],
		["RMB_YARD", "RMB_E", 16.0, "yard", []],
		["RMB_E", "J_A2", 12.0, "main", [Vector3(214, 0, 90)]],
		["J_W", "J_A", 12.0, "main", []],
		["J_A", "J_A2", 12.0, "main", []],
		["J_A2", "J_CAMP", 12.0, "main", []],
		["J_CAMP", "CAMP", 10.0, "main", []],
		["J_CAMP", "GATE", 12.0, "main", []],
		["GATE", "J_LF", 12.0, "main", []],
		["J_LF", "OUT", 12.0, "main", []],
		["J_LF", "LF_TOP", 10.0, "service", [Vector3(640, 0, 250)]],
		["LF_TOP", "LF", 10.0, "service", []],
	]

## Площадки, выравниваемые на рельефе: [x, z, w, d, y]
const PADS := [
	[55.0, 52.0, 100.0, 56.0, 0.0],     # линия готовности карьерных самосвалов
	[55.0, 8.0, 46.0, 34.0, 0.0],       # АЗС карьерной техники (на трассе выезда из карьера)
	[155.0, 78.0, 110.0, 92.0, 0.0],    # РМУ: боксы, склад ТМЦ/ГСМ, мойка, шиномонтаж, отходы, стоянка спецтехники
	[175.0, 166.0, 144.0, 42.0, 0.0],   # стоянка служебного транспорта и автобусов, АБК, диспетчерская, столовая
	[287.0, 195.0, 100.0, 98.0, 0.0],   # вахтовый городок «Ш»
	[245.0, -160.0, 110.0, 90.0, 0.0],   # приёмный бункер / рудный склад
	[205.0, -243.0, 130.0, 76.0, 0.0],   # дробильный комплекс и тыл рудного склада (CrusherPlant) — в стороне от дороги на отвал
	[800.0, -318.0, 280.0, 160.0, 1.4],  # фабрика: склад крупнодроблёной руды, главный корпус, сгустители (OverlandConveyor)
	[-450.0, -550.0, 460.0, 140.0, 0.0], # отвал вскрыши
	[345.0, 140.0, 34.0, 30.0, 0.0],    # КПП
	[44.0, -112.0, 40.0, 26.0, 0.0],    # стоянка буровых станков DML HP (подрядчик ТОО «Ken Group»)
	[389.0, 158.0, 52.0, 30.0, 0.0],    # парковка личного транспорта работников (за КПП)
	[-418.0, -222.0, 104.0, 34.0, -96.0], # площадки на дне карьера: полевое ТО (восток, ПМУ+ПРМ) и сварочный ремонт (запад, ПСП+АДД)
]
## Площадки с твёрдым покрытием, слитые с дорогами: [x0, z0, x1, z1, тип покрытия]
const PAVED := [
	[0.0, 48.0, 88.0, 76.0, "haul"],       # линия готовности самосвалов — примыкает к магистрали
	[31.0, -8.0, 88.0, 25.0, "haul"],      # АЗС карьерной техники — проезды вокруг островка
	[104.0, 30.0, 206.0, 56.0, "yard"],    # стоянка спецтехники, шиномонтаж, мойка — вдоль проезда площадки
	[104.0, 64.0, 206.0, 92.0, "yard"],    # площадка перед складом и боксами РМУ (пост ТО, разворот)
	[100.0, 144.0, 246.0, 163.0, "main"],  # площадь перед АБК, диспетчерской и столовой: стоянка служебного транспорта, остановка
	[236.0, 144.0, 340.0, 152.0, "main"],  # проезд вдоль городка до КПП
	[212.0, -168.0, 292.0, -124.0, "haul"],  # разгрузка на рудном складе: полотно дороги расширяется в площадку до отбойной стенки
	[362.0, 141.0, 414.0, 170.0, "main"],  # парковка личного транспорта работников за КПП, въезд с дороги
]
const ROM_DUMP := Vector3(250, 0, -165)
const DUMP_ZONE := {"x0": -660.0, "x1": -260.0, "z0": -610.0, "z1": -505.0}
## Действующий отвал вскрыши (тело прошлых лет) за площадкой отсыпки: три яруса 15 + 15 + 12 м, откосы под углом
## естественного откоса (36°), бермы 20–25 м, съезды 8–9 % серпантином; площадка отсыпки (DUMP_ZONE) — новый ярус у подошвы
const DUMP_BODY := {"x0": -745.0, "x1": -165.0, "z0": -935.0, "z1": -624.0, "r": 70.0}
const DUMP_BOX := {"x0": -800.0, "x1": -120.0, "z0": -972.0, "z1": -452.0}     # участок детальной сетки рельефа (2 м)
## Съезды на ярусы: [начало (x, высота, z), конец]
## Самосвалы поднимаются по ним на верхнюю площадку и разгружаются у северной бровки (периферийное бульдозерное отвалообразование)
## Разворот серпантина — R = 28 м (двустороннее движение: внутренней полосе хватает радиуса поворота самосвала);
## верхний съезд — въездная траншея в тело верхнего яруса до проезда вдоль фронта отсыпки
const DUMP_HAIRPIN := [Vector3(-590, 30, -688), Vector3(-609.8, 30, -696.2), Vector3(-618, 30, -716), Vector3(-609.8, 30, -735.8), Vector3(-590, 30, -744)]
const DUMP_RAMPS := [[Vector3(-232, 0, -612), Vector3(-400, 15, -642)], [Vector3(-400, 15, -642), Vector3(-590, 30, -688)],
	[DUMP_HAIRPIN[0], DUMP_HAIRPIN[1]], [DUMP_HAIRPIN[1], DUMP_HAIRPIN[2]], [DUMP_HAIRPIN[2], DUMP_HAIRPIN[3]], [DUMP_HAIRPIN[3], DUMP_HAIRPIN[4]],
	[Vector3(-590, 30, -744), Vector3(-450, 40, -752)], [Vector3(-450, 40, -752), Vector3(-420, 42, -780)]]   # траншея к проезду фронта подходит поперёк — не подрезает его
const DUMP_TOP_Y := 42.0
## Фронт отсыпки — северная бровка верхней площадки: места разгрузки вдоль неё (x), проезд вдоль фронта — z = −780
const DUMP_FRONT := {"x0": -585.0, "x1": -345.0, "road_z": -780.0}
static func _ramp_line(a: Vector3, b: Vector3, step := 18.0) -> Array:
	var out := []; var n := maxi(1, int(Vector2(b.x - a.x, b.z - a.z).length() / step))
	for k in range(1, n): out.append(a.lerp(b, float(k) / n))
	return out
const LANDFILL := {"x": 700.0, "z": 470.0, "r": 55.0, "depth": 14.0}
