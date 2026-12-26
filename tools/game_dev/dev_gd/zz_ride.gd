extends Node3D
## Заезд на стенде: машина едет по заданному графику скоростей, вещи в кабине и мачта считаются шагом физики 1/60 с.
## Доводы: файл-имя вид «фазы с,с,с» «x,y,z,tx,ty,tz» — снимки в этих точках времени
const DT := 1.0 / 60.0
class Env extends Node:
	var wind_now: Vector3 = Vector3(1.5, 0, 0.5)
	var daylight: float = 1.0
	var lum_now: float = 3.0
	var weather: String = "clear"
class Wrld extends Node3D:
	var env_ctrl: Env = Env.new()
	var roads: Variant = null

var t: float = 0.0
var sp: float = 0.0
var yaw: float = 0.0
var pos: Vector3 = Vector3.ZERO
var _ac: float = 0.0
var _yr: float = 0.0
var _jt: float = 0.0
var _gmax: float = 0.0
var _ns: FastNoiseLite = FastNoiseLite.new()
var low: Dictionary = {}      # просвет до опоры, мм

func _plan() -> Array:      # [ускорение вдоль, угловая скорость поворота, ухабы]
	if t < 1.0: return [0.0, 0.0, 0.0, "стоит"]
	if t < 5.0: return [2.0, 0.0, 0.0, "разгон 2 м/с²"]
	if t < 9.0: return [0.0, 0.0, 1.0, "ухабы ±2 см, 1,6 Гц, 8 м/с"]
	if t < 13.0: return [0.0, 3.0 / 8.0, 0.0, "поворот влево, 3 м/с²"]
	if t < 21.0: return [0.0, 0.0, 2.0, "разбитая дорога 8 м/с"]
	if t < 22.33: return [-6.0, 0.0, 0.0, "торможение 6 м/с²"]
	return [0.0, 0.0, 0.0, "стоит после остановки"]

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var w: Wrld = Wrld.new()
	add_child(w)
	_ns.frequency = 0.035
	_ns.fractal_octaves = 2
	_ns.seed = 3
	w.add_child(w.env_ctrl)
	G.world = w
	CabMotion.everywhere = true
	var v: Node3D = AuxVehicle.create({"number": "П-1", "model": a[1], "kind": a[1]})
	add_child(v)
	v.set_process(false)
	v.set_physics_process(false)
	await get_tree().process_frame
	var M: CabMotion = null
	for q: Node in v.find_children("CabMotion", "", true, false):
		M = q
	if M == null:
		print("ЗАЕЗД ", a[1], ": движения кабины нет")
		get_tree().quit()
		return
	M.set_physics_process(false)
	print("ЗАЕЗД ", a[1], ": вещей ", M._u.size(), " — ", M._u.map(func(x: Node) -> String: return str(x.name) + ":" + (x.get_script() as Script).get_global_name()))
	var cur: String = ""
	var mx: Dictionary = {}
	var sm: Dictionary = {}
	var cnt: int = 0
	var us: int = 0
	low = {}
	while t < (5.0 if a.size() > 2 and a[2] == "rest" else 27.0):
		var pl: Array = _plan()
		if pl[3] != cur:
			_say(cur, mx, sm, cnt)
			cur = pl[3]
			mx = {}
			sm = {}
			cnt = 0
		if a.size() > 2 and a[2] == "rest":
			pl = [0.0, 0.0, 0.0, "стоит"]
		_ac = lerpf(_ac, float(pl[0]), 1.0 - exp(-DT / 0.25))      # педали и руль живого водителя: без рывков
		_yr = lerpf(_yr, float(pl[1]), 1.0 - exp(-DT / 0.35))
		sp = maxf(0.0, sp + _ac * DT)
		yaw += _yr * DT
		pos += Vector3(sin(yaw), 0, cos(yaw)) * sp * DT
		var bump: float = 0.02 * sin(TAU * 1.6 * t) * float(pl[2])
		_jt = lerpf(_jt, 1.0 if float(pl[2]) > 1.5 else 0.0, 1.0 - exp(-DT / 0.4))
		var nz: Vector3 = Vector3(_ns.get_noise_2d(t * 60.0, 0.0), _ns.get_noise_2d(t * 60.0, 300.0), _ns.get_noise_2d(t * 60.0, 600.0)) * _jt
		if float(pl[2]) > 1.5:
			bump = 0.0
		v.global_transform = Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, nz.x * 0.016) * Basis(Vector3.BACK, nz.y * 0.020), pos + Vector3(0, bump + nz.z * 0.022, 0))
		_gmax = maxf(_gmax, M.force_at(Vector3(-0.4, 1.4, 0.7)).distance_to(Vector3(0, -9.81, 0)))
		var t0: int = Time.get_ticks_usec()
		M._physics_process(DT)
		us += Time.get_ticks_usec() - t0
		await get_tree().physics_frame      # CabPhys: пространство кабины шагает вместе с движком
		for u: Node in M._u:
			if u is CabPhys:
				for it: CabPhys.Item in (u as CabPhys).items:
					var o: Vector3 = it.node.position - it.home.origin
					var nm: String = str(it.node.name) + ("!" if it.out else "")
					mx[nm] = maxf(float(mx.get(nm, 0.0)), o.length() * 1000.0)
					sm[nm] = Vector2(o.x, o.z) * 1000.0 * (cnt + 1)      # последнее место, а не среднее
					low[str(it.node.name)] = _low(u as CabPhys, it)
				continue
			var r: Vector2 = _read(u, M)
			var k: String = str(u.name)
			if not is_finite(r.x) or not is_finite(r.y):
				print("ЗАЕЗД ОШИБКА: не число у ", k, " в ", t)
				get_tree().quit()
				return
			mx[k] = maxf(float(mx.get(k, 0.0)), r.length())
			sm[k] = (sm.get(k, Vector2.ZERO) as Vector2) + r
		cnt += 1
		t += DT
	_say(cur, mx, sm, cnt)
	print("ЗАЕЗД шаг: %.0f мкс на %d вещей" % [us / (27.0 * 60.0), M._u.size()])
	for u: Node in M._u:
		if u is CabPhys:
			for it: CabPhys.Item in (u as CabPhys).items:
				print("ЗАЕЗД ТЕЛО ", it.node.name, ": место ", it.node.position, " было ", it.home.origin, " поворот ", (it.node.basis.get_euler() * 180.0 / PI), " было ", (it.home.basis.get_euler() * 180.0 / PI), " улетело ", it.out)
			print("ЗАЕЗД ПОКОЙ: пространство ", "считается" if (u as CabPhys)._on else "спит")
	print("ЗАЕЗД наибольшая перегрузка в кабине, м/с²: %.1f" % _gmax)
	if a.size() > 2 and a[2] == "rest":
		var R: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CabPhys.REST)) if FileAccess.file_exists(CabPhys.REST) else {}
		R[a[1]] = {}
		for u: Node in M._u:
			if u is CabPhys:
				for it: CabPhys.Item in (u as CabPhys).items:
					var q: Quaternion = it.node.basis.get_rotation_quaternion()
					var p: Vector3 = it.node.position
					R[a[1]][str(it.node.name)] = [p.x, p.y, p.z, q.x, q.y, q.z, q.w].map(func(x: float) -> float: return snappedf(x, 0.00001))
		FileAccess.open(CabPhys.REST, FileAccess.WRITE).store_string(JSON.stringify(R, " "))
	print("ЗАЕЗД КОНЕЦ")
	get_tree().quit()

## Отклонение вещи: подвеска — градусы (вправо-влево, вперёд-назад), остальное — миллиметры
func _read(u: Node, _m: CabMotion) -> Vector2:
	if u is MirrorCharm:
		var d: Vector3 = (u as MirrorCharm)._x[mini(1, (u as MirrorCharm)._x.size() - 1)]
		return Vector2(rad_to_deg(atan2(d.x, -d.y)), rad_to_deg(atan2(d.z, -d.y)))
	if u is WhipFlag:
		var q: PackedVector2Array = (u as WhipFlag).q
		return (q[0] + q[1] + q[2]) * 1000.0
	if u is RadioCord:
		var c: Vector3 = (u as RadioCord)._d
		return Vector2(c.x, c.z if absf(c.z) > absf(c.y) else c.y) * 1000.0
	if u is LooseItem:
		return (u as LooseItem)._s * 1000.0
	if u is SwayCloth:
		return (u as SwayCloth)._a[0] * 1000.0
	return Vector2.ZERO

func _say(nm: String, mx: Dictionary, sm: Dictionary, n: int) -> void:
	if nm == "":
		return
	var s: String = "ЗАЕЗД %-28s" % nm
	for k: String in mx:
		var c: Vector2 = (sm[k] as Vector2) / n
		s += " | %s ср (%.1f; %.1f) макс %.1f" % [k, c.x, c.y, mx[k]] + (" просвет %.1f" % low[k] if low.has(k) else "")
	print(s)

## Просвет под вещью: луч сверху через её середину до поверхности кабины, мм (меньше нуля — провалилась)
func _low(u: CabPhys, it: CabPhys.Item) -> float:
	if not u._sp.is_valid():
		return 0.0
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.new()
	var c: Vector3 = it.node.transform * (Vector3(0, 0.001, 0) if it.node.name != "pen" else Vector3.ZERO)
	q.from = (c + Vector3(0, 0.05, 0)) * CabPhys.K
	q.to = (c - Vector3(0, 0.6, 0)) * CabPhys.K
	q.collision_mask = 3 if it.node.name == "pen" else 1
	q.exclude = [it.rid]
	var h: Dictionary = PhysicsServer3D.space_get_direct_state(u._sp).intersect_ray(q)
	return 999.0 if h.is_empty() else (c.y - (h["position"] as Vector3).y / CabPhys.K) * 1000.0
