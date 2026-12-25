class_name MachineTracks
extends RefCounted
## Следы и летящая из-под машины грязь для всей техники, а не только для самосвалов (замечание заказчика 25.12.2026):
## гусеницы экскаватора, бульдозера и буровой, шины грейдера, погрузчика, ПРМ, УАЗов и пикапов вдавливают тот же живой грунт (SoilField).
## Из-под гусениц летят комья и пыль, из сырой земли — грязь, из луж — брызги.

## масса, т — ОЦЕНКА по паспортам моделей, с топливом
const MASS: Dictionary = {"excavator": 112.0, "dozer": 40.0, "drill": 53.0, "grader": 20.0, "grader2": 20.0, "loader": 17.5, "ural_prm": 18.0, "kamaz_bus": 14.0, "paz": 6.5, "uaz": 2.4, "hilux": 2.4, "l200": 2.3, "patriot": 2.6}
const NEAR2: float = 160.0 * 160.0      # дальше от камеры частиц не видно

class Rig:
	var at: Array[Vector3] = []             # пятна контакта в осях машины
	var w: Array[float] = []                # ширина ленты или шины, м
	var q: Array[float] = []                # давление, Па
	var r: Array[float] = []                # радиус колеса (у гусеницы — ведущей звёздочки), м
	var track: bool = false
	var force: float = 0.0                  # нагрузка на одно пятно, Н
	var last: Vector3 = Vector3.INF
	var yaw: float = 0.0
	var path: float = 0.0                   # пройдено гусеницами с начала сеанса, м
	var acc: float = 0.0
	var ds: float = 0.0

static var _rigs: Dictionary = {}
static var everywhere: bool = false      # съёмка: частицы и там, где камеры ещё нет

static func rig_of(v: Node3D) -> Rig:
	var id: int = v.get_instance_id()
	if _rigs.has(id):
		return _rigs[id]
	var g: Rig = Rig.new()
	_rigs[id] = g
	var kind: String = "drill" if v is DrillRig else str(v.get("kind")) if v.get("kind") != null else "excavator"
	var weight: float = float(MASS.get(kind, 8.0)) * 9810.0
	var tr: Variant = v.get("tracks")
	if tr is Array and not (tr as Array).is_empty():
		g.track = true
		for t: MachineKit.Track in tr:
			var lo: float = INF
			var z0: float = INF
			var z1: float = -INF
			for p: Vector2 in t.P:
				lo = minf(lo, p.y)
			for p: Vector2 in t.P:
				if p.y < lo + 0.03:
					z0 = minf(z0, p.x)
					z1 = maxf(z1, p.x)
			var wd: float = t.multimesh.mesh.get_aabb().size.x
			for z: float in [lerpf(z0, z1, 0.12), lerpf(z0, z1, 0.88)]:
				g.at.append(Vector3(t.x0, 0.0, z))
				g.w.append(wd)
				g.q.append(weight / ((tr as Array).size() * wd * maxf(z1 - z0, 1.0)))
				g.r.append(0.5)
	else:
		for q: Array in (v.get("wheel_nodes") if v.get("wheel_nodes") != null else []):
			var n: Node3D = q[0]
			if not is_instance_valid(n):
				continue
			var p: Vector3 = v.global_transform.affine_inverse() * n.global_position
			var rad: float = q[1]
			g.at.append(Vector3(p.x, 0.0, p.z))
			g.w.append(clampf(rad * 0.62, 0.20, 0.62))
			g.q.append(2.6e5 if weight < 4.0e4 else 4.2e5)
			g.r.append(rad)
	g.force = weight / maxf(1.0, g.at.size())
	return g

static func step(sf: SoilField, v: Node3D, dt: float) -> void:
	var g: Rig = rig_of(v)
	if g.at.is_empty():
		return
	var X: Transform3D = v.global_transform
	var f: Vector3 = X.basis.z
	var yaw: float = atan2(f.x, f.z)
	var far: bool = g.last == Vector3.INF or g.last.distance_to(X.origin) > 3.0
	var dy: float = 0.0 if far else wrapf(yaw - g.yaw, -PI, PI)
	var mv: Vector3 = Vector3.ZERO if far else X.origin - g.last
	mv.y = 0.0
	if far or mv.length() + absf(dy) * 2.0 > 0.004:
		g.last = X.origin
		g.yaw = yaw
	else:
		return
	if far or TownGround.zone(X.origin.x, X.origin.z):      # асфальт и плитка не продавливаются
		return
	var id: int = (v.get_instance_id() >> 4) & 0xffffff
	var gs: GroundState = GroundState.get_me()
	var sum: float = 0.0
	for k: int in g.at.size():
		var o: Vector3 = X.basis * g.at[k]
		var p: Vector3 = X.origin + o
		var vel: Vector3 = (mv + Vector3(o.z, 0.0, -o.x) * dy) / maxf(dt, 0.001)
		var ds: float = Vector2(vel.x, vel.z).length() * dt
		sum += ds
		sf.roll(id * 8 + k % 8, p, f, g.force, g.q[k], g.w[k], g.track)
		if gs != null:
			gs.wheel(p, vel, g.w[k], ds)
	g.path += sum / g.at.size()
	g.ds += sum / g.at.size()
	g.acc += dt
	if g.acc >= 0.08:
		_throw(v, g, X, mv / maxf(dt, 0.001), dy / maxf(dt, 0.001))
		g.acc = 0.0
		g.ds = 0.0

## Комья, пыль и грязь за одну порцию пути g.ds
static func _throw(v: Node3D, g: Rig, X: Transform3D, vel: Vector3, om: float) -> void:
	var dc: DustClouds = DustClouds.get_me()
	if dc == null or not RenderingServer.render_loop_enabled:
		return
	var cam: Camera3D = v.get_viewport().get_camera_3d()
	if not everywhere and (cam == null or cam.global_position.distance_squared_to(X.origin) > NEAR2):
		return
	var wet: float = wet_at(X.origin)
	var f: Vector3 = X.basis.z.normalized()
	var s: float = vel.dot(f)
	for k: int in g.at.size():
		var p: Vector3 = X * g.at[k]
		var back: Vector3 = f * signf(s if absf(s) > 0.05 else g.at[k].x * om)
		if g.track:
			var turn: float = 1.0 + 3.0 * minf(1.0, absf(om) * 3.0)      # на развороте лента пашет боком
			var n: int = _n(g.ds * 9.0 * turn)
			dc.shed(dc.muds if wet > 0.42 else dc.crumbs, p - back * 0.6 + Vector3.UP * 0.25, X.basis.x, back * maxf(absf(s), 0.4), g.w[k], n, 0.012, 0.085)
			var gr: float = DustClouds.road_gps(maxf(1.2, absf(s)) * turn, 60000.0, wet) * 0.08 * 0.7
			dc.puff(p - back * 0.8 + Vector3.UP * 0.2, gr, randf_range(0.5, 0.9), -back * randf_range(0.1, 0.5) + Vector3.UP * randf_range(0.2, 0.7))
		else:
			mud(p, vel, g.r[k], g.w[k], wet, g.ds)

## Сырой грунт с протектора: ошмётки летят назад и вбок, их тем больше, чем мокрее земля и быстрее ход
static func mud(p: Vector3, vel: Vector3, R: float, w: float, wet: float, ds: float) -> void:
	var sp: float = Vector2(vel.x, vel.z).length()
	if wet < 0.38 or sp < 0.8:
		return
	var dc: DustClouds = DustClouds.get_me()
	var n: int = _n(ds * w * 26.0 * smoothstep(0.38, 0.75, wet) * clampf(sp / 6.0, 0.3, 1.5))
	dc.fling_mud(p, vel, R, w, n)

static func wet_at(p: Vector3) -> float:
	var gs: GroundState = GroundState.get_me()
	if gs != null:
		return gs.wet(p.x, p.z)
	return G.world.env_ctrl.ground_wet if G.world.env_ctrl != null else 0.0

static func _n(x: float) -> int:
	return mini(24, int(x) + (1 if randf() < fmod(x, 1.0) else 0))
