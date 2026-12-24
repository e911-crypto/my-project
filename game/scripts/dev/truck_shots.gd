class_name TruckShots
extends RefCounted
## Отладка: восемь видов самосвала в самой игре (--shot=none --truckshots=папка [--truckpos=x,z] [--truckyaw=град] [--truckview=часть имени] [--truckdump]).
## Машина №715 переносится со стоянки на ровное место участка; камера ставится так, чтобы машина целиком была в кадре.
## Вид снизу: машина поднята над участком, снизу добавлен один источник света (в игре под машину не заглянуть).

const VIEWS := {"1_speredi": Vector3(0, 0.10, 1), "2_szadi": Vector3(0, 0.10, -1), "3_sleva": Vector3(1, 0.08, 0), "4_sprava": Vector3(-1, 0.08, 0),
	"5_speredi_sboku": Vector3(0.75, 0.27, 1), "6_szadi_sboku": Vector3(-0.75, 0.27, -1), "7_sverhu": Vector3(0, 1, 0), "8_snizu": Vector3(0, -1, 0)}

static func box(v: Node3D) -> AABB:
	var bb := AABB(); var first := true; var inv := v.global_transform.affine_inverse()
	for mi: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null or not mi.is_visible_in_tree() or not str(mi.name).begins_with("v2_"): continue
		var x: Transform3D = inv * mi.global_transform
		if str(mi.name).begins_with("v2_wheel"): x = Transform3D(Basis.IDENTITY, x.origin)      # колесо повёрнуто вокруг оси: рамка повёрнутой рамки больше шины на 0,26 м — машина висела над дорогой (24.12.2026)
		var a: AABB = x * mi.mesh.get_aabb(); bb = a if first else bb.merge(a); first = false
	return bb

## Самое ровное место вокруг точки: наименьший перепад высот в круге 16 м
static func flat_spot(m, c: Vector2, r: float) -> Vector2:
	var best := c; var bd := INF
	for ix in range(-9, 10):
		for iz in range(-9, 10):
			var p := c + Vector2(ix, iz) * r / 9.0; var lo := INF; var hi := -INF
			for k in 17:
				var q := p + (Vector2.ZERO if k == 16 else Vector2.from_angle(TAU * k / 8.0) * (12.0 if k < 8 else 24.0)); var h: float = m.ground_at(q.x, q.y); lo = minf(lo, h); hi = maxf(hi, h)
			if hi - lo + 0.0005 * p.distance_to(c) < bd: bd = hi - lo + 0.0005 * p.distance_to(c); best = p
	print("площадка ", best, " перепад ", snappedf(bd, 0.001)); return best

## Место машины на грунте: плоскость по высотам под четырьмя углами колёсной базы, шины вдавлены на 1 см
static func stand(m, p: Vector2, yaw: float) -> Transform3D:
	var b := Basis(Vector3.UP, yaw); var h := []
	for q in [Vector3(2.16, 0, 2.85), Vector3(-2.16, 0, 2.85), Vector3(2.16, 0, -2.10), Vector3(-2.16, 0, -2.10)]:
		var g: Vector3 = b * q + Vector3(p.x, 0, p.y); g.y = m.ground_at(g.x, g.z); h.append(g)
	var z: Vector3 = ((h[0] + h[1]) - (h[2] + h[3])).normalized(); var x: Vector3 = ((h[0] + h[2]) - (h[1] + h[3])).normalized(); var y := z.cross(x).normalized()
	var o: Vector3 = (h[0] + h[1] + h[2] + h[3]) * 0.25 - z * 0.375                     # середина базы — на z = 0,375
	for g in h: print("  грунт под колесом: зазор до плоскости ", snappedf((g - o).dot(y), 0.001))
	return Transform3D(Basis(y.cross(z).normalized(), y, z), o - y * 0.01)

static func run(m, dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir); var a: Dictionary = m.args; var t: HaulTruck = null
	for v in m.vehicles: if v is HaulTruck and t == null: t = v
	if a.has("truckprobe"):                                                                 # ровные места у узлов дорог: --truckprobe
		for id in ["DT_1", "DT_2", "DT_3", "DUMP_J", "DUMP_2", "ROM", "FLOOR", "S_J", "RMB_YARD", "J_LF", "HJ", "J_W"]:
			var n: Vector3 = m.roads.nodes[id].pos; print(id, " ", n, " "); flat_spot(m, Vector2(n.x, n.z), 45.0)
		m.get_tree().quit(); return
	var cam: Camera3D = m.rig.cam; m.rig.set_process(false); m.rig.set_physics_process(false); m.hud.visible = false
	var wy := func() -> Array: return t.wheels.map(func(w): return snappedf(t.global_position.y + w.position.y - m.ground_at(t.global_position.x, t.global_position.z), 0.001))
	print("ОСЬ КОЛЕСА НАД ГРУНТОМ на стоянке: ", wy.call(), " машина ", t.global_position, " закреплена: ", t.freeze)
	m.get_viewport().disable_3d = true; await m.get_tree().create_timer(3.0).timeout; m.get_viewport().disable_3d = false        # машина оседает на подвеске
	print("  через 3 с: ", wy.call(), " колесо от рамы ", t.wheels.map(func(w): return snappedf(w.position.y, 0.001)))
	Engine.time_scale = 0.0001; t.freeze = true
	for w in t.wheels: w.position.y = ModelHD785.R                                       # расчётная осадка: ось колеса на радиусе шины над грунтом
	t._process(0.0)
	for v in m.vehicles: if v != t and v is HaulTruck: v.visible = false               # остальные самосвалы на стоянке вне кадра — программный рендер быстрее
	if a.has("truckdump"): t.body_pivot.rotation.x = -TruckV2.DUMP
	for c in t.cyls: c.update()
	var bb := box(t); print("ГАБАРИТ В ИГРЕ ", bb.position, " … ", bb.end, " размер ", bb.size)
	var q: PackedStringArray = str(a.get("truckpos", "-440,-535")).split(","); var p := flat_spot(m, Vector2(float(q[0]), float(q[1])), 9.0)
	var yaw := float(a.get("truckyaw", "999"))
	var sun := DirectionalLight3D.new(); sun.visible = false; sun.shadow_enabled = false; sun.light_energy = 1.1; sun.rotation_degrees = Vector3(62, 25, 0); m.add_child(sun)
	cam.near = 0.1; var asp: float = float(m.get_viewport().get_visible_rect().size.x) / m.get_viewport().get_visible_rect().size.y
	for nm in VIEWS:
		if a.has("truckview") and not str(a.truckview).contains(nm.left(1)): continue      # --truckview=135 — номера видов
		var ts: Vector3 = m.env_ctrl.sun.global_transform.basis.z; var vd: Vector3 = VIEWS[nm]     # солнце — за спиной камеры и на 35° сбоку: снимаемая сторона освещена
		var yw: float = atan2(ts.x, ts.z) + deg_to_rad(35.0 if absf(vd.x * vd.z) < 0.01 else 8.0) - (atan2(vd.x, vd.z) if absf(vd.y) < 0.9 else 0.0)
		var on := stand(m, p, deg_to_rad(yaw) if yaw < 900.0 else yw)
		var low: bool = nm.begins_with("8"); t.global_transform = on.translated(Vector3(0, 300.0, 0)) if low else on; sun.visible = low
		for mi: MeshInstance3D in t.find_children("*", "MeshInstance3D", true, false):      # на снимках — всегда ближний уровень модели, даже с длинным объективом
			if str(mi.name).begins_with("v2_") : mi.visibility_range_end = 0.0
			elif mi.name == &"shade": mi.visibility_range_end = 0.0
			elif str(mi.name).begins_with("far"): mi.visible = false
		cam.fov = 7.0 if low else 26.0                        # снизу — длинный объектив: иначе перспектива закрывает просвет между сдвоенными шинами (камнеотбойники)
		var d: Vector3 = (VIEWS[nm] as Vector3).normalized(); var up := Vector3(1, 0, 0) if absf(d.y) > 0.9 else Vector3.UP; var c := bb.get_center()
		var bs := Basis.looking_at(-d, up); var ty := tan(deg_to_rad(cam.fov * 0.5)); var dist := 0.0; var off := Vector3.ZERO
		for it in 4:                                                                      # расстояние и сдвиг: машина целиком, поле по краям 4 %
			var lo := Vector2(INF, INF); var hi := -lo; dist = 0.0
			for i in 8: var e := (bb.get_endpoint(i) - c - off) * bs; dist = maxf(dist, e.z + maxf(absf(e.x) / (ty * asp), absf(e.y) / ty) * 1.04)
			for i in 8: var e := (bb.get_endpoint(i) - c - off) * bs; var s := Vector2(e.x, e.y) / (dist - e.z); lo = lo.min(s); hi = hi.max(s)
			off += bs * Vector3((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, 0) * dist * 0.8
		cam.global_transform = t.global_transform * Transform3D(bs, c + off + d * dist)
		if not low: var g: float = m.ground_at(cam.global_position.x, cam.global_position.z) + 0.5; if cam.global_position.y < g: cam.global_position.y = g; cam.look_at(t.global_transform * (c + off), Vector3.UP)
		for i in int(a.get("wait", "6")): await RenderingServer.frame_post_draw
		m.get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, nm]); print("кадр ", nm, " ", Time.get_ticks_msec() / 1000, " с", " дальность ", snappedf(dist, 0.1))
	m.get_tree().quit()
