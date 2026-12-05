class_name FigureRig
extends Node3D
## ЛИЗА СО СКЕЛЕТОМ (детальная модель по фото): движения задаются программно, волосы качает физика.
##
## Скелет: таз — поясница — грудь — шея — голова, руки с пальцами, ноги, носки ботинок. Все кости в покое ориентированы по осям
## модели (x — влево от неё, y — вверх, z — вперёд), поэтому поза — это просто углы в градусах: «бедро −60 по x» — нога вперёд.
## Волосы: 44 цепочки по 5 костей (направляющие) качает HairSim (hair_sim.gd): инерция от любого движения головы и тела (прыжок,
## бег, шаг, наклон), сила тяжести, упругость у корней, препятствия (голова, шея, плечи, спина), ветер с порывами. Пряди привязаны
## к двум ближайшим направляющим; мелкую рябь кончиков на ветру добавляет шейдер прядей.

const GLB := "res://assets/heads/figure_rig.glb"
const META := "res://assets/heads/figure_rig.json"
const G_ACC := 9.81

var skel: Skeleton3D
var hair: HairSim                  # физика волос (hair_sim.gd)
var meta := {}
var bone := {}                     # имя кости -> номер
var anim := "idle"
var t := 0.0
var wind := Vector3.ZERO           # ветер в мировых осях, м/с (0 — штиль; 4–6 — свежий; 10+ — сильный)
var hair_on := true
var soft: Array = []                # мягкие ткани: пружины на костях soft_* (как у остальных персонажей)
var _rest := {}                    # номер -> Transform3D глобального покоя
var _blink := 2.2
var _blinkers: Array = []          # [MeshInstance3D, номер формы «моргание»]
var _pelvis_rest := Vector3.ZERO
var _cache := {}
var _wt := 0.0

static func available() -> bool:
	return ResourceLoader.exists(GLB) and FileAccess.file_exists(META)

func _ready() -> void:
	meta = JSON.parse_string(FileAccess.get_file_as_string(META))
	var n: Node3D = (load(GLB) as PackedScene).instantiate(); add_child(n)
	FigureModel.setup_materials(n, 1.0, 0.0)
	skel = n.find_children("*", "Skeleton3D", true, false)[0]
	for i in skel.get_bone_count():
		bone[skel.get_bone_name(i)] = i; _rest[i] = skel.get_bone_global_rest(i)
	_pelvis_rest = skel.get_bone_rest(bone["pelvis"]).origin
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		var bi := mi.find_blend_shape_by_name("blink")
		if bi >= 0: _blinkers.append([mi, bi])
	_setup_hair()
	_setup_soft()

# ------------------------------------------------------------------ волосы
func _setup_hair() -> void:
	hair = HairSim.new(skel, bone["head"])
	var kg := int(meta["hair"]["guides"]); var nb := int(meta["hair"]["bones"])
	for g in kg:
		var ch := PackedInt32Array()
		for j in nb + 1: ch.append(bone["hair%02d_%d" % [g, j]])
		hair.add_chain(ch)
	for c in meta["colliders"]: hair.add_collider(bone[c["bone"]], _v3(c["a"]), _v3(c["b"]), float(c["r"]))

func _v3(a) -> Vector3: return Vector3(a[0], a[1], a[2])

# ------------------------------------------------------------------ мягкие ткани
## Те же пружины и те же параметры, что у остальных персонажей (Warehouse.Worker.SOFT_F — женские, по биомеханике ходьбы в плотной
## одежде): кость soft_* смещается против ускорения своей родительской кости (шаг, толчок, приземление, остановка), возвращается
## пружиной с затуханием, ход мягко ограничен. Дополнительно учтён вес: при наклоне корпуса ткань смещается к настоящему отвесу.
func _setup_soft() -> void:
	for nm in ["soft_chest", "soft_belly", "soft_glute_L", "soft_glute_R"]:
		if not bone.has(nm): continue
		var pr: Array = Warehouse.Worker.SOFT_F[nm.replace("_L", ".L").replace("_R", ".R")]; var i: int = bone[nm]; var par := skel.get_bone_parent(i)
		soft.append({"i": i, "par": par, "rest": skel.get_bone_rest(i).origin, "x": Vector3.ZERO, "v": Vector3.ZERO, "w": TAU * float(pr[0]), "z": float(pr[1]),
			"lim": float(pr[2]), "pp": Vector3.ZERO, "pv": Vector3.ZERO, "pa": Vector3.ZERO, "ok": false, "g0": (_rest[par] as Transform3D).basis.inverse() * Vector3.DOWN})

func _soft_step(dt: float) -> void:
	dt = minf(dt, 0.05)
	for sb in soft:
		var pg: Transform3D = skel.global_transform * skel.get_bone_global_pose(sb.par)
		var pp: Vector3 = pg * (sb.rest as Vector3)
		if not sb.ok: sb.pp = pp; sb.pv = Vector3.ZERO; sb.pa = Vector3.ZERO; sb.ok = true
		# настоящее ускорение точки крепления (м/с²), сглаженное за ~1/30 с — результат не зависит от частоты кадров
		var pv: Vector3 = (pp - sb.pp) / dt; var a_raw: Vector3 = ((pv - sb.pv) / dt).limit_length(40.0)
		sb.pp = pp; sb.pv = pv
		sb.pa = (sb.pa as Vector3).lerp(a_raw, 1.0 - exp(-dt * 30.0))
		var bi := pg.basis.orthonormalized().inverse(); var al: Vector3 = bi * (sb.pa as Vector3)
		var gl: Vector3 = (bi * Vector3.DOWN - (sb.g0 as Vector3)) * G_ACC                # вес при наклоне корпуса
		var w2: float = sb.w
		sb.v += (-(sb.x as Vector3) * w2 * w2 - (sb.v as Vector3) * 2.0 * float(sb.z) * w2 - al + gl) * dt
		var lim: float = sb.lim
		sb.x = sb.x + sb.v * dt
		if (sb.x as Vector3).length() > 2.5 * lim: sb.x = (sb.x as Vector3).limit_length(2.5 * lim); sb.v *= 0.5
		var xl: float = (sb.x as Vector3).length()
		var vis: Vector3 = sb.x * (lim * tanh(xl / lim) / xl) if xl > 1e-6 else Vector3.ZERO
		skel.set_bone_pose_position(sb.i, (sb.rest as Vector3) + vis)

# ------------------------------------------------------------------ позы
## pose: {"кость": Vector3(градусы x, y, z)}; имя без _L/_R — обе стороны (правая зеркально). Возврат к покою — пустой словарь.
func apply_pose(pose: Dictionary) -> void:
	for nm in bone:
		if String(nm).begins_with("hair") or String(nm).begins_with("soft_"): continue
		var i: int = bone[nm]; var e := Vector3.ZERO; var s := String(nm)
		if pose.has(s): e = pose[s]
		elif s.ends_with("_L") and pose.has(s.trim_suffix("_L")): e = pose[s.trim_suffix("_L")]
		elif s.ends_with("_R") and pose.has(s.trim_suffix("_R")): var q: Vector3 = pose[s.trim_suffix("_R")]; e = Vector3(q.x, -q.y, -q.z)
		var r := Basis.from_euler(Vector3(deg_to_rad(e.x), deg_to_rad(e.y), deg_to_rad(e.z)))
		var p := skel.get_bone_parent(i); var gr: Basis = (_rest[i] as Transform3D).basis
		var pr: Basis = (_rest[p] as Transform3D).basis if p >= 0 else Basis.IDENTITY
		skel.set_bone_pose_rotation(i, (pr.inverse() * r * gr).get_rotation_quaternion())

static func mix(a: Dictionary, b: Dictionary, k: float) -> Dictionary:
	var o := {}
	for key in a: o[key] = (a[key] as Vector3).lerp(b.get(key, Vector3.ZERO), k)
	for key in b:
		if not o.has(key): o[key] = Vector3.ZERO.lerp(b[key], k)
	return o

## опора: смещение таза, при котором подошвы стоят на земле, а носки не скользят. Возврат: Vector3(0, подъём, сдвиг вперёд)
func _ground_offset() -> Vector3:
	skel.set_bone_pose_position(bone["pelvis"], _pelvis_rest)
	var low := 1e9; var bz := 0.0; var bz0 := 0.0
	for sd in ["L", "R"]:
		var s: Dictionary = meta["sole"][sd]
		for key in ["heel", "ball", "tip"]:
			var bn: int = bone[("toe_" if key == "tip" else "foot_") + sd]
			var p: Vector3 = skel.get_bone_global_pose(bn) * ((_rest[bn] as Transform3D).affine_inverse() * _v3(s[key]))
			low = minf(low, p.y)
			if key == "ball": bz += p.z * 0.5; bz0 += float(s[key][2]) * 0.5
	return Vector3(0.0, -low, bz0 - bz)

static func ease_io(x: float) -> float: x = clampf(x, 0.0, 1.0); return x * x * (3.0 - 2.0 * x)
static func ease_in(x: float) -> float: x = clampf(x, 0.0, 1.0); return x * x
static func ease_out(x: float) -> float: x = clampf(x, 0.0, 1.0); return 1.0 - (1.0 - x) * (1.0 - x)

# --- прыжок на месте: присед с замахом рук — толчок — полёт (по баллистике) — приземление с амортизацией — выпрямление.
## Таз в опоре движется по законам постоянной силы: в толчке разгоняется от нуля до скорости отрыва g·T/2, после касания
## тормозится от скорости падения до нуля — без скачков скорости на отрыве и на касании. Поза ног подбирается под эту высоту
## (таблица «доля перехода — высота таза»). Касание — носками, пятки опускаются по мере сгибания; корпус, голова и руки идут
## с запаздыванием и отвечают на удар затухающим кивком, после выпрямления — короткая осадка.
const JUMP_LEN := 2.7
const J_FLIGHT := 0.50                                       # номинальное время полёта, с (высота подъёма g·T²/8 ≈ 0,31 м)
const J_START := 0.24                                        # начало приседа, с
const J_DIP := 0.42                                          # длительность приседа, с
const J_RISE := 0.62                                         # выпрямление после амортизации, с
const P_STAND := {}
const P_CROUCH := {"pelvis": Vector3(20, 0, 0), "spine": Vector3(12, 0, 0), "chest": Vector3(8, 0, 0), "neck": Vector3(-12, 0, 0), "head": Vector3(-14, 0, 0),
	"thigh": Vector3(-78, 0, 0), "shin": Vector3(100, 0, 0), "foot": Vector3(-42, 0, 0), "upperarm": Vector3(48, 0, 6), "forearm": Vector3(-25, 0, 0)}
const P_TAKEOFF := {"pelvis": Vector3(4, 0, 0), "spine": Vector3(-4, 0, 0), "chest": Vector3(-4, 0, 0), "head": Vector3(-4, 0, 0),
	"thigh": Vector3(4, 0, 0), "shin": Vector3(4, 0, 0), "foot": Vector3(34, 0, 0), "toe": Vector3(-36, 0, 0), "upperarm": Vector3(-140, 0, 8), "forearm": Vector3(-20, 0, 0)}
const P_APEX := {"pelvis": Vector3(-2, 0, 0), "spine": Vector3(-2, 0, 0), "head": Vector3(-6, 0, 0),
	"thigh": Vector3(-28, 0, 0), "shin": Vector3(58, 0, 0), "foot": Vector3(22, 0, 0), "upperarm": Vector3(-160, 0, 14), "forearm": Vector3(-12, 0, 0)}
const P_PRELAND := {"pelvis": Vector3(6, 0, 0), "thigh": Vector3(-16, 0, 0), "shin": Vector3(14, 0, 0), "foot": Vector3(26, 0, 0), "toe": Vector3(-10, 0, 0),
	"upperarm": Vector3(-100, 0, 12), "forearm": Vector3(-25, 0, 0)}
const P_LAND := {"pelvis": Vector3(19, 0, 0), "spine": Vector3(12, 0, 0), "chest": Vector3(8, 0, 0), "neck": Vector3(-9, 0, 0), "head": Vector3(-12, 0, 0),
	"thigh": Vector3(-72, 0, 0), "shin": Vector3(96, 0, 0), "foot": Vector3(-41, 0, 0), "upperarm": Vector3(-48, 0, 10), "forearm": Vector3(-38, 0, 0)}

## таблица высоты таза вдоль перехода a → b и моменты фаз (считаются один раз)
func _jump_prepare() -> void:
	if _cache.has("j"): return
	var tabs := {}
	for pair in [["push", P_CROUCH, P_TAKEOFF], ["land", P_PRELAND, P_LAND]]:
		var tab := []
		for i in 33: apply_pose(mix(pair[1], pair[2], i / 32.0)); tab.append(_ground_offset().y)
		tabs[pair[0]] = tab
	var h_c: float = tabs["push"][0]; var h_t: float = tabs["push"][32]; var h_p: float = tabs["land"][0]; var h_l: float = tabs["land"][32]
	var v0 := 0.5 * G_ACC * J_FLIGHT
	var t1 := J_START + J_DIP                                  # низ приседа
	var t2 := t1 + 2.0 * (h_t - h_c) / v0                      # отрыв: разгон от нуля до v0 с постоянным ускорением
	var vc := sqrt(v0 * v0 + 2.0 * G_ACC * maxf(0.0, h_t - h_p))   # скорость в момент касания (таз ниже, чем на отрыве, — ноги подогнуты)
	var tc := t2 + (v0 + vc) / G_ACC                           # касание носками
	var tb := tc + 2.0 * (h_p - h_l) / vc                      # низ амортизации: торможение с постоянным ускорением
	_cache["j"] = {"tabs": tabs, "h_c": h_c, "h_t": h_t, "h_p": h_p, "h_l": h_l, "v0": v0, "vc": vc, "t1": t1, "t2": t2, "tc": tc, "tb": tb, "ts": tb + J_RISE}
	if contact_dbg: print("  прыжок: низ приседа %.2f с, отрыв %.2f, касание %.2f, низ амортизации %.2f, стойка %.2f; ход таза в толчке %.0f мм, в амортизации %.0f мм; торможение %.1f g" % [
		t1, t2, tc, tb, tb + J_RISE, (h_t - h_c) * 1000.0, (h_p - h_l) * 1000.0, vc / (tb - tc) / G_ACC])

## доля перехода, при которой таз стоит на высоте h (обращение таблицы)
func _jump_k(tab: Array, h: float) -> float:
	var up: bool = float(tab[32]) > float(tab[0])
	for i in 32:
		var a := float(tab[i]); var b := float(tab[i + 1])
		if (up and h <= b) or (not up and h >= b):
			return (i + clampf((h - a) / (b - a) if absf(b - a) > 1e-6 else 0.0, 0.0, 1.0)) / 32.0
	return 1.0

func _jump_key(tt: float) -> Dictionary:
	var j: Dictionary = _cache["j"]
	if tt < J_START: return P_STAND
	if tt < j.t1: return mix(P_STAND, P_CROUCH, ease_io((tt - J_START) / J_DIP))
	if tt < j.t2:
		var x: float = (tt - j.t1) / (j.t2 - j.t1)
		return mix(P_CROUCH, P_TAKEOFF, _jump_k(j.tabs["push"], lerpf(j.h_c, j.h_t, x * x)))
	var apex: float = 0.5 * (j.t2 + j.tc)
	if tt < apex: return mix(P_TAKEOFF, P_APEX, ease_io((tt - j.t2) / (apex - j.t2)))
	if tt < j.tc: return mix(P_APEX, P_PRELAND, ease_io((tt - apex) / (j.tc - apex)))
	if tt < j.tb:
		var tau: float = tt - j.tc; var tl: float = j.tb - j.tc
		return mix(P_PRELAND, P_LAND, _jump_k(j.tabs["land"], j.h_p - j.vc * tau + 0.5 * j.vc * tau * tau / tl))
	if tt < j.ts: return mix(P_LAND, P_STAND, ease_io((tt - j.tb) / J_RISE))
	return P_STAND

const J_LAG := [[["spine", "chest"], 0.035], [["upperarm"], 0.05], [["neck", "head"], 0.075], [["forearm"], 0.10]]   # запаздывание звеньев, с
func _jump_pose(tt: float) -> Dictionary:
	var j: Dictionary = _cache["j"]
	var o := _jump_key(tt).duplicate()
	for g in J_LAG:
		var late := _jump_key(maxf(0.0, tt - float(g[1])))
		for k in g[0]:
			if late.has(k): o[k] = late[k]
			else: o.erase(k)
	var add := {}
	var ti: float = tt - j.tc
	if ti > 0.0:                                                # отклик на удар о землю: кивок головы, подача груди, руки — затухающее колебание
		var imp := exp(-ti / 0.16) * sin(TAU * ti / 0.42)
		add = {"head": Vector3(7.0 * imp, 0, 0), "neck": Vector3(3.0 * imp, 0, 0), "chest": Vector3(3.0 * imp, 0, 0), "spine": Vector3(1.5 * imp, 0, 0),
			"upperarm": Vector3(6.0 * imp, 0, 0), "forearm": Vector3(-9.0 * imp, 0, 0)}
	var xs: float = (tt - (j.ts - 0.12)) / 0.5
	if xs > 0.0 and xs < 1.0:                                   # осадка после выпрямления
		var s := pow(sin(PI * xs), 2.0)
		for kv in [["thigh", Vector3(-3.0 * s, 0, 0)], ["shin", Vector3(6.0 * s, 0, 0)], ["foot", Vector3(-3.0 * s, 0, 0)], ["pelvis", Vector3(1.0 * s, 0, 0)]]:
			add[kv[0]] = (add.get(kv[0], Vector3.ZERO) as Vector3) + (kv[1] as Vector3)
	for k in add: o[k] = (o.get(k, Vector3.ZERO) as Vector3) + (add[k] as Vector3)
	return o

func _anim_jump(tt: float) -> void:
	tt = fmod(tt, JUMP_LEN)
	_jump_prepare(); var j: Dictionary = _cache["j"]
	apply_pose(_jump_pose(tt)); var off := _ground_offset()
	var tau: float = tt - j.t2
	if tau > 0.0 and tt < j.tc + 0.05:
		off.y = maxf(off.y, j.h_t + j.v0 * tau - 0.5 * G_ACC * tau * tau)
	skel.set_bone_pose_position(bone["pelvis"], _pelvis_rest + off)

# --- стойка: дыхание и лёгкое покачивание
func _anim_idle(tt: float) -> void:
	var b := sin(tt * 1.6)
	apply_pose({"chest": Vector3(-1.2 * b, 0, 0), "spine": Vector3(0.5 * b, 0, 0), "head": Vector3(1.5 * sin(tt * 0.7), 4.0 * sin(tt * 0.45), 0), "upperarm": Vector3(1.5 * b, 0, 0.8 * b)})
	skel.set_bone_pose_position(bone["pelvis"], _pelvis_rest + _ground_offset())

# --- наклон вперёд и выпрямление (проверка: волосы свешиваются по отвесу, а не идут за головой)
func _anim_bend(tt: float) -> void:
	var k := 0.5 - 0.5 * cos(TAU * fmod(tt, 4.0) / 4.0)
	apply_pose(mix(P_STAND, {"pelvis": Vector3(38, 0, 0), "spine": Vector3(22, 0, 0), "chest": Vector3(16, 0, 0), "neck": Vector3(8, 0, 0), "head": Vector3(6, 0, 0),
		"thigh": Vector3(-34, 0, 0), "shin": Vector3(6, 0, 0), "foot": Vector3(-10, 0, 0), "upperarm": Vector3(-70, 0, 4), "forearm": Vector3(-12, 0, 0)}, k))
	skel.set_bone_pose_position(bone["pelvis"], _pelvis_rest + _ground_offset())

# --- шаг и бег на месте: фазы ног в противофазе, руки — навстречу ногам; таз опирается на нижнюю точку подошв
func _anim_gait(tt: float, run: bool) -> void:
	var per := 0.72 if run else 1.08; var ph := TAU * tt / per; var pose := {}
	var sw := 34.0 if run else 22.0; var kn := 78.0 if run else 46.0; var lean := 9.0 if run else 3.0
	for sd in ["L", "R"]:
		var p := ph + (0.0 if sd == "L" else PI); var s := sin(p); var c := cos(p)
		var flex := maxf(0.0, c)                                           # перенос ноги: колено согнуто
		pose["thigh_" + sd] = Vector3(-lean - sw * s - (26.0 if run else 6.0) * flex, 0, 0)
		pose["shin_" + sd] = Vector3(6.0 + kn * flex * flex, 0, 0)
		pose["foot_" + sd] = Vector3(lean + sw * 0.55 * s - 8.0 * flex + (14.0 if run else 6.0) * maxf(0.0, -c), 0, 0)
		pose["toe_" + sd] = Vector3(-18.0 * maxf(0.0, -c) * maxf(0.0, s), 0, 0)
		var m := -1.0 if sd == "L" else 1.0
		pose["upperarm_" + sd] = Vector3((sw * 0.9) * s - (10.0 if run else 0.0), 0, m * -3.0)
		pose["forearm_" + sd] = Vector3(-(75.0 if run else 14.0) - 10.0 * maxf(0.0, -s), 0, 0)
	pose["pelvis"] = Vector3(lean, 5.0 * sin(ph), 0); pose["spine"] = Vector3(lean * 0.4, -3.0 * sin(ph), 0); pose["chest"] = Vector3(0, -5.0 * sin(ph), 0)
	pose["neck"] = Vector3(-lean * 0.6, 2.0 * sin(ph), 0); pose["head"] = Vector3(-lean * 0.5, 1.0 * sin(ph), 0)
	apply_pose(pose); var off := _ground_offset()
	if run: off.y += 0.05 * absf(sin(ph + 0.6))                            # фаза полёта у бега
	off.z = 0.0
	skel.set_bone_pose_position(bone["pelvis"], _pelvis_rest + off)

# ------------------------------------------------------------------ сидя за пультом: работа, рация, подпись документа
## Таз — на сиденье кресла (seat_hip: высота и вынос тазобедренных суставов в осях фигуры), бёдра вперёд, голени вниз, стопы на полу.
## Кисть ставится в заданную точку: треугольник плечо–локоть–кисть решается по длинам костей, локоть — в сторону pole;
## ладонь и пальцы кисти — по заданным направлениям; поворот предплечья подбирается под кисть.
var seat_hip := Vector2(0.512, -0.05)          # y над полом, z относительно начала координат кресла
var desk_y := 0.75                              # высота столешницы над полом
var desk_z := 0.50                              # ближний край столешницы (вперёд от начала координат кресла)
var props := {}                                 # предметы в руке: "radio", "pen"
const P_SIT := {"thigh_L": Vector3(-86, 7, 0), "thigh_R": Vector3(-86, -7, 0), "shin": Vector3(88, 0, 0), "foot": Vector3(-2, 0, 0)}

func _set_global_basis(i: int, b: Basis) -> void:
	var pb := skel.get_bone_global_pose(skel.get_bone_parent(i)).basis.orthonormalized()
	skel.set_bone_pose_rotation(i, (pb.inverse() * b.orthonormalized()).get_rotation_quaternion())

func _rp(nm: String) -> Vector3: return (_rest[bone[nm]] as Transform3D).origin

## «Правильные» оси кости руки в покое (кости в модели ориентированы по осям модели, а сама рука в покое слегка отведена):
## y — против направления кости, x — ось сгиба локтя. Для кисти: y — против пальцев, z — вдоль костяшек к большому пальцу, x — из ладони
## наружу у правой руки (у левой — в тыльную сторону).
func _arm_frame(a: String, b: String) -> Basis:
	var y := -(_rp(b) - _rp(a)).normalized(); var x := (Vector3.RIGHT - y * y.x).normalized()
	return Basis(x, y, x.cross(y))

func hand_frame(sd: String) -> Basis:
	var y := -(_rp("middle1_" + sd) - _rp("hand_" + sd)).normalized(); var kz := (_rp("index1_" + sd) - _rp("pinky1_" + sd)).normalized()
	var x := y.cross(kz).normalized()
	return Basis(x, y, x.cross(y))

## оси кисти по направлениям: пальцы и ладонь (наружу из ладони)
static func hand_axes(sd: String, fingers: Vector3, palm: Vector3) -> Basis:
	var y := -fingers.normalized(); var x := (palm - y * palm.dot(y)).normalized() * (1.0 if sd == "R" else -1.0)
	return Basis(x, y, x.cross(y))

## sd: "L"/"R"; wrist — точка запястья в осях скелета; pole — куда смотрит локоть; bh — оси кисти (hand_axes)
func _ik_arm(sd: String, wrist: Vector3, pole: Vector3, bh: Basis) -> void:
	var nu := "upperarm_" + sd; var nf := "forearm_" + sd; var nh := "hand_" + sd
	var a := skel.get_bone_global_pose(bone[nu]).origin
	var la := (_rp(nf) - _rp(nu)).length(); var lb := (_rp(nh) - _rp(nf)).length()
	var d := wrist - a; var dist := clampf(d.length(), absf(la - lb) + 0.005, la + lb - 0.004); var dir := d.normalized()
	var ca := clampf((la * la + dist * dist - lb * lb) / (2.0 * la * dist), -1.0, 1.0)
	pole = pole.normalized() * 0.6 + bh.y                     # локоть тянется за кистью (bh.y — против пальцев): запястье не заломлено
	var perp := (pole - dir * pole.dot(dir)).normalized()
	var e := a + dir * (la * ca) + perp * (la * sqrt(1.0 - ca * ca)); var h := a + dir * dist
	var u := (e - a).normalized(); var f := (h - e).normalized()
	# плечо: ось сгиба локтя — по нормали плоскости руки, локоть гнётся как шарнир, рукав не скручивается
	var hinge := f.cross(u).normalized()
	var fu := Basis(hinge, -u, hinge.cross(-u).normalized())
	_set_global_basis(bone[nu], fu * _arm_frame(nu, nf).inverse())
	var ff := Basis(hinge, -f, hinge.cross(-f).normalized())
	# предплечье докручивается вокруг своей оси под кисть (пронация/супинация), не больше 100°
	var n1 := bh.x - f * bh.x.dot(f)
	if n1.length() > 0.05:
		ff = Basis(f, clampf(ff.x.signed_angle_to(n1.normalized(), f), -1.75, 1.75)) * ff
	_set_global_basis(bone[nf], ff * _arm_frame(nf, nh).inverse())
	_set_global_basis(bone[nh], bh * hand_frame(sd).inverse())

## сгиб пальцев вокруг линии костяшек: градусы для трёх фаланг (+ сведение); thumb — [приведение к ладони, сгиб 1, сгиб 2, сгиб 3, отведение в сторону]
func _digit(sd: String, fn: String, c: Array) -> void:
	var sx := 1.0 if sd == "R" else -1.0
	var ax := Vector3(-0.31 * sx, 0.0, 0.95).normalized(); var axt := Vector3(0.0, 0.70, 0.71).normalized()
	for k in 3:
		var i: int = bone["%s%d_%s" % [fn, k + 1, sd]]; var r: Basis
		if fn == "thumb":
			r = Basis(axt, deg_to_rad(float(c[k + 1])) * sx)
			if k == 0:
				r = Basis(Vector3(0, 1, 0), deg_to_rad(float(c[0])) * sx) * r
				if c.size() > 4: r = Basis(Vector3(1, 0, 0), -deg_to_rad(float(c[4]))) * r          # отведение большого пальца от указательного
		else:
			r = Basis(ax, deg_to_rad(float(c[k])) * sx)
			if k == 0 and c.size() > 3: r = Basis(Vector3(1, 0, 0), deg_to_rad(float(c[3]))) * r          # сведение пальца: + к мизинцу, − к большому
		skel.set_bone_pose_rotation(i, r.get_rotation_quaternion())

func _fingers(sd: String, curl: Dictionary) -> void:
	for fn in curl: _digit(sd, fn, curl[fn])

# ------------------------------------------------------------------ контакт: ничего не проходит сквозь предметы
## Препятствия — скруглённые бруски: неподвижные (подлокотники, столешница, пульт) и привязанные к кости (рация в ладони).
## Правило: кисть, пальцы и предплечье не входят в предмет. Рука: если ладонь, запястье или предплечье оказываются внутри —
## запястье отодвигается наружу и рука решается заново. Пальцы: каждый палец сгибается от раскрытого положения к заданному
## только до касания (так пальцы ложатся на поверхность и обхватывают предмет, а не проходят сквозь него).
var obstacles: Array = []           # {"bone": номер кости или −1, "xf": Transform3D центра бруска, "half": Vector3, "r": скругление}
var contact_dbg := false
var contact_depth := 0.0            # наибольшее оставшееся заглубление, м (для проверки; должно быть 0)
const OPEN := {"index": [-4, 2, 2], "middle": [-4, 2, 2], "ring": [-4, 2, 2], "pinky": [-4, 2, 2], "thumb": [-22, -6, 0, 0, 0]}
const DIGIT_R := {"index": [0.0080, 0.0070, 0.0062], "middle": [0.0084, 0.0074, 0.0064], "ring": [0.0078, 0.0068, 0.0060], "pinky": [0.0070, 0.0060, 0.0054], "thumb": [0.0105, 0.0090, 0.0078]}

func add_box(center: Transform3D, size: Vector3, rounding := 0.0, on_bone := -1) -> void:
	obstacles.append({"bone": on_bone, "xf": center, "half": size * 0.5 - Vector3.ONE * rounding, "r": rounding})

func _sdf(p: Vector3, held := true) -> float:
	var best := 1e9
	for o in obstacles:
		var xf: Transform3D = o.xf
		if int(o.bone) >= 0:
			if not held: continue
			xf = skel.get_bone_global_pose(o.bone) * xf
		var q: Vector3 = (xf.affine_inverse() * p).abs() - (o.half as Vector3)
		best = minf(best, Vector3(maxf(q.x, 0.0), maxf(q.y, 0.0), maxf(q.z, 0.0)).length() + minf(maxf(q.x, maxf(q.y, q.z)), 0.0) - float(o.r))
	return best

func _sdf_normal(p: Vector3) -> Vector3:
	var e := 0.002
	return Vector3(_sdf(p + Vector3(e, 0, 0), false) - _sdf(p - Vector3(e, 0, 0), false), _sdf(p + Vector3(0, e, 0), false) - _sdf(p - Vector3(0, e, 0), false),
		_sdf(p + Vector3(0, 0, e), false) - _sdf(p - Vector3(0, 0, e), false)).normalized()

## заглубление пальца: точки по фалангам (суставы, середины, кончик) с радиусом пальца
func _digit_depth(sd: String, fn: String) -> float:
	var r: Array = DIGIT_R[fn]; var g: Array = []
	for k in 3: g.append(skel.get_bone_global_pose(bone["%s%d_%s" % [fn, k + 1, sd]]))
	var tip: Vector3 = (g[2] as Transform3D) * ((_rp("%s3_%s" % [fn, sd]) - _rp("%s2_%s" % [fn, sd])).normalized() * (0.026 if fn == "thumb" else 0.021))
	var p1: Vector3 = g[0].origin; var p2: Vector3 = g[1].origin; var p3: Vector3 = g[2].origin
	var d := 0.0
	for e in [[p1.lerp(p2, 0.5), r[0]], [p2, r[1]], [p2.lerp(p3, 0.5), r[1]], [p3, r[2]], [p3.lerp(tip, 0.5), r[2]], [tip, float(r[2]) * 0.9]]:
		d = maxf(d, float(e[1]) - _sdf(e[0]))
	return d

## палец сгибается от раскрытого положения к заданному до касания с препятствием — сустав за суставом, как при настоящем
## хвате: основная фаланга ложится на предмет, затем средняя огибает его край, затем кончик. Найденный сгиб запоминается (_grip).
var _grip := {}
func _close_digit(sd: String, fn: String, target: Array, open_pose: Dictionary = {}) -> void:
	var key := sd + fn
	if _grip.has(key): _digit(sd, fn, _grip[key]); return
	var op: Array = open_pose.get(fn, OPEN[fn]); var n := target.size(); var c := []
	for i in n: c.append(float(op[i]) if i < op.size() else 0.0)
	var tol := 0.0004
	if fn != "thumb" and n > 3: c[3] = target[3]                    # сведение пальца не подбирается
	var from_open := open_pose.has(fn)                             # для пальца задано раскрытое положение — он подводится к предмету от него
	_digit(sd, fn, target)                                         # заданное положение свободно — берётся как есть
	if not from_open and _digit_depth(sd, fn) <= tol:
		_grip[key] = target
		if contact_dbg: print("  палец %s_%s: заданный сгиб свободен" % [fn, sd])
		return
	# согнутые пальцы, которые касаются стола тыльной стороной (письмо): от заданного сгиба к кулаку — первое свободное положение
	var fist: Array = [60, 20, 40, 50, 0] if fn == "thumb" else [88, 102, 66]
	for s in range(1, 9 if not from_open else 0):
		var cf := []
		for i in n: cf.append(lerpf(float(target[i]), float(fist[i]) if i < fist.size() else float(target[i]), s / 8.0))
		_digit(sd, fn, cf)
		if _digit_depth(sd, fn) <= tol:
			_grip[key] = cf
			if contact_dbg: print("  палец %s_%s: подогнут к кулаку на %d/8: %s" % [fn, sd, s, str(cf.map(func(v): return snappedf(v, 1.0)))])
			return
	_digit(sd, fn, c); var d0 := _digit_depth(sd, fn)
	if d0 > tol:                                                   # раскрытое положение уже в предмете — ищется свободное, ближайшее к заданному
		var cands := []
		if fn == "thumb":
			for a0 in [-45, -25, 0, 20, 40, 60, 80, 100]:
				for a4 in [-20, 0, 20, 40, 60, 80]:
					for a1 in [-15, 0, 15]: cands.append([a0, a1, 0, 0, a4])
		else:
			for a0 in [-10, -20, -30]: cands.append([a0, 0, 0])
		var best := c; var bd := d0; var bcost := 1e9
		for cand in cands:
			var cc := []; var cost := 0.0
			for i in n: cc.append(float(cand[i]) if i < cand.size() else float(target[i])); cost += absf(float(cc[i]) - float(target[i]))
			_digit(sd, fn, cc); var d := _digit_depth(sd, fn)
			if (d <= tol and (bd > tol or cost < bcost)) or (bd > tol and d < bd): best = cc; bd = d; bcost = cost
		c = best; d0 = bd; _digit(sd, fn, c)
	for idx in ([4, 0, 1, 2, 3] if fn == "thumb" else [0, 1, 2]):
		if idx >= n: continue
		var a0 := float(c[idx]); var a1 := float(target[idx]); var lo := 0.0; var hi := -1.0
		for s in range(1, 11):
			c[idx] = lerpf(a0, a1, s / 10.0); _digit(sd, fn, c)
			if _digit_depth(sd, fn) > maxf(tol, d0): hi = s / 10.0; break
			lo = s / 10.0
		if hi >= 0.0:
			for i in 6:
				var mid := (lo + hi) * 0.5; c[idx] = lerpf(a0, a1, mid); _digit(sd, fn, c)
				if _digit_depth(sd, fn) > maxf(tol, d0): hi = mid
				else: lo = mid
		c[idx] = lerpf(a0, a1, lo)
	_digit(sd, fn, c); var left := _digit_depth(sd, fn); contact_depth = maxf(contact_depth, left); _grip[key] = c
	if contact_dbg: print("  палец %s_%s: сгиб %s, остаток %.2f мм" % [fn, sd, str(c.map(func(v): return snappedf(v, 1.0))), left * 1000.0])

## заглубление руки без пальцев: запястье, пясть, костяшки, предплечье, локоть — относительно неподвижных препятствий
func _arm_depth(sd: String) -> Array:
	var gh := skel.get_bone_global_pose(bone["hand_" + sd]); var ge := skel.get_bone_global_pose(bone["forearm_" + sd]).origin
	var pts := [[gh.origin, 0.021], [ge.lerp(gh.origin, 0.75), 0.027], [ge.lerp(gh.origin, 0.45), 0.034], [ge, 0.040]]
	for fn in ["index", "middle", "ring", "pinky"]:
		var k: Vector3 = skel.get_bone_global_pose(bone["%s1_%s" % [fn, sd]]).origin
		pts.append([k, 0.0115]); pts.append([gh.origin.lerp(k, 0.5), 0.0135])
	pts.append([skel.get_bone_global_pose(bone["thumb1_" + sd]).origin, 0.0135])
	var d := 0.0; var at := Vector3.ZERO
	for e in pts:
		var dd := float(e[1]) - _sdf(e[0], false)
		if dd > d: d = dd; at = e[0]
	return [d, at]

## рука в точку с проверкой контакта: кисть и предплечье выталкиваются из препятствий, пальцы сгибаются до касания; если палец
## не помещается ни в каком положении — запястье приподнимается от поверхности и хват решается заново
var _lift := {}
func place_arm(sd: String, wrist: Vector3, pole: Vector3, bh: Basis, curl: Dictionary, open_pose: Dictionary = {}) -> void:
	wrist += _lift.get(sd, Vector3.ZERO)
	for it in 6:
		_ik_arm(sd, wrist, pole, bh); _fingers(sd, OPEN)
		var r := _arm_depth(sd)
		if float(r[0]) <= 0.0003: break
		wrist += _sdf_normal(r[1]) * (float(r[0]) + 0.0005)
	contact_depth = maxf(contact_depth, float(_arm_depth(sd)[0]))
	if contact_dbg and _grip.size() < 10: print("  рука %s: остаток %.2f мм, запястье %s" % [sd, float(_arm_depth(sd)[0]) * 1000.0, wrist.snapped(Vector3.ONE * 0.001)])
	var solved := _grip.has(sd + String(curl.keys()[0]))
	for fn in curl: _close_digit(sd, fn, curl[fn], open_pose)
	if solved: return
	for it in 4:
		var worst := 0.0; var wf := ""
		for fn in curl:
			var d := _digit_depth(sd, fn)
			if d > worst: worst = d; wf = fn
		if worst <= 0.0006: break
		var at := skel.get_bone_global_pose(bone["%s2_%s" % [wf, sd]]).origin
		var up := _sdf_normal(at) * (worst + 0.0005); _lift[sd] = (_lift.get(sd, Vector3.ZERO) as Vector3) + up; wrist += up
		if contact_dbg: print("  рука %s приподнята на %.1f мм из-за пальца %s" % [sd, (worst + 0.0005) * 1000.0, wf])
		_ik_arm(sd, wrist, pole, bh)
		for fn in curl: _grip.erase(sd + fn)
		contact_depth = 0.0
		for fn in curl: _close_digit(sd, fn, curl[fn], open_pose)

func _anim_sit(tt: float, kind: String) -> void:
	var b := sin(tt * 1.5); var pose := P_SIT.duplicate()
	var hip_rest: Vector3 = (_rest[bone["thigh_L"]] as Transform3D).origin
	match kind:
		"radio": pose.merge({"pelvis": Vector3(-4, 0, 0), "spine": Vector3(3, -3, 0), "chest": Vector3(2 - 0.8 * b, -4, 0), "neck": Vector3(4, 6, 0), "head": Vector3(2, 10, -3)})
		"sign": pose.merge({"pelvis": Vector3(6, 0, 0), "spine": Vector3(9, 0, 0), "chest": Vector3(8 - 0.8 * b, 3, 0), "neck": Vector3(12, -4, 0), "head": Vector3(16, -6, 0)})
		_: pose.merge({"pelvis": Vector3(-6, 0, 0), "spine": Vector3(2, 0, 0), "chest": Vector3(2 - 0.8 * b, 0, 0), "head": Vector3(1.5 * sin(tt * 0.7), 4.0 * sin(tt * 0.45), 0)})
	apply_pose(pose)
	skel.set_bone_pose_position(bone["pelvis"], _pelvis_rest + Vector3(0, seat_hip.x - hip_rest.y, seat_hip.y - hip_rest.z))
	var head := skel.get_bone_global_pose(bone["head"])
	var relax := {"index": [24, 32, 20], "middle": [28, 36, 22], "ring": [32, 40, 24], "pinky": [36, 42, 26], "thumb": [6, 10, 14, 16]}
	if _grip.is_empty(): contact_depth = 0.0
	# предплечье на подлокотнике, кисть расслабленно лежит на его переднем крае: пальцы свешиваются с края, большой — на накладке
	var rest_arm := func(sd: String) -> void:
		var s := 1.0 if sd == "L" else -1.0
		place_arm(sd, Vector3(0.250 * s, 0.720, 0.165), Vector3(0.45 * s, -0.2, -0.85), hand_axes(sd, Vector3(-0.10 * s, -0.16, 0.98), Vector3(0.10 * s, -1, -0.1)), relax)
	match kind:
		"radio":
			# правая рука держит рацию перед губами: задняя стенка в ладони, пальцы обхватывают корпус слева (клавиша передачи под
			# указательным и средним), большой палец — справа; корпус лежит в ладони наискось, верх рации — у губ, антенна — у виска
			var front := (head.basis * Vector3(0.22, 0.10, -1.0)).normalized()                       # лицевая сторона рации — к лицу
			var up := (head.basis * Vector3(-0.20, 1.0, -0.22)); up = (up - front * up.dot(front)).normalized()
			var rw := Basis(front, up.cross(front), up)                                             # оси рации: x — лицо, z — верх
			var c := head * Vector3(-0.034, -0.026, 0.178)                                           # центр корпуса: верх рации — напротив губ, сбоку
			var bh := rw * RADIO_IN_HAND.basis.inverse()
			place_arm("R", c - bh * RADIO_IN_HAND.origin, Vector3(-0.55, -1.0, 0.1), bh,
				{"index": [20, 95, 60], "middle": [20, 95, 60], "ring": [20, 95, 60], "pinky": [22, 95, 60], "thumb": [78, 4, 40, 50, 30]},
				{"thumb": [78, -8, 0, 0, 75]})                                                       # большой палец подходит к корпусу сбоку
			rest_arm.call("L")
		"sign":
			# правая рука пишет: ручка в трёх пальцах, остриё на линии подписи, ребро ладони — на листе; левая придерживает лист
			var tip := sign_tip()
			# хват тремя пальцами (углы и положение ручки в кисти подобраны решателем tests/figure_anim.gd --pensolve): подушечка
			# указательного — на корпусе в 34 мм от острия, подушечка большого — сбоку, боковая сторона конечной фаланги среднего —
			# снизу, корпус лежит на основании указательного; безымянный и мизинец подогнуты, ребро ладони — у листа.
			var bh := hand_axes("R", Vector3(0.26, 0.0, 0.97), Vector3(0.50, -0.85, -0.13))
			place_arm("R", tip - bh * PEN_TIP, Vector3(-0.8, -0.5, -0.4), bh,
				{"index": [16.5, 59.5, 25.1, 16.0], "middle": [20.0, 47.6, 55.0, -12.0], "ring": [40, 66, 48, -8], "pinky": [46, 68, 48, -8], "thumb": [8.0, 0.4, 0.0, 30.9, -30.5]})
			place_arm("L", Vector3(0.150, desk_y + 0.024, desk_z + 0.085), Vector3(0.8, -0.5, -0.4), hand_axes("L", Vector3(-0.42, -0.10, 0.90), Vector3(0, -1, 0.05)),
				{"index": [30, 30, 20], "middle": [30, 30, 20], "ring": [30, 30, 20], "pinky": [30, 30, 20], "thumb": [10, 10, 12, 12]})
		_:
			rest_arm.call("L"); rest_arm.call("R")

## препятствия кресла диспетчера (models/props/dispatch_chair.glb): накладки подлокотников; стол — столешница и стенка пульта
func add_seat_obstacles(with_desk := true) -> void:
	for s in [-1.0, 1.0]: add_box(Transform3D(Basis.IDENTITY, Vector3(0.25 * s, 0.679, 0.055)), Vector3(0.086, 0.034, 0.432), 0.008)
	if with_desk:
		add_box(Transform3D(Basis.IDENTITY, Vector3(0, desk_y - 0.015, desk_z + 0.425)), Vector3(6.0, 0.03, 0.85), 0.004)
		add_box(Transform3D(Basis.IDENTITY, Vector3(0, (desk_y - 0.03) * 0.5, desk_z + 0.15 + 0.35)), Vector3(6.0, desk_y - 0.03, 0.70))

## положение рации в «правильных» осях кисти правой руки: корпус лежит в ладони наискось (верх — к основанию указательного пальца)
const RADIO_TILT := 12.0
static var RADIO_IN_HAND := Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(RADIO_TILT)), Vector3(0.0315, -0.076, 0.040))

## точка на столе под остриём ручки (конец недописанной подписи) в осях фигуры
func sign_tip() -> Vector3: return Vector3(-0.045, desk_y + 0.0015, desk_z + 0.115)

## ручка в «правильных» осях кисти правой руки: остриё PEN_TIP перед кончиками пальцев, корпус идёт через точку PEN_REST у основания
## указательного пальца и дальше назад над перепонкой большого пальца
const PEN_TIP := Vector3(0.0678, -0.1339, 0.0053)
const PEN_REST := Vector3(-0.0328, -0.0645, 0.0471)
static func pen_in_hand() -> Transform3D:
	var y := (PEN_REST - PEN_TIP).normalized(); var x := y.cross(Vector3(0, 0, 1)).normalized()
	return Transform3D(Basis(x, y, x.cross(y)), PEN_TIP)

## предмет в руке: узел ставится в «правильные» оси кисти (hand_frame): x — из ладони (правая рука), y — против пальцев, z — к большому пальцу
func hold(nm: String, node: Node3D, sd := "R") -> void:
	var at := BoneAttachment3D.new(); skel.add_child(at); at.bone_name = "hand_" + sd
	var fr := Node3D.new(); fr.transform = Transform3D(hand_frame(sd), Vector3.ZERO); at.add_child(fr); fr.add_child(node); props[nm] = node
	if nm == "pen": add_box(Transform3D(hand_frame(sd), Vector3.ZERO) * node.transform * Transform3D(Basis.IDENTITY, Vector3(0, 0.071, 0)), Vector3(0.0092, 0.142, 0.0092), 0.004, bone["hand_" + sd])
	if nm == "radio": add_box(Transform3D(hand_frame(sd), Vector3.ZERO) * node.transform * Transform3D(Basis.IDENTITY, Vector3(0, 0, 0.0)), Vector3(0.034, 0.058, 0.118), 0.004, bone["hand_" + sd])

func play(name: String) -> void:
	anim = name; t = 0.0; _grip.clear(); _lift.clear()

func _process(dt: float) -> void:
	t += dt
	match anim:
		"jump": _anim_jump(t)
		"bend": _anim_bend(t)
		"walk": _anim_gait(t, false)
		"run": _anim_gait(t, true)
		"sit", "sit_radio", "sit_sign": _anim_sit(t, anim.trim_prefix("sit").trim_prefix("_"))
		_: _anim_idle(t)
	_soft_step(dt)
	if hair_on:
		hair.step(dt, wind)
		if FigureModel.hair_mat != null:                                   # мелкая рябь кончиков на ветру — в шейдере прядей
			FigureModel.hair_mat.set_shader_parameter("flutter", (global_transform.basis.inverse() * wind) * 0.0011)
			FigureModel.hair_mat.set_shader_parameter("flutter_time", t)
	_blink -= dt
	var bv := 0.0
	if _blink < 0.0:
		bv = sin(PI * clampf(-_blink / 0.16, 0.0, 1.0))
		if _blink < -0.16: _blink = randf_range(2.2, 4.5)
	for e in _blinkers: (e[0] as MeshInstance3D).set_blend_shape_value(e[1], bv)
