class_name PerchBirds
extends Node3D
## Голуби рядком на проводах городка (идея 1022): садятся стаей на пролёт СИП, сидят, вертят головой, снимаются от взрыва или сами и передаются
## летящим стаям (Birds). Модель сидящей птицы — tools/town/perch.py. Число птиц, промежутки и время сидения — ОЦЕНКА по наблюдениям в городах.
## Не сидят ночью, в дождь, метель и при ветре сильнее WIND.
const MAX := 48
const WIND := 7.0
static var me: PerchBirds
static var stage: Array = []               # для снимка: [пролёт, число птиц, доля пролёта]
var _rows: Array = []                      # пролёты [a, b, стрела провиса]
var _fl: Array[Dictionary] = []            # стаи: B — птицы, t — сколько ещё сидят
var _sit: MultiMeshInstance3D
var _air: MultiMeshInstance3D
var _next: float = 5.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _day: int = -1

static func start(w: Node) -> void:
	if not ResourceLoader.exists("res://assets/models/birds/pigeon_sit.glb"):
		return
	me = PerchBirds.new()
	me.name = "PerchBirds"
	w.add_child(me)

func _ready() -> void:
	set_meta("rt", false)
	_sit = _layer("pigeon_sit", "res://shaders/perch.gdshader", {})
	_air = _layer("pigeon", "res://shaders/bird.gdshader", {"half_span": 0.335, "xs": 0.040, "gloss": 0.3})

func _layer(nm: String, sh: String, p: Dictionary) -> MultiMeshInstance3D:
	var sc: Node = (load("res://assets/models/birds/%s.glb" % nm) as PackedScene).instantiate()
	var src: Mesh = (sc.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	sc.free()
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load(sh)
	for k: String in p:
		m.set_shader_parameter(k, p[k])
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = src
	mm.instance_count = MAX
	mm.visible_instance_count = 0
	var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
	mi.name = nm
	mi.multimesh = mm
	mi.material_override = m
	mi.visible = false
	mi.custom_aabb = AABB(Vector3(90, -5, 40), Vector3(360, 60, 240))
	add_child(mi)
	return mi

func _spans() -> void:
	var pw: Node = G.world.get_node_or_null("PowerLines")
	if pw == null:
		return
	for q: Array in pw.get("lay"):
		if (q[0] as Vector3).distance_to(q[1]) > 12.0:
			_rows.append(q)

func _fair() -> bool:
	var w: WeatherFront = WeatherFront.me
	return G.world.env_ctrl.daylight > 0.25 and w.rain < 0.3 and w.snow < 0.3 and w.now.length() < WIND

## Стая из n птиц на пролёте i: кучки по 2…6 с промежутками, большинство головой к ветру
func seat(i: int, n: int, at := -1.0) -> Dictionary:
	var q: Array = _rows[i]
	var a: Vector3 = q[0]
	var b: Vector3 = q[1]
	var ln: float = a.distance_to(b)
	var d: Vector3 = (b - a) / ln
	var side: Vector3 = Vector3(d.z, 0, -d.x).normalized()
	var w: Vector3 = WeatherFront.me.now
	if side.dot(w) > 0.0:
		side = -side
	var L: Array[Dictionary] = []
	var s: float = ln * (at if at >= 0.0 else _rng.randf_range(0.16, 0.45))
	var left: int = _rng.randi_range(2, 6)
	for j: int in n:
		if s > ln * 0.90:
			break
		var t: float = s / ln
		var w4: float = 4.0 * t * (1.0 - t)
		var p: Vector3 = a.lerp(b, t) + Vector3(0, 0.019 - (q[2] as float) * w4, 0)
		var f: Vector3 = (side if _rng.randf() < 0.82 else -side).rotated(Vector3.UP, _rng.randfn(0.0, 0.14))
		L.append({"p": p, "f": f, "h": _rng.randf_range(-0.9, 0.9), "h1": 0.0, "tm": _rng.randf_range(0.2, 2.5), "lean": _rng.randf_range(-0.10, 0.22), "z": w4 * (q[2] as float), "w": q[2], "fly": 0.0, "sz": _rng.randf_range(0.93, 1.05), "ph": _rng.randf()})
		left -= 1
		s += _rng.randf_range(0.13, 0.24)
		if left <= 0:
			left = _rng.randi_range(1, 6)
			s += _rng.randf_range(0.25, 1.6)
	return {"i": i, "B": L, "t": _rng.randf_range(90.0, 420.0)}

## Испуг: все сидящие снимаются разом (взрыв, гудок рядом)
func scare() -> void:
	for g: Dictionary in _fl.duplicate():
		_leave(g)

func _leave(g: Dictionary) -> void:
	_fl.erase(g)
	var L: Array = g.B
	if L.is_empty() or Birds.me == null:
		return
	var mid: Vector3 = L[L.size() / 2].p
	var fw: Vector3 = L[0].f
	var h: Dictionary = Birds.me.spawn("pigeon", L.size(), mid, atan2(fw.z, fw.x) + _rng.randfn(0.0, 0.5), 0.0)
	var P: PackedVector3Array = h.P
	var V: PackedVector3Array = h.V
	for j: int in L.size():
		P[j] = (L[j].p as Vector3) + Vector3(0, 0.12, 0)
		V[j] = (L[j].f as Vector3) * _rng.randf_range(3.0, 6.0) + Vector3(0, _rng.randf_range(1.5, 3.5), 0)
	h.P = P
	h.V = V
	h.o = mid + Vector3(0, 1.0, 0)
	h.t = 2.0

func _process(dt: float) -> void:
	if G.world == null or G.paused or WeatherFront.me == null:
		return
	if _rows.is_empty():
		_spans()
		if _rows.is_empty():
			return
	var ok: bool = _fair()
	if G.fixed_dt > 0.0:      # съёмка: сразу то состояние, которое отвечает погоде и часу
		var day: int = G.date().day
		if ok and (_fl.is_empty() or day != _day):
			_day = day
			_rng.seed = day * 7919 + 13
			_fl.clear()
			if not stage.is_empty():
				_fl.append(seat(stage[0], stage[1], stage[2]))
			for i: int in mini(3, _rows.size()):
				_fl.append(seat((day * 3 + i * 4) % _rows.size(), _rng.randi_range(6, 14)))
		elif not ok:
			_fl.clear()
		_draw(0.0)
		return
	dt = minf(dt, 0.1)
	_next -= dt
	if not ok:
		scare()
	elif _next <= 0.0:
		_next = _rng.randf_range(30.0, 140.0)
		if _fl.size() < 3:
			var i: int = _rng.randi() % _rows.size()
			if not _fl.any(func(g: Dictionary) -> bool: return g.i == i):
				var g: Dictionary = seat(i, _rng.randi_range(3, 14))
				var a: float = _rng.randf() * TAU
				for b: Dictionary in g.B:      # подлёт: каждая со своей стороны стаи и со своей задержкой
					b.fly = _rng.randf_range(5.0, 8.5)
					b["from"] = (b.p as Vector3) + Vector3(cos(a), 0, sin(a)) * _rng.randf_range(55.0, 70.0) + Vector3(_rng.randfn(0.0, 3.0), _rng.randf_range(6.0, 14.0), _rng.randfn(0.0, 3.0))
					b["dur"] = b.fly
				_fl.append(g)
	for g: Dictionary in _fl.duplicate():
		g.t -= dt
		if g.t <= 0.0:
			_leave(g)
	_draw(dt)

func _draw(dt: float) -> void:
	var ns: int = 0
	var na: int = 0
	for g: Dictionary in _fl:
		for b: Dictionary in g.B:
			if b.fly > 0.0:
				b.fly -= dt
				if na < MAX:
					_fly(b, na, dt)
					na += 1
				continue
			b.tm -= dt
			if b.tm <= 0.0:      # голубь держит голову неподвижно и поворачивает её рывком
				b.tm = _rng.randf_range(0.4, 3.2)
				b.h = _rng.randf_range(-1.25, 1.25)
			b.h1 = move_toward(b.h1, b.h, dt * 11.0) if dt > 0.0 else b.h
			if ns < MAX:
				var z: Vector3 = -(b.f as Vector3)
				_sit.multimesh.set_instance_transform(ns, Transform3D(Basis(Vector3.UP.cross(z).normalized(), Vector3.UP, z).scaled_local(Vector3.ONE * (b.sz as float)), b.p))
				_sit.multimesh.set_instance_custom_data(ns, Color(b.h1, b.lean, b.z, b.w))
				ns += 1
	_sit.multimesh.visible_instance_count = ns
	_sit.visible = ns > 0
	_air.multimesh.visible_instance_count = na
	_air.visible = na > 0

## Посадка: планирует по дуге, у провода задирает тело и часто машет, гася скорость
func _fly(b: Dictionary, i: int, dt: float) -> void:
	var t: float = 1.0 - clampf(b.fly / (b.dur as float), 0.0, 1.0)
	var a: Vector3 = b.from
	var c: Vector3 = b.p
	var at: Callable = func(u: float) -> Vector3:
		var s: float = 1.0 - pow(1.0 - u, 1.55)
		return a.lerp(c, s) - Vector3(0, 1.6 * sin(PI * s) * s, 0)
	var p: Vector3 = at.call(t)
	var v: Vector3 = (at.call(minf(t + 0.01, 1.0)) as Vector3) - (at.call(maxf(t - 0.01, 0.0)) as Vector3)
	var fw: Vector3 = v.normalized() if v.length() > 0.0001 else (b.f as Vector3)
	var brk: float = smoothstep(0.80, 0.98, t)
	fw = fw.slerp(((b.f as Vector3) + Vector3(0, 1.1, 0)).normalized(), brk * 0.85) if fw.dot(b.f) > -0.95 else fw
	var z: Vector3 = -fw
	b.ph = fposmod(b.ph + dt * lerpf(6.0, 9.5, brk), 1.0)
	_air.multimesh.set_instance_transform(i, Transform3D(Basis(Vector3.UP.cross(z).normalized(), z.cross(Vector3.UP.cross(z).normalized()), z).scaled_local(Vector3.ONE * (b.sz as float)), p + Vector3(0, 0.10 * brk, 0)))
	_air.multimesh.set_instance_custom_data(i, Color(b.ph, lerpf(0.55, 1.0, brk), 0.0, 0.16))
