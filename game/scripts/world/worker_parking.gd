class_name WorkerParking
extends SiteProps
## Парковка личного легкового транспорта работников — за КПП, у выезда с площадки (вне охраняемой зоны):
## два ряда мест с разметкой, проезд, освещение, указатели, ограждение; на местах — машины работников (зимой под снегом).

const X0 := 368.0
const X1 := 410.0
const ZA := 150.0      # ряд А (носом к проезду, на юг... по оси z+)
const ZB := 165.0      # ряд Б
const STALL := 2.7
var rng := RandomNumberGenerator.new()
const COLORS := [Color(0.85, 0.86, 0.88), Color(0.1, 0.1, 0.11), Color(0.55, 0.57, 0.6), Color(0.6, 0.08, 0.08), Color(0.12, 0.22, 0.45),
	Color(0.9, 0.9, 0.92), Color(0.32, 0.33, 0.35), Color(0.75, 0.62, 0.42), Color(0.15, 0.35, 0.2)]

func decorate() -> void:
	M = Kit.mats(); k = Kit.new(); rng.seed = 345
	var line := _mat(Color(0.95, 0.95, 0.95), 0.6)
	var n := int((X1 - X0) / STALL)
	for row in [[ZA, 0.0], [ZB, PI]]:
		var z: float = row[0]; var rot: float = row[1]
		for i in n + 1:
			var x := X0 + i * STALL
			k.box(line, Vector3(0.12, 0.012, 5.0), Vector3(x, _y(x, z) + 0.06, z))
		k.box(line, Vector3(n * STALL, 0.012, 0.12), Vector3((X0 + X1) * 0.5, _y(X0, z) + 0.06, z + (2.5 if rot == 0.0 else -2.5)))
		for i in n:
			var x := X0 + STALL * 0.5 + i * STALL
			wheel_stop(x, z - (2.2 if rot == 0.0 else -2.2))
			if rng.randf() < 0.72: _car(x, z, rot + (0.0 if rng.randf() < 0.85 else PI), rng.randi() % 10)
	# освещение, указатели, ограждение
	for x in [X0 + 4.0, (X0 + X1) * 0.5, X1 - 4.0]: lamp(x, (ZA + ZB) * 0.5, 0.0)
	board(X0 - 3.0, 147.0, -PI / 2.0, 3.4, 1.1, m_blue, "Парковка личного автотранспорта работников\\nСкорость 5 км/ч · Глушите двигатель", 0.12)
	rsign(X0 - 1.0, 144.5, PI / 2.0, "info", "P")
	fence(X0 - 2.0, 170.5, X1 + 2.0, 170.5); fence(X1 + 2.0, 146.0, X1 + 2.0, 170.5)
	k.build(self)

## Легковой автомобиль работника: седан/хэтчбек (Kit) или внедорожник/пикап (модель), снег на крыше
func _car(x: float, z: float, rot: float, kind: int) -> void:
	var y := _y(x, z)
	if kind >= 7:   # внедорожники и пикапы — готовые модели
		var spec: Dictionary = [{"kind": "patriot"}, {"kind": "hilux"}, {"kind": "l200"}][kind - 7]
		spec.number = ""; spec.model = ""
		var a := AuxVehicle.create(spec); add_child(a); a.place(Vector3(x, 0, z), rot)
		return
	var b := Basis(Vector3.UP, rot); var r := Vector3(0, rot, 0)
	var body := _mat(COLORS[rng.randi() % COLORS.size()], 0.35); body.metallic = 0.5
	var glass := _mat(Color(0.12, 0.16, 0.2), 0.1); var tyre := _mat(Color(0.06, 0.06, 0.06), 0.9)
	var hatch := kind % 3 == 0
	var L := 4.0 if hatch else 4.6
	k.box(body, Vector3(1.78, 0.62, L), Vector3(x, y + 0.6, z), r)
	k.box(body, Vector3(1.6, 0.56, L * (0.62 if hatch else 0.5)), Vector3(x, y + 1.18, z) + b * Vector3(0, 0, -0.25 if hatch else -0.1), r)
	k.box(glass, Vector3(1.62, 0.44, L * (0.6 if hatch else 0.48)), Vector3(x, y + 1.2, z) + b * Vector3(0, 0, -0.25 if hatch else -0.1), r)
	k.box(m_snow_mat(), Vector3(1.5, 0.06, L * (0.58 if hatch else 0.46)), Vector3(x, y + 1.49, z) + b * Vector3(0, 0, -0.25 if hatch else -0.1), r)
	for sx in [-0.8, 0.8]:
		for sz in [L * 0.32, -L * 0.32]:
			k.cyl(tyre, 0.32, 0.32, 0.22, Vector3(x, y + 0.32, z) + b * Vector3(sx, 0, sz), Vector3(0, rot, PI / 2.0), 14)
	for sx in [-0.6, 0.6]:
		k.box(_mat(Color(1, 1, 0.9), 0.2), Vector3(0.35, 0.12, 0.04), Vector3(x, y + 0.75, z) + b * Vector3(sx, 0, L * 0.5), r)
		k.box(_mat(Color(0.7, 0.05, 0.05), 0.3), Vector3(0.35, 0.12, 0.04), Vector3(x, y + 0.8, z) + b * Vector3(sx, 0, -L * 0.5), r)

var _snow: StandardMaterial3D
func m_snow_mat() -> StandardMaterial3D:
	if _snow == null: _snow = _mat(Color(0.95, 0.96, 0.98), 0.8)
	return _snow
