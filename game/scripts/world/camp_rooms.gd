class_name CampRooms
extends Node3D
## Комнаты и коридоры вахтового городка: 160 одинаковых модулей в нескольких вариантах обстановки (assets/rooms/<имя>.scn, сетки и карты света общие).
## Обстановка ставится, когда камера ближе NEAR, и убирается дальше DROP; отражения и лампы для людей работают только в ближайших комнатах.
const NEAR := 32.0
const DROP := 42.0
const FAR_PROBE := 4.0
static var inst: CampRooms
static var _keep := {}                 # сцены вариантов не выгружаются
var list := []                         # [имя, положение, RoomSet или null, полуразмеры (у коридоров — расстояние считается до короба)]
var _t := 0.0

static func of(parent: Node3D) -> CampRooms:
	if not is_instance_valid(inst): inst = CampRooms.new(); inst.name = "CampRooms"; parent.add_child(inst)
	return inst
func add(nm: String, xf: Transform3D, half := Vector3.ZERO) -> void:
	list.append([nm, xf, null, half, list.size()])      # последнее — номер комнаты: по нему её личные вещи
	if not _keep.has(nm): _keep[nm] = null; ResourceLoader.load_threaded_request(RoomSet.DIR + nm + ".scn")
func _exit_tree() -> void:
	if inst == self: inst = null
func _process(dt: float) -> void:
	_t -= dt
	if _t > 0.0: return
	var cam := get_viewport().get_camera_3d()
	if cam != null: _t = 0.0 if _step(cam.global_position, 1) else 0.3
## Ближние комнаты: за вызов — не больше n новых, чтобы не было рывка; возвращает, осталась ли работа
func _step(p: Vector3, n: int) -> bool:
	var q := to_local(p); var best := []
	for r: Array in list:
		var o: Vector3 = ((r[1] as Transform3D).affine_inverse() * q).abs() - r[3]; var d := Vector3(maxf(o.x, 0.0), maxf(o.y, 0.0), maxf(o.z, 0.0)).length()
		if r[2] != null and d > DROP: r[2].queue_free(); r[2] = null
		elif r[2] == null and d < NEAR: best.append([d, r])
	best.sort_custom(func(a, b): return a[0] < b[0])
	for i in mini(n, best.size()):
		var r: Array = best[i][1]; var pt: String = RoomSet.DIR + r[0] + ".scn"
		if _keep[r[0]] == null:
			if n == 1 and ResourceLoader.load_threaded_get_status(pt) == ResourceLoader.THREAD_LOAD_IN_PROGRESS: return true
			_keep[r[0]] = ResourceLoader.load_threaded_get(pt) if ResourceLoader.load_threaded_get_status(pt) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE else load(pt)
		var xf: Transform3D = r[1]; r[2] = RoomSet.make(r[0], self, xf.origin, xf.basis.get_euler().y, FAR_PROBE)
		RoomPersonal.swap_boots(r[2], r[0], r[4])
		if str(r[0]).begins_with("room_living_"): RoomPersonal.dress(r[2], str(r[0]).right(1), r[4])
	return best.size() > n
## Сразу поставить все комнаты вокруг точки (съёмка, проверки)
func flush(p: Vector3) -> void: _step(p, 1 << 20)
