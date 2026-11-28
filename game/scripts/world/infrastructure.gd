class_name Infrastructure
extends Node3D
## Здания и сооружения промплощадки (п. 86): компактный генплан по образцу горных предприятий —
## тяжёлая промзона у выезда из карьера (АЗС карьерной техники, линия готовности, РМУ, склады, мойка, шиномонтаж),
## внутренняя дорога лёгкого транспорта, административная зона (АБК, диспетчерская, столовая, стоянка служебного
## транспорта), жилая зона — городок из одноэтажных контейнеров в форме «Ш» (вид сверху), КПП на въезде.

const MOD_L := 6.06   # 20-футовый жилой модуль
const MOD_W := 2.44
const MOD_H := 2.6
var M: Dictionary
var gy0 := 0.0

func _gy(x: float, z: float) -> float:
	return G.world.terrain.height_at(x, z)

func _mat(c: Color, r := 0.7, m := 0.0) -> StandardMaterial3D:
	var s := StandardMaterial3D.new(); s.albedo_color = c; s.roughness = r; s.metallic = m; return s

func _sign(text: String, pos: Vector3, size := 0.6, col := Color(1, 0.85, 0.25), bill := true, rot_y := 0.0) -> void:
	var l := Label3D.new(); l.text = text; l.font_size = 64; l.pixel_size = size / 64.0; l.modulate = col
	l.outline_size = 8; l.outline_modulate = Color(0, 0, 0, 0.85); l.position = pos
	if bill: l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	else: l.rotation.y = rot_y
	add_child(l)

func build() -> void:
	M = Kit.mats()
	_fuel_bay(Vector3(55, 0, 8))
	_wash_bay(Vector3(190, 0, 42))
	_tyre_bay(Vector3(160, 0, 43))
	_admin(Vector3(170, 0, 168))
	_dispatch(Vector3(200, 0, 168))
	_canteen(Vector3(228, 0, 168))
	_camp_sh(Vector3(287, 0, 160))
	_bus_stop(Vector3(248, 0, 150))
	_gate(Vector3(345, 0, 140))

## Жилой модуль: корпус, рёбра, дверь, окно, кондиционер, ступени, номер
const BLD := "res://assets/models/buildings/"
var _mm := {}   # модель → [Transform3D] (модули городка — MultiMesh, одна отрисовка на тип)

## Детальная модель здания (Blender) вместо коробок; фасад со входом — в −z. false — модели нет.
func _glb(name: String, o: Vector3, rot_y := 0.0) -> bool:
	var path := BLD + name + ".glb"
	if not ResourceLoader.exists(path): return false
	var mi := GlbModel.load_merged(path)
	var y := _gy(o.x, o.z)
	mi.position = Vector3(o.x, y, o.z); mi.rotation.y = rot_y
	add_child(mi)
	var bb: AABB = mi.mesh.get_aabb()
	var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new()
	bs.size = bb.size; cs.shape = bs; cs.position = bb.get_center(); sb.add_child(cs)
	sb.position = mi.position; sb.rotation.y = rot_y; add_child(sb)
	return true

func _flush_mm() -> void:
	for name in _mm:
		var xf: Array = _mm[name]
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = GlbModel.load_merged(BLD + name + ".glb").mesh; mm.instance_count = xf.size()
		for i in xf.size(): mm.set_instance_transform(i, xf[i])
		var mmi := MultiMeshInstance3D.new(); mmi.multimesh = mm; add_child(mmi)
	_mm.clear()

func _module(k: Kit, c: Vector3, rot_y: float, body: Material, label := "", door_side := 1.0, model := "") -> void:
	var b := Basis(Vector3.UP, rot_y)
	var y := _gy(c.x, c.z) + 0.35
	if model != "" and ResourceLoader.exists(BLD + model + ".glb"):
		# у модели вход в −z; door_side > 0 — вход в +z (разворот на 180°)
		if not _mm.has(model): _mm[model] = []
		_mm[model].append(Transform3D(Basis(Vector3.UP, rot_y + (PI if door_side > 0.0 else 0.0)), Vector3(c.x, y - 0.35, c.z)))
		return
	var at := func(lx: float, ly: float, lz: float) -> Vector3: return Vector3(c.x, y, c.z) + b * Vector3(lx, ly, lz)
	k.box(M.dark_grey, Vector3(MOD_L, 0.35, MOD_W), at.call(0, -0.175, 0), Vector3(0, rot_y, 0))            # опоры-лаги
	k.box(body, Vector3(MOD_L, MOD_H, MOD_W), at.call(0, MOD_H / 2.0, 0), Vector3(0, rot_y, 0))
	k.box(M.steel_light, Vector3(MOD_L + 0.06, 0.12, MOD_W + 0.06), at.call(0, MOD_H + 0.06, 0), Vector3(0, rot_y, 0))
	for i in 5: k.box(M.steel_light, Vector3(0.05, MOD_H, MOD_W + 0.04), at.call(-2.8 + i * 1.4, MOD_H / 2.0, 0), Vector3(0, rot_y, 0))
	k.box(M.dark_grey, Vector3(0.9, 2.0, 0.06), at.call(-1.8, 1.0, door_side * (MOD_W / 2.0 + 0.02)), Vector3(0, rot_y, 0))      # дверь
	k.box(M.glass, Vector3(1.1, 0.9, 0.05), at.call(1.2, 1.55, door_side * (MOD_W / 2.0 + 0.02)), Vector3(0, rot_y, 0))           # окно
	k.box(M.white, Vector3(0.7, 0.45, 0.25), at.call(1.2, 2.25, door_side * (MOD_W / 2.0 + 0.14)), Vector3(0, rot_y, 0))          # кондиционер
	k.box(M.steel, Vector3(1.1, 0.12, 0.8), at.call(-1.8, -0.15, door_side * (MOD_W / 2.0 + 0.45)), Vector3(0, rot_y, 0))        # ступень

## Городок «Ш»: перекладина (санитарно-бытовые модули) на юге, три жилых крыла на север — вид сверху как «Ш»
func _camp_sh(o: Vector3) -> void:
	var k := Kit.new()
	var white := _mat(Color(0.88, 0.89, 0.9), 0.6); var blue := _mat(Color(0.2, 0.42, 0.7), 0.6); var yel := _mat(Color(0.95, 0.72, 0.12), 0.6)
	var wing_x := [o.x - 32.0, o.x, o.x + 32.0]
	var n_wing := 22
	# перекладина: модули длинной стороной вдоль z, ряд по x
	var n_bar := 27
	for i in n_bar:
		var x: float = o.x - (n_bar - 1) * 2.6 / 2.0 + i * 2.6
		_module(k, Vector3(x, 0, o.z), PI / 2.0, blue if i % 9 != 4 else yel, "", -1.0, "module_sanitary")
	# три жилых крыла (одноэтажные индивидуальные модули), двери на центральный проход каждого крыла
	for wi in 3:
		for i in n_wing:
			var z: float = o.z + 6.0 + i * 2.6
			_module(k, Vector3(wing_x[wi] - 3.4, 0, z), 0.0, white, "", 1.0, "module_living")
			_module(k, Vector3(wing_x[wi] + 3.4, 0, z), 0.0, white, "", -1.0, "module_living")
		# дощатый настил прохода между рядами модулей
		k.box(_mat(Color(0.45, 0.33, 0.22), 0.9), Vector3(0.8, 0.12, n_wing * 2.6 + 2.0), Vector3(wing_x[wi], _gy(wing_x[wi], o.z + 30) + 0.25, o.z + 6.0 + (n_wing - 1) * 1.3))
	# дорожка вдоль перекладины и освещение
	k.box(_mat(Color(0.45, 0.33, 0.22), 0.9), Vector3(n_bar * 2.6 + 6.0, 0.12, 1.4), Vector3(o.x, _gy(o.x, o.z - 4.5) + 0.12, o.z - 4.5))
	for x in [o.x - 40.0, o.x - 16.0, o.x + 16.0, o.x + 40.0]:
		k.cyl(M.steel, 0.08, 0.1, 7.0, Vector3(x, _gy(x, o.z - 6.5) + 3.5, o.z - 6.5))
		k.box(M.light, Vector3(0.5, 0.15, 0.3), Vector3(x, _gy(x, o.z - 6.5) + 7.0, o.z - 6.3))
	k.build(self); _flush_mm()
	_sign("ВАХТОВЫЙ ГОРОДОК «ЁШЛИК-1»", Vector3(o.x, _gy(o.x, o.z) + 6.0, o.z - 8.0), 0.9)
	_sign("Санитарно-бытовой блок: душевые · санузлы · прачечная · сушилка", Vector3(o.x, _gy(o.x, o.z) + 3.6, o.z - 2.0), 0.35)
	for wi in 3: _sign("Жилое крыло %d" % (wi + 1), Vector3(wing_x[wi], _gy(wing_x[wi], o.z + 70) + 3.6, o.z + 66.0), 0.45)

## АБК: двухэтажное модульное здание (администрация, нарядная, медпункт), вывеска предприятия
func _admin(o: Vector3) -> void:
	if _glb("abk", o): return
	var k := Kit.new(); var y := _gy(o.x, o.z)
	var wall := _mat(Color(0.9, 0.9, 0.88), 0.6); var trim := _mat(Color(0.16, 0.33, 0.62), 0.5)
	k.box(M.grey, Vector3(32, 0.4, 14), Vector3(o.x, y + 0.2, o.z))
	k.box(wall, Vector3(30, 6.2, 12), Vector3(o.x, y + 3.5, o.z))
	k.box(trim, Vector3(30.2, 0.4, 12.2), Vector3(o.x, y + 3.4, o.z)); k.box(trim, Vector3(30.3, 0.35, 12.3), Vector3(o.x, y + 6.7, o.z))
	for fl in 2:
		for i in 10:
			k.box(M.glass, Vector3(1.6, 1.2, 0.06), Vector3(o.x - 13.0 + i * 2.9, y + 2.0 + fl * 3.1, o.z - 6.03))
	k.box(M.glass, Vector3(2.4, 2.4, 0.08), Vector3(o.x, y + 1.6, o.z - 6.05))                       # входная группа
	k.box(trim, Vector3(4.0, 0.25, 2.2), Vector3(o.x, y + 3.0, o.z - 7.1))                            # козырёк
	k.box(M.grey, Vector3(4.0, 0.3, 2.4), Vector3(o.x, y + 0.55, o.z - 7.3))                          # крыльцо
	k.box(_mat(Color(0.75, 0.1, 0.1)), Vector3(1.6, 1.6, 0.08), Vector3(o.x + 11.5, y + 4.8, o.z - 6.08))   # медпункт (крест на табло)
	k.build(self)
	_sign("АБК · Администрация · Нарядная · Медпункт", Vector3(o.x, y + 8.2, o.z - 6.5), 0.55)
	_sign("ТОО «Горно-рудные технологии» — Проект «Ёшлик-1»", Vector3(o.x, y + 5.4, o.z - 6.1), 0.42, Color.WHITE, false, PI)

## Диспетчерская: вышка с панорамным остеклением в сторону карьера
func _dispatch(o: Vector3) -> void:
	if _glb("dispatch", o): return
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(10, 0.4, 9), Vector3(o.x, y + 0.2, o.z))
	k.box(_mat(Color(0.9, 0.9, 0.88)), Vector3(8, 6, 7), Vector3(o.x, y + 3.2, o.z))
	k.box(M.glass, Vector3(8.6, 2.4, 7.6), Vector3(o.x, y + 7.4, o.z))
	k.box(M.dark_grey, Vector3(9.4, 0.4, 8.4), Vector3(o.x, y + 8.8, o.z))
	k.cyl(M.steel, 0.06, 0.06, 6.0, Vector3(o.x + 3.5, y + 12.0, o.z + 3.0))                         # антенна радиосвязи
	k.build(self)
	_sign("ДИСПЕТЧЕРСКАЯ", Vector3(o.x, y + 10.5, o.z - 4.5), 0.6)

func _canteen(o: Vector3) -> void:
	if _glb("canteen", o): return
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(22, 0.4, 14), Vector3(o.x, y + 0.2, o.z))
	k.box(_mat(Color(0.93, 0.92, 0.86)), Vector3(20, 3.6, 12), Vector3(o.x, y + 2.2, o.z))
	k.box(_mat(Color(0.72, 0.18, 0.12)), Vector3(20.4, 0.4, 12.4), Vector3(o.x, y + 4.1, o.z))
	for i in 6: k.box(M.glass, Vector3(2.0, 1.4, 0.06), Vector3(o.x - 7.5 + i * 3.0, y + 2.3, o.z - 6.03))
	k.box(M.glass, Vector3(2.2, 2.3, 0.08), Vector3(o.x + 8.0, y + 1.55, o.z - 6.05))
	k.cyl(M.steel, 0.25, 0.25, 2.0, Vector3(o.x - 7.0, y + 5.0, o.z + 3.0))                           # вытяжка кухни
	k.build(self)
	_sign("СТОЛОВАЯ", Vector3(o.x, y + 5.6, o.z - 6.5), 0.6)

func _bus_stop(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(10, 0.25, 3), Vector3(o.x, y + 0.12, o.z))
	k.box(M.glass, Vector3(6, 2.4, 0.05), Vector3(o.x, y + 1.45, o.z + 1.2))
	k.box(M.blue, Vector3(6.4, 0.12, 2.0), Vector3(o.x, y + 2.7, o.z + 0.4))
	k.box(M.steel, Vector3(4.5, 0.08, 0.45), Vector3(o.x, y + 0.7, o.z + 0.85))
	k.build(self)
	_sign("Остановка вахтового транспорта", Vector3(o.x, y + 3.4, o.z), 0.35)

func _gate(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(_mat(Color(0.9, 0.9, 0.88)), Vector3(4, 3, 3), Vector3(o.x, y + 1.5, o.z + 9.0))
	k.box(M.glass, Vector3(4.05, 1.0, 3.05), Vector3(o.x, y + 2.0, o.z + 9.0))
	k.box(M.red, Vector3(0.15, 0.15, 9.0), Vector3(o.x - 1.5, y + 1.1, o.z + 3.0))                    # шлагбаум
	k.box(M.white, Vector3(0.16, 0.16, 1.0), Vector3(o.x - 1.5, y + 1.1, o.z + 5.0))
	k.build(self)
	_sign("КПП", Vector3(o.x, y + 4.2, o.z + 9.0), 0.6)

## АЗС карьерной техники: навес, две колонки, горизонтальные резервуары в обваловании
func _fuel_bay(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(44, 0.3, 30), Vector3(o.x, y + 0.15, o.z))
	for x in [o.x - 16.0, o.x + 16.0]:
		for z in [o.z - 10.5, o.z + 10.5]: k.box(M.steel_light, Vector3(0.45, 9.5, 0.45), Vector3(x, y + 4.75, z))
	k.box(M.red, Vector3(34, 0.6, 22), Vector3(o.x, y + 9.8, o.z))
	k.box(M.grey, Vector3(10, 0.35, 1.8), Vector3(o.x, y + 0.3, o.z))                               # островок колонок между полосами
	for dz in [-0.5, 0.5]:
		k.box(M.white, Vector3(1.0, 2.2, 0.8), Vector3(o.x, y + 1.4, o.z + dz)); k.box(M.red, Vector3(1.05, 0.5, 0.85), Vector3(o.x, y + 2.2, o.z + dz))
	for i in 2: k.cyl(M.white, 1.6, 1.6, 12.0, Vector3(o.x - 7.0 + i * 14.0, y + 2.0, o.z + 19.0), Vector3(0, 0, PI / 2))
	k.box(M.grey, Vector3(34, 1.0, 0.6), Vector3(o.x, y + 0.5, o.z + 15.5)); k.box(M.grey, Vector3(34, 1.0, 0.6), Vector3(o.x, y + 0.5, o.z + 22.5))
	k.build(self)
	_sign("АЗС карьерной техники · Курение запрещено", Vector3(o.x, y + 11.5, o.z), 0.55, Color(1, 0.4, 0.3))

func _wash_bay(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(16, 0.3, 14), Vector3(o.x, y + 0.15, o.z))
	for sx in [-1.0, 1.0]: k.box(M.grey, Vector3(0.5, 3.0, 14), Vector3(o.x + sx * 7.8, y + 1.5, o.z))
	k.box(M.blue, Vector3(16.4, 0.3, 14.4), Vector3(o.x, y + 8.5, o.z))
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]: k.box(M.steel, Vector3(0.35, 8.4, 0.35), Vector3(o.x + sx * 7.8, y + 4.2, o.z + sz * 6.8))
	k.build(self)
	_sign("Мойка техники", Vector3(o.x, y + 9.6, o.z - 7.5), 0.5)

func _tyre_bay(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(14, 0.3, 12), Vector3(o.x, y + 0.15, o.z))
	for i in 4:
		k.cyl(M.rubber, 1.3, 1.3, 0.9, Vector3(o.x - 4.5 + i * 3.0, y + 1.6, o.z + 5.0), Vector3(PI / 2, 0, 0), 20)
	k.build(self)
	_sign("Шиномонтаж", Vector3(o.x, y + 4.0, o.z - 6.5), 0.5)
