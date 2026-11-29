class_name Pmu
extends TowTrailer
## ПМУ — передвижная моечная установка на одноосном прицепе: утеплённая цистерна воды 6 м³,
## отсек аппарата высокого давления с дизельным подогревом воды (работа при морозе), генератор,
## барабан шланга, дышло со сцепной петлёй и опорным колесом. Буксируется погрузчиком.
## Начало координат — центр оси на грунте, +z — к дышлу.

var water := 6.0                       # м³ в цистерне
var spray: CPUParticles3D
var steam: CPUParticles3D

func _ready() -> void:
	number = "ПМУ-1"
	var k := Kit.new(); var M := Kit.mats()
	var steel := _m(Color(0.22, 0.23, 0.25), 0.6, 0.5); var orange := _m(Color(0.95, 0.45, 0.08), 0.5)
	var tank := _m(Color(0.86, 0.88, 0.9), 0.35, 0.3); var blue := _m(Color(0.12, 0.3, 0.62), 0.5)
	var rubber := _m(Color(0.06, 0.06, 0.06), 0.9); var red := _m(Color(0.75, 0.08, 0.06), 0.5)
	var refl := _m(Color(0.95, 0.85, 0.2), 0.3); var chrome := _m(Color(0.8, 0.8, 0.82), 0.2, 0.9)
	# рама: лонжероны, поперечины, дышло-«треугольник», сцепная петля
	for sx in [-0.55, 0.55]: k.box(steel, Vector3(0.14, 0.2, 5.6), Vector3(sx, 0.78, 0.2))
	for z in [-2.4, -1.2, 0.0, 1.2, 2.4]: k.box(steel, Vector3(1.24, 0.12, 0.12), Vector3(0, 0.78, z))
	_drawbar(k, steel, chrome, rubber)
	# ось, рессоры, колёса, крылья с брызговиками
	k.cyl(steel, 0.07, 0.07, 2.0, Vector3(0, 0.45, 0), Vector3(0, 0, PI / 2))
	for sx in [-1.0, 1.0]:
		k.box(steel, Vector3(0.09, 0.12, 1.3), Vector3(sx * 0.55, 0.58, 0))
		k.cyl(rubber, 0.45, 0.45, 0.3, Vector3(sx * 0.98, 0.45, 0), Vector3(0, 0, PI / 2), 22)
		k.cyl(chrome, 0.24, 0.24, 0.31, Vector3(sx * 0.98, 0.45, 0), Vector3(0, 0, PI / 2), 16)
		k.box(steel, Vector3(0.4, 0.05, 1.25), Vector3(sx * 0.98, 1.0, 0))
		k.box(rubber, Vector3(0.38, 0.4, 0.02), Vector3(sx * 0.98, 0.72, -0.62))
	# утеплённая цистерна воды (горизонтальная, с ложементами, люком и лестницей)
	k.cyl(tank, 0.82, 0.82, 3.4, Vector3(0, 1.75, -0.6), Vector3(PI / 2, 0, 0), 28)
	for z in [-2.3, 1.1]: k.cyl(steel, 0.84, 0.84, 0.06, Vector3(0, 1.75, z), Vector3(PI / 2, 0, 0), 28)
	for z in [-1.9, -0.6, 0.7]: k.box(steel, Vector3(1.5, 0.16, 0.14), Vector3(0, 0.95, z))
	k.cyl(steel, 0.25, 0.25, 0.14, Vector3(0, 2.6, -0.6), Vector3.ZERO, 16)
	for i in 5: k.box(steel, Vector3(0.4, 0.03, 0.05), Vector3(0, 1.05 + i * 0.32, -2.42))
	for sx in [-0.2, 0.2]: k.box(steel, Vector3(0.04, 1.6, 0.04), Vector3(sx, 1.75, -2.42))
	k.box(blue, Vector3(0.02, 0.22, 3.0), Vector3(0.83, 1.75, -0.6)); k.box(blue, Vector3(0.02, 0.22, 3.0), Vector3(-0.83, 1.75, -0.6))
	# отсек аппарата высокого давления (утеплённый, оранжевый) с подогревателем и генератором
	k.box(orange, Vector3(2.0, 1.75, 1.5), Vector3(0, 1.75, 2.0))
	k.box(steel, Vector3(2.04, 0.08, 1.54), Vector3(0, 2.66, 2.0))
	for sx in [-1.0, 1.0]:
		k.box(_m(Color(0.85, 0.4, 0.07), 0.5), Vector3(0.02, 1.4, 0.65), Vector3(sx * 1.01, 1.72, 1.65))   # двери отсека
		k.box(chrome, Vector3(0.03, 0.04, 0.16), Vector3(sx * 1.03, 1.72, 1.9))
		k.box(_m(Color(0.15, 0.15, 0.16), 0.6), Vector3(0.02, 0.35, 0.45), Vector3(sx * 1.01, 1.95, 2.4))  # жалюзи
	k.cyl(steel, 0.07, 0.07, 0.7, Vector3(0.6, 2.95, 2.3)); k.cyl(steel, 0.11, 0.07, 0.12, Vector3(0.6, 3.32, 2.3))  # дымоход подогревателя
	k.box(_m(Color(0.1, 0.1, 0.1), 0.5), Vector3(0.5, 0.3, 0.02), Vector3(0, 2.2, 2.76))                             # пульт
	# барабан шланга высокого давления, пистолет-распылитель, держатель
	k.cyl(red, 0.36, 0.36, 0.42, Vector3(-1.15, 1.35, 0.55), Vector3(0, 0, PI / 2), 22)
	for d in [-0.22, 0.22]: k.cyl(steel, 0.42, 0.42, 0.03, Vector3(-1.15 + d, 1.35, 0.55), Vector3(0, 0, PI / 2), 22)
	k.box(chrome, Vector3(0.06, 0.06, 0.9), Vector3(1.08, 1.55, 0.6), Vector3(0.3, 0, 0))
	# фонари, катафоты, светоотражающая лента, номер
	for sx in [-0.95, 0.95]:
		k.box(red, Vector3(0.22, 0.1, 0.05), Vector3(sx, 0.9, -2.55)); k.box(_m(Color(1, 0.6, 0.1), 0.3), Vector3(0.1, 0.06, 0.05), Vector3(sx, 1.02, -2.55))
	for z in [-2.0, -1.0, 0.0, 1.0]: k.box(refl, Vector3(0.02, 0.06, 0.5), Vector3(0.84, 1.35, z - 0.1))
	k.build(self)
	var lab := Label3D.new(); lab.text = "ПМУ-1  ПЕРЕДВИЖНАЯ МОЕЧНАЯ УСТАНОВКА"; lab.font_size = 64; lab.pixel_size = 0.0028
	lab.position = Vector3(0.84, 1.98, -0.6); lab.rotation.y = PI / 2; lab.modulate = Color(0.1, 0.25, 0.55); add_child(lab)
	var lab2 := lab.duplicate(); lab2.position = Vector3(-0.84, 1.98, -0.6); lab2.rotation.y = -PI / 2; add_child(lab2)
	_collider(Vector3(2.2, 2.4, 5.4), Vector3(0, 1.4, 0.3))
	spray = _particles(Color(0.75, 0.88, 1.0, 0.8), 0.06, 260, 0.9, Vector3(0, -9.8, 0))
	steam = _particles(Color(0.95, 0.96, 0.98, 0.35), 0.9, 60, 3.5, Vector3(0, 0.6, 0))

func _particles(c: Color, size: float, n: int, life: float, grav: Vector3) -> CPUParticles3D:
	var p := CPUParticles3D.new(); p.emitting = false; p.amount = n; p.lifetime = life
	var mesh: PrimitiveMesh = SphereMesh.new() if size < 0.2 else QuadMesh.new()
	if mesh is SphereMesh: mesh.radius = size; mesh.height = size * 2.0
	else: mesh.size = Vector2(size, size)
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if mesh is QuadMesh: m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mesh.material = m; p.mesh = mesh
	p.direction = Vector3(0, 0, 1); p.spread = 9.0; p.initial_velocity_min = 9.0 if size < 0.2 else 0.5; p.initial_velocity_max = 13.0 if size < 0.2 else 1.5
	p.gravity = grav; p.scale_amount_min = 0.6; p.scale_amount_max = 1.6
	p.top_level = true; add_child(p)   # частицы в мировых координатах
	return p

## Мойка машины: оператор обходит её с пистолетом-распылителем; пар от подогретой воды на морозе
func wash(v: Node3D, sec: float) -> float:
	status_text = "Мойка №%s" % v.get("number")
	var b: Basis = v.global_transform.basis; var c: Vector3 = v.global_position + Vector3(0, 2.2, 0)
	var spots := [b.x * 6.0 + b.z * 3.0, b.x * 6.0 - b.z * 3.0, -b.z * 8.0, -b.x * 6.0 - b.z * 3.0, -b.x * 6.0 + b.z * 3.0, b.z * 9.0]
	spray.emitting = true; steam.emitting = true
	var used := 0.0
	var per: float = sec / spots.size()
	for s in spots:
		var from: Vector3 = c + s + Vector3(0, -0.6, 0)
		spray.global_transform = Transform3D(Basis.looking_at(c - from + Vector3(0, -1.2, 0), Vector3.UP, true), from)
		steam.global_position = c + s * 0.6
		await get_tree().create_timer(per, false).timeout
		used += 0.35
	spray.emitting = false; steam.emitting = false
	water = maxf(0.0, water - used)
	status_text = "Мойка завершена"
	return used
