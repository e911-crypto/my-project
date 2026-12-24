class_name HoistDrive
extends RefCounted
## Подъём кузова гидроцилиндрами под нагрузкой: скорость задаёт подача насоса, давление — момент кузова и лежащих в нём камней.
## Данные Komatsu: подъём 13 с, опускание 14 с, клапан 20,6 МПа; два двухступенчатых цилиндра: расточки 215 и 180 мм, ходы 1045 + 1040 мм.
## ОЦЕНКА: масса кузова 16 т, его центр тяжести, упругость масла 1,4 ГПа.
const P_MAX := 20.6e6
const M_BODY := 16000.0
const C_BODY := Vector3(0, 0.62, 2.05)          # от оси опрокидывания
const A1 := 2.0 * 0.0363050                     # площадь двух цилиндров на первой ступени, м²
const A2 := 2.0 * 0.0254469
const Q_PUMP := (A1 * 1.045 + A2 * 0.948) / 12.3      # с плавным началом и концом выходит 13 с
var t: HaulTruck
var load_k: RockLoad
var th := 0.0            # угол подъёма, рад
var cmd := 0.0           # рычаг: 1 — подъём, −1 — опускание, 0 — удержание
var valve := 0.0
var p := 0.0             # давление, Па
var defl := 0.0          # просадка на сжатии масла, рад
var dv := 0.0
var c_ch: Vector3
var k0 := []
var hoist

func _init(truck: HaulTruck, r: RockLoad) -> void:
	t = truck; load_k = r; hoist = t.cyls[0]; if t.hd != null: t.hd.ext_mass = true
	c_ch = (HaulDrive.COM_E * t.empty_mass - M_BODY * (t.body_pivot.position + C_BODY)) / (t.empty_mass - M_BODY)
	for w in t.wheels: k0.append([w.suspension_stiffness, w.damping_compression, w.damping_relaxation])

func length(a: float) -> float: return (t.body_pivot.position + Basis(Vector3.RIGHT, -a) * (hoist.t_local as Vector3) - (hoist.b as Vector3)).length()

func step(dt: float) -> void:
	var s := load_k.state(); var l := length(th); var ext: float = l - hoist.l0; var arm := (length(th + 0.002) - l) / 0.002; var area := A1 if ext < 1.045 else A2
	var cb := Basis(Vector3.RIGHT, -th) * C_BODY; var mo: float = M_BODY * 9.81 * cb.z + s.moment      # против подъёма
	valve = move_toward(valve, cmd, dt / 0.6); p = maxf(0.0, mo / (arm * area)); var v := 0.0
	if valve > 0.0: v = valve * Q_PUMP / area * clampf((P_MAX - p) / 1.2e6, 0.0, 1.0) * clampf((1.993 - ext) / 0.10, 0.0 if ext > 1.9925 else 0.12, 1.0)
	elif valve < 0.0: v = valve * (1.993 / 13.0) * clampf(ext / 0.12, 0.0 if ext < 0.0005 else 0.10, 1.0)
	th = clampf(th + v / arm * dt, 0.0, TruckV2.DUMP)
	var ko := arm * arm * area * area * 1.4e9 / maxf(0.02, area * ext + 0.03); var want := mo / ko if th > 0.004 else 0.0      # масло сжимается: кузов слегка пружинит, когда порода сходит
	for i in 4: dv += ((want - defl) * 340.0 - dv * 9.0) * dt / 4.0; defl += dv * dt / 4.0
	t.body_pivot.rotation.x = -maxf(0.0, th - clampf(defl, -0.02, 0.05))
	# масса и центр тяжести машины — по камням, которые ещё в кузове: подвеска просаживается и отпускает сама
	var m: float = t.empty_mass + s.kg_l; t.mass = m; t.load_t = s.kg / 1000.0
	t.center_of_mass = (c_ch * (t.empty_mass - M_BODY) + (t.body_pivot.position + cb) * M_BODY + (s.c as Vector3) * s.kg_l) / m
	if t.hd != null: t.hd.push = (s.f as Vector3).dot(t.fwd())
	if s.kg > s.kg_l: t.apply_force(s.f, s.fp - t.global_position)      # свободная порода давит на днище
	if t.hd != null: t.hd.idle = 750.0 + 1250.0 * clampf(valve, 0.0, 1.0) * clampf(p / 3.0e6 + 0.5, 0.5, 1.0); return                                  # подвеску по массе ведёт HaulDrive
	var kk := 100000.0 / m                                  # жёсткость подвески в Godot — на единицу массы; настоящая — постоянная
	for i in t.wheels.size(): var w: VehicleWheel3D = t.wheels[i]; w.suspension_stiffness = k0[i][0] * kk; w.damping_compression = k0[i][1] * sqrt(kk); w.damping_relaxation = k0[i][2] * sqrt(kk)
