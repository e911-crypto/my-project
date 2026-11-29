class_name AddWelder
extends TowTrailer
## Сварочный агрегат АДД-4004.6 И У1 «Искра» на одноосном шасси: дизель Д-242 (45,6 кВт / 62 л.с., 1800 об/мин),
## сварочный генератор 400 А (регулирование 60–430 А, U х.х. 95 В), вспомогательный генератор 4,2 кВА, бак 60 л.
## Кожух с жалюзи и боковыми дверями, радиатор спереди, панель управления и сварочные клеммы сзади.
## Буксируется УАЗ «Фермер» или ПРМ.

var fuel := 60.0
var running := false
var exhaust: CPUParticles3D

func _ready() -> void:
	L = 2.7; eye_h = 0.55; dims = Vector3(1.6, 1.9, 4.6)
	var k := Kit.new()
	var steel := _m(Color(0.22, 0.23, 0.25), 0.6, 0.5); var chrome := _m(Color(0.8, 0.8, 0.82), 0.2, 0.9)
	var rubber := _m(Color(0.06, 0.06, 0.06), 0.9); var body := _m(Color(0.33, 0.45, 0.52), 0.5, 0.15)
	var dark := _m(Color(0.12, 0.12, 0.13), 0.6); var yel := _m(Color(0.95, 0.75, 0.1), 0.45); var red := _m(Color(0.75, 0.1, 0.06), 0.5)
	# рама и ось с колёсами легкового размера, крылья
	for sx in [-0.42, 0.42]: k.box(steel, Vector3(0.1, 0.14, 2.5), Vector3(sx, 0.6, 0.15))
	k.cyl(steel, 0.05, 0.05, 1.5, Vector3(0, 0.33, 0), Vector3(0, 0, PI / 2))
	for sx in [-1.0, 1.0]:
		k.cyl(rubber, 0.33, 0.33, 0.2, Vector3(sx * 0.72, 0.33, 0), Vector3(0, 0, PI / 2), 20)
		k.cyl(chrome, 0.17, 0.17, 0.21, Vector3(sx * 0.72, 0.33, 0), Vector3(0, 0, PI / 2), 14)
		k.box(steel, Vector3(0.28, 0.04, 0.85), Vector3(sx * 0.72, 0.72, 0))
	# дышло (короткое) с петлёй и опорным колесом
	for sx in [-1.0, 1.0]: k.box(steel, Vector3(0.09, 0.1, 1.5), Vector3(sx * 0.2, 0.56, 1.95), Vector3(0, sx * 0.25, 0))
	k.cyl(chrome, 0.1, 0.1, 0.04, Vector3(0, 0.55, L), Vector3(PI / 2, 0, 0), 12)
	jack = Node3D.new(); jack.position = Vector3(0, 0.5, L - 0.5); add_child(jack)
	var kj := Kit.new(); kj.cyl(steel, 0.04, 0.04, 0.5, Vector3.ZERO); kj.cyl(rubber, 0.09, 0.09, 0.06, Vector3(0, -0.3, 0), Vector3(0, 0, PI / 2), 10); kj.build(jack)
	# кожух агрегата: корпус, скат крыши, жалюзи, двери с ручками, рым-болты
	k.box(body, Vector3(1.0, 1.1, 2.2), Vector3(0, 1.25, 0.15))
	k.box(body, Vector3(1.04, 0.06, 2.24), Vector3(0, 1.83, 0.15))
	for sx in [-1.0, 1.0]:
		for i in 6: k.box(dark, Vector3(0.02, 0.03, 0.55), Vector3(sx * 0.51, 1.0 + i * 0.1, 0.75))
		k.box(_m(Color(0.3, 0.41, 0.48), 0.5, 0.15), Vector3(0.02, 0.85, 0.9), Vector3(sx * 0.51, 1.25, -0.35))
		k.box(chrome, Vector3(0.03, 0.12, 0.03), Vector3(sx * 0.53, 1.25, -0.75))
		k.box(yel, Vector3(0.02, 0.12, 0.5), Vector3(sx * 0.515, 1.6, -0.35))
	for z in [-0.75, 1.05]: k.cyl(chrome, 0.05, 0.05, 0.02, Vector3(0, 1.9, z), Vector3(PI / 2, 0, 0), 10)
	# радиатор спереди, выхлопная труба с колпачком, крышка бака
	k.box(dark, Vector3(0.8, 0.75, 0.03), Vector3(0, 1.2, 1.27))
	for i in 8: k.box(steel, Vector3(0.8, 0.02, 0.02), Vector3(0, 0.88 + i * 0.09, 1.29))
	k.cyl(steel, 0.05, 0.05, 0.55, Vector3(0.3, 2.1, 0.6)); k.box(steel, Vector3(0.14, 0.02, 0.14), Vector3(0.3, 2.4, 0.6), Vector3(0.4, 0, 0))
	k.cyl(dark, 0.06, 0.06, 0.05, Vector3(-0.3, 1.88, 0.9))
	# панель управления сзади: амперметр, регулятор тока, клеммы «+» и «−», розетка 220 В
	k.box(dark, Vector3(0.8, 0.6, 0.03), Vector3(0, 1.3, -0.97))
	k.cyl(_m(Color(0.9, 0.9, 0.85), 0.3), 0.07, 0.07, 0.02, Vector3(-0.2, 1.45, -0.99), Vector3(PI / 2, 0, 0), 14)
	k.cyl(dark, 0.05, 0.05, 0.05, Vector3(0.15, 1.45, -1.0), Vector3(PI / 2, 0, 0), 12)
	k.cyl(red, 0.04, 0.04, 0.06, Vector3(-0.2, 1.12, -1.0), Vector3(PI / 2, 0, 0), 10); k.cyl(dark, 0.04, 0.04, 0.06, Vector3(0.05, 1.12, -1.0), Vector3(PI / 2, 0, 0), 10)
	k.box(_m(Color(0.1, 0.25, 0.55), 0.4), Vector3(0.1, 0.1, 0.04), Vector3(0.28, 1.12, -1.0))
	# сварочные кабели, смотанные на крюках
	for sx in [-1.0, 1.0]:
		var pts := []
		for i in 13:
			var a := i * TAU / 12.0
			pts.append(Vector3(sx * 0.53, 0.95 + 0.17 * sin(a), 0.35 + 0.17 * cos(a)))
		k.tube(dark, pts, 0.018)
	k.build(self)
	var lab := Label3D.new(); lab.text = "ИСКРА  АДД-4004"; lab.font_size = 56; lab.pixel_size = 0.0022; lab.modulate = Color(0.1, 0.1, 0.1)
	lab.position = Vector3(0.525, 1.6, 0.45); lab.rotation.y = PI / 2; add_child(lab)
	var lab2 := lab.duplicate(); lab2.position = Vector3(-0.525, 1.6, 0.45); lab2.rotation.y = -PI / 2; add_child(lab2)
	exhaust = CPUParticles3D.new(); exhaust.emitting = false; exhaust.amount = 24; exhaust.lifetime = 2.5; exhaust.position = Vector3(0.3, 2.42, 0.6)
	var qm := QuadMesh.new(); qm.size = Vector2(0.35, 0.35); var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.3, 0.3, 0.32, 0.3)
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; sm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	qm.material = sm; exhaust.mesh = qm; exhaust.direction = Vector3.UP; exhaust.initial_velocity_min = 1.0; exhaust.initial_velocity_max = 1.6; exhaust.gravity = Vector3(0.3, 0.2, 0)
	exhaust.scale_amount_max = 2.0; add_child(exhaust)
	_collider(Vector3(1.5, 1.9, 2.6), Vector3(0, 1.0, 0.2))

func set_running(on: bool) -> void:
	running = on; exhaust.emitting = on
	status_text = "Работает: сварка (до 400 А)" if on else "Остановлен"

## Расход топлива Д-242 под сварочной нагрузкой ≈ 6 л/ч (расчётное значение)
func burn(hours: float) -> void:
	fuel = maxf(0.0, fuel - 6.0 * hours)
