class_name RockLoad
extends Node3D
## Груз самосвала — отдельные камни с массой, трением и столкновениями (Jolt), без анимации: лежат в кузове, сходят по днищу
## при наклоне, сыплются на грунт и ложатся в навал. Камни — угловатые многогранники (отбитая взрывом порода): сетка и тело столкновений одинаковы.
## Кузов — подвижное тело, повторяет положение кузова модели; размеры — лучами по сетке двойника (24.12.2026):
## днище V-образное, по оси y 2,52 (z 0,3) → 3,67 (z −5,2), к бортам выше на 0,215; борта |x| 2,57 до y 4,24.

const SIZES := [[10, 0.68, 0.80], [240, 0.44, 0.66], [1290, 0.27, 0.44], [3080, 0.15, 0.27]]     # штук, размер от, до, м — ОЦЕНКА по фото взорванной породы
const DENSITY := 2600.0
const L_ROCK := 1 << 7
const L_TRAY := 1 << 6
const CACHE := "res://assets/data/hd785_rocks.res"
const VARIANTS := 10

static var _mesh := []      # сетки единичных камней
static var _hull := []      # вершины
static var _vol := []       # объём, м³

var truck: HaulTruck
var tray: AnimatableBody3D
var rid: Array[RID] = []
var shp := []
var kind := PackedInt32Array()
var size := PackedFloat32Array()
var kg := PackedFloat32Array()
var pos: PackedVector3Array = []
var spd := PackedFloat32Array()
var inside := PackedByteArray()
var mm: Array[MultiMesh] = []
var slot := PackedInt32Array()
var dust_on := true
var impacts := 0            # ударов о грунт за всё время (для звука)
var hit_kg := 0.0           # масса и число ударов с последнего чтения (звук, пыль)
var hit_n := 0
var _dg := 0.0              # пыль, ещё не выпущенная облачком, г
var _wind := 2.5
var _wet := 0.0
var _grip := -1.0
# --- уложенный груз: насыпь лежит как одно целое, пока каждому камню хватает сцепления ---
var locked := PackedByteArray()        # 1 — камень держится в насыпи (едет вместе с кузовом)
var loc: Array[Transform3D] = []       # его место в осях кузова
var heap: CollisionShape3D             # поверхность насыпи: по ней катятся сорвавшиеся камни
var top_i := PackedInt32Array()        # камни на поверхности насыпи
var top_n: Array[Vector3] = []         # нормаль склона насыпи под камнем
var top_f := PackedFloat32Array()      # предельный угол камня, градусы
var _lm := 0.0
var _lc := Vector3.ZERO
var _pv := Vector3.INF
var _acc := Vector3.ZERO
var shed := 0                          # сорвалось на ходу

## Угловатый камень: выпуклое тело из 13–16 случайных плоскостей
static func _make_rocks() -> void:
	if not _mesh.is_empty(): return
	var r := RandomNumberGenerator.new(); r.seed = 785
	for v in VARIANTS:
		var pl: Array[Plane] = []; var n := r.randi_range(13, 16); var ax := Vector3(1.0, r.randf_range(0.62, 0.85), r.randf_range(0.75, 1.0))
		for i in n:
			var y := 1.0 - 2.0 * (i + 0.5) / n; var a := i * 2.399963 + r.randf_range(-0.35, 0.35); var q := sqrt(1.0 - y * y)
			var d := Vector3(cos(a) * q, y, sin(a) * q) + Vector3(r.randf_range(-0.2, 0.2), r.randf_range(-0.2, 0.2), r.randf_range(-0.2, 0.2))
			var nn := (d.normalized() / ax).normalized(); pl.append(Plane(nn, 0.5 * r.randf_range(0.72, 1.0) * (nn * ax).length()))
		var pts := Geometry3D.compute_convex_mesh_points(pl); var u: PackedVector3Array = []
		for p in pts:
			var dup := false
			for w in u: if w.distance_to(p) < 0.012: dup = true; break
			if not dup: u.append(p)
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var vol := 0.0
		for f in pl:
			var on := []; var c := Vector3.ZERO
			for w in u: if absf(f.distance_to(w)) < 0.013: on.append(w); c += w
			if on.size() < 3: continue
			c /= on.size(); var e: Vector3 = (on[0] - c).normalized(); var g := f.normal.cross(e)
			on.sort_custom(func(p, q2): return atan2((p - c).dot(g), (p - c).dot(e)) > atan2((q2 - c).dot(g), (q2 - c).dot(e)))
			for i in range(1, on.size() - 1):
				for w in [on[0], on[i], on[i + 1]]: st.set_normal(f.normal); st.set_color(Color.WHITE); st.add_vertex(w)
				vol += absf(on[0].dot(on[i].cross(on[i + 1]))) / 6.0
		_mesh.append(st.commit()); _hull.append(u); _vol.append(vol)

static func body_box(a: Array) -> ConvexPolygonShape3D:
	var s := ConvexPolygonShape3D.new(); s.points = PackedVector3Array(a); return s

func setup(t: HaulTruck, kind_mat := "rock") -> void:
	truck = t; _make_rocks(); name = "RockLoad"; top_level = true; process_priority = 50
	var piv: Vector3 = t.body_pivot.position
	tray = AnimatableBody3D.new(); tray.sync_to_physics = false; tray.collision_layer = L_TRAY; tray.collision_mask = 0; tray.top_level = true
	var pm := PhysicsMaterial.new(); pm.friction = 0.42; pm.bounce = 0.05; tray.physics_material_override = pm      # порода по стали: покой ≈ 0,42 (сход при ≈ 23° наклона днища)
	var yc := func(z: float) -> float: return 2.52 + (0.3 - z) * 0.2091
	var hulls := []
	for s in [-1.0, 1.0]:                                                                     # половины днища, борта
		var p := []; for z in [0.62, -5.27]: for x in [0.0, 2.62]: p.append(Vector3(s * x, yc.call(z) + x * 0.0827, z)); p.append(Vector3(s * x, yc.call(z) - 0.55, z))
		hulls.append(p); p = []
		for z in [1.9, -5.27]: for x in [2.57, 3.1]: p.append(Vector3(s * x, 4.24 if z < 1.0 else 5.0, z)); p.append(Vector3(s * x, yc.call(z) - 0.3, z))
		hulls.append(p)
	for w in [[[2.2, 0.33], [3.6, 0.74]], [[3.6, 0.74], [4.4, 1.28]], [[4.4, 1.28], [4.93, 1.74]]]:      # передняя стенка — три наклона
		var p := []; for q in w: for x in [-2.62, 2.62]: p.append(Vector3(x, q[0], q[1])); p.append(Vector3(x, q[0] - 0.25, q[1] + 0.55))
		hulls.append(p)
	for h in hulls:
		var cs := CollisionShape3D.new(); cs.shape = body_box(h.map(func(v): return v - piv)); tray.add_child(cs)
	add_child(tray); tray.global_transform = t.body_pivot.global_transform
	var mat: StandardMaterial3D = RockMat.stone(kind_mat).duplicate(); mat.vertex_color_use_as_albedo = true       # та же порода, что в навале и обломках отвала
	var r := RandomNumberGenerator.new(); r.seed = 7; var cnt := PackedInt32Array(); cnt.resize(VARIANTS)
	for S in SIZES: for i in int(S[0]): var k := r.randi() % VARIANTS; kind.append(k); size.append(lerpf(S[1], S[2], pow(r.randf(), 1.6))); slot.append(cnt[k]); cnt[k] += 1
	for v in VARIANTS:
		var m := MultiMesh.new(); m.transform_format = MultiMesh.TRANSFORM_3D; m.use_colors = true; m.mesh = _mesh[v]; m.instance_count = cnt[v]; mm.append(m)
		var mi := MultiMeshInstance3D.new(); mi.multimesh = m; mi.material_override = mat; mi.custom_aabb = AABB(Vector3(-3000, -300, -3000), Vector3(6000, 900, 6000)); add_child(mi)
	var tot := 0.0; for i in kind.size(): tot += _vol[kind[i]] * pow(size[i], 3) * DENSITY
	var space := get_world_3d().space; print("камней ", kind.size(), ", масса по объёму ", snappedf(tot / 1000.0, 0.1), " т")
	var pool := {}
	for i in kind.size():
		var q := snappedf(size[i], 0.03); size[i] = q; var key := Vector2(kind[i], q)              # тела столкновений — общие для камней одного размера
		if not pool.has(key): var s := ConvexPolygonShape3D.new(); var pp: PackedVector3Array = []; for v in _hull[kind[i]]: pp.append(v * q); s.points = pp; s.margin = 0.0; pool[key] = s
		var b := PhysicsServer3D.body_create(); PhysicsServer3D.body_set_mode(b, PhysicsServer3D.BODY_MODE_RIGID); PhysicsServer3D.body_add_shape(b, (pool[key] as Shape3D).get_rid())
		var m: float = _vol[kind[i]] * pow(q, 3) * DENSITY; kg.append(m)
		for pr in [[PhysicsServer3D.BODY_PARAM_MASS, m], [PhysicsServer3D.BODY_PARAM_FRICTION, 1.1], [PhysicsServer3D.BODY_PARAM_BOUNCE, 0.08], [PhysicsServer3D.BODY_PARAM_ANGULAR_DAMP, 6.0], [PhysicsServer3D.BODY_PARAM_LINEAR_DAMP, 0.02]]: PhysicsServer3D.body_set_param(b, pr[0], pr[1])
		PhysicsServer3D.body_set_collision_layer(b, L_ROCK); PhysicsServer3D.body_set_collision_mask(b, 1 | L_ROCK | L_TRAY); PhysicsServer3D.body_add_collision_exception(b, t.get_rid())
		PhysicsServer3D.body_set_state(b, PhysicsServer3D.BODY_STATE_TRANSFORM, Transform3D(Basis(), Vector3(0, -900 - i, 0))); PhysicsServer3D.body_set_space(b, space); PhysicsServer3D.body_set_state(b, PhysicsServer3D.BODY_STATE_SLEEPING, true)
		rid.append(b); shp.append(pool[key]); pos.append(Vector3(0, -900, 0)); spd.append(0.0); inside.append(0)
		var g := r.randf_range(0.78, 1.12); mm[kind[i]].set_instance_color(slot[i], Color(g * r.randf_range(0.96, 1.05), g, g * r.randf_range(0.92, 1.02)))

## Взаимное сцепление: угловатые камни в уплотнённой насыпи заклинены мелочью и не катятся (сопротивление качению — угловое затухание 6 1/с);
## при подъёме кузова насыпь разрыхляется, и камни снова катятся свободно (0,7). Сдвиг держат трение камня о камень 1,1 и о сталь 0,42.
func grip(on: bool) -> void:
	var d := 6.0 if on else 0.7
	if d == _grip: return
	_grip = d
	for b in rid: PhysicsServer3D.body_set_param(b, PhysicsServer3D.BODY_PARAM_ANGULAR_DAMP, d)

## Насыпь держится трением и зацеплением угловатых кусков: относительного движения нет, пока для каждого камня склон + уклон + ускорение
## машины не превысят его предельный угол. Предел: зацепление взорванной скальной породы в уплотнённой насыпи 50…60° (угол внутреннего
## трения щебня с дилатансией), у края и у одиночных верхних камней меньше — ОЦЕНКА. Сорвавшийся камень становится свободным телом.
const HX := 22; const HZ := 30; const HS := 0.25
func lock() -> void:
	var inv := truck.body_pivot.global_transform.affine_inverse(); var hm := PackedFloat32Array(); hm.resize(HX * HZ); hm.fill(-9.0); locked.resize(rid.size()); loc.resize(rid.size()); top_i.clear(); top_n.clear(); top_f.clear(); _lm = 0.0; _lc = Vector3.ZERO
	for i in rid.size():
		if locked[i] == 0:
			var x: Transform3D = inv * (PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_TRANSFORM) as Transform3D)
			if not _in(x.origin): continue
			loc[i] = x; locked[i] = 1; PhysicsServer3D.body_set_space(rid[i], RID())
		var p := loc[i].origin; _lm += kg[i]; _lc += p * kg[i]; var r := size[i] * 0.42
		for a in range(maxi(0, int((p.x - r + 2.75) / HS)), mini(HX, int((p.x + r + 2.75) / HS) + 1)):
			for b in range(maxi(0, int((p.z - r + 2.75) / HS)), mini(HZ, int((p.z + r + 2.75) / HS) + 1)): hm[a + b * HX] = maxf(hm[a + b * HX], p.y + r * 0.85)
	_lc /= maxf(_lm, 1.0); var H := func(a: int, b: int) -> float: return hm[clampi(a, 0, HX - 1) + clampi(b, 0, HZ - 1) * HX]
	for i in rid.size():
		if locked[i] == 0: continue
		var p := loc[i].origin; var a := int((p.x + 2.75) / HS); var b := int((p.z + 2.75) / HS)
		if p.y + size[i] * 0.34 < H.call(a, b) - 0.04: continue                     # накрыт соседями — держит вся насыпь
		var gx := 0.0; var gz := 0.0; var n := 0
		for k in range(-2, 3):
			var x1: float = H.call(a + 2, b + k); var x0: float = H.call(a - 2, b + k); var z1: float = H.call(a + k, b + 2); var z0: float = H.call(a + k, b - 2)
			if minf(minf(x0, x1), minf(z0, z1)) > -8.0: gx += (x1 - x0) / (4.0 * HS); gz += (z1 - z0) / (4.0 * HS); n += 1
		var nr := Vector3(-gx / maxi(n, 1), 1.0, -gz / maxi(n, 1)).normalized(); var h := fmod(float(i) * 0.61803, 1.0)
		var stick := clampf((p.y + size[i] * 0.42 - H.call(a + 1, b) - 0.0) / size[i], 0.0, 1.0); var edge := 1.0 if (p.z < -1.6 or absf(p.x) > 2.2) else 0.0      # торчит над соседями, лежит у края
		top_i.append(i); top_n.append(nr); top_f.append(60.0 - 7.0 * h * h - 3.0 * stick - 3.0 * edge)
	if heap != null: heap.queue_free()
	var f := PackedVector3Array(); var V := func(a: int, b: int) -> Vector3: return Vector3(-2.75 + (a + 0.5) * HS, maxf(H.call(a, b), -0.4), -2.75 + (b + 0.5) * HS)
	for a in HX - 1: for b in HZ - 1:
		if maxf(H.call(a, b), H.call(a + 1, b + 1)) < -8.0: continue
		f.append_array([V.call(a, b), V.call(a + 1, b), V.call(a + 1, b + 1), V.call(a, b), V.call(a + 1, b + 1), V.call(a, b + 1)])
	var cs := ConcavePolygonShape3D.new(); cs.backface_collision = true; cs.set_faces(f); heap = CollisionShape3D.new(); heap.shape = cs; tray.add_child(heap); _pv = Vector3.INF; _acc = Vector3.ZERO

func _vel(p: Vector3) -> Vector3: return truck.linear_velocity + truck.angular_velocity.cross(p - truck.to_global(truck.center_of_mass))

func release(i: int) -> void:
	if locked[i] == 0: return
	locked[i] = 0; _lc = (_lc * _lm - loc[i].origin * kg[i]) / maxf(_lm - kg[i], 1.0); _lm -= kg[i]; var x := truck.body_pivot.global_transform * loc[i]
	PhysicsServer3D.body_set_space(rid[i], get_world_3d().space); put(i, x, _vel(x.origin)); pos[i] = x.origin; inside[i] = 1

## Разгрузка: кузов пошёл вверх — насыпь разрыхляется, дальше каждый камень сам
func unlock() -> void:
	if locked.is_empty(): return
	if heap != null: heap.queue_free(); heap = null
	for i in locked.size(): release(i)

## Склон, уклон дороги и ускорение (разгон, торможение, поворот, удар подвески) вместе — угол между нормалью склона и кажущейся тяжестью
func _hold(dt: float) -> void:
	var g := truck.body_pivot.global_transform; var c := g * _lc; var v := _vel(c)
	if _pv != Vector3.INF: _acc = _acc.lerp((v - _pv) / dt, minf(1.0, dt / 0.09))
	_pv = v; var e := g.basis.orthonormalized().transposed() * (Vector3(0, 9.81, 0) + _acc)
	if e.y < 2.0: e.y = 2.0
	e = e.normalized(); var k := top_i.size() - 1
	while k >= 0:
		if locked[top_i[k]] == 1 and rad_to_deg(acos(clampf(top_n[k].dot(e), -1.0, 1.0))) > top_f[k]: release(top_i[k]); shed += 1; top_i.remove_at(k); top_n.remove_at(k); top_f.remove_at(k)
		k -= 1

## Камень вне кузова передаётся миру (SpillWorld) и остаётся там навсегда: лёг — записью, летит — телом с той же скоростью. Своё тело — на хранение, как в clean()
var given := PackedByteArray()
func give(i: int, sp: SpillWorld) -> void:
	var x: Transform3D = PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_TRANSFORM); var v: Vector3 = PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY); var w: Vector3 = PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
	if given.is_empty(): given.resize(rid.size())
	put(i, Transform3D(Basis(), Vector3(0, -900 - i, 0))); given[i] = 1; PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_SLEEPING, true); pos[i] = Vector3(0, -900, 0); sp.in_kg += kg[i]; sp.take(kind[i], size[i], kg[i], x, v, -1.0, w)
var _gq := PackedFloat32Array()
func _hand_over(i: int, x: Transform3D, v: float, dt: float, sp: SpillWorld) -> void:
	if _gq.is_empty(): _gq.resize(rid.size())
	if v > 0.08: _gq[i] = 0.0; return
	_gq[i] += dt; if _gq[i] < 0.6: return
	var q := truck.to_local(x.origin); if _in(truck.body_pivot.global_transform.affine_inverse() * x.origin) or (absf(q.x) < 3.1 and q.z > -5.6 and q.z < 5.4 and q.y > 0.9): return      # в кузове или на машине
	give(i, sp)

func _exit_tree() -> void:
	var sp := SpillWorld.get_me()
	if sp != null and sp.is_inside_tree() and not sp.is_queued_for_deletion(): for i in rid.size(): if inside[i] == 0 and pos[i].y > -800.0 and not _in(truck.body_pivot.global_transform.affine_inverse() * pos[i]): give(i, sp)
	for b in rid: PhysicsServer3D.free_rid(b)
	rid.clear()

func put(i: int, x: Transform3D, v := Vector3.ZERO) -> void:
	if not given.is_empty(): given[i] = 0
	PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_TRANSFORM, x); PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, v)
	PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY, Vector3.ZERO); PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_SLEEPING, false)

## Укладка в кузов: из сохранённого положения; нет файла — камни сыплются в кузов порциями и ложатся сами (один раз, результат сохраняется)
func fill(save := false) -> void:
	var g := truck.body_pivot.global_transform; var piv: Vector3 = truck.body_pivot.position
	if not save and ResourceLoader.exists(CACHE):
		var a: Array = load(CACHE).get_meta("xf")
		locked.resize(rid.size()); loc.resize(rid.size())
		for i in mini(a.size(), rid.size()): if a[i] != null: loc[i] = a[i]; locked[i] = 1; PhysicsServer3D.body_set_space(rid[i], RID()); pos[i] = g * (a[i] as Transform3D).origin
		lock(); return
	var ord := range(rid.size()); var r := RandomNumberGenerator.new(); r.seed = 3
	for i in range(ord.size() - 1, 0, -1): var j := r.randi_range(0, i); var c = ord[i]; ord[i] = ord[j]; ord[j] = c
	var cells := []
	for ix in 8: for iz in 8: cells.append(Vector2(-1.9 + ix * 0.54, -3.25 + iz * 0.45))      # не ближе 2 м к заднему краю: в пути теряются только отдельные камни
	var n := 0
	while n < ord.size():
		for c: Vector2 in cells:
			if n >= ord.size(): break
			put(ord[n], Transform3D(Basis(Quaternion(Vector3(r.randf() - 0.5, r.randf() - 0.5, r.randf() - 0.5).normalized(), r.randf() * TAU)), g * (Vector3(c.x + r.randf_range(-0.1, 0.1), 5.6 + r.randf() * 0.5, c.y) - piv)), Vector3(0, -3, 0)); n += 1
		for k in 36: await get_tree().physics_frame
	for k in 480: await get_tree().physics_frame
	if save:
		var inv := truck.body_pivot.global_transform.affine_inverse(); var a := []; var ok := 0
		for i in rid.size():
			var x: Transform3D = inv * (PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_TRANSFORM) as Transform3D); var good := _in(x.origin) and not (size[i] > 0.19 and (x.origin.z < -1.85 or (absf(x.origin.x) > 2.1 and x.origin.y > 1.0)))      # у самого края и на бортах крупных камней нет: экскаваторщик их не оставляет
			a.append(x if good else null); ok += int(good)
		DirAccess.make_dir_recursive_absolute("res://assets/data"); var rs := Resource.new(); rs.set_meta("xf", a); print("укладка сохранена: в кузове ", ok, " из ", rid.size(), " код ", ResourceSaver.save(rs, CACHE))

static func _in(p: Vector3) -> bool: return absf(p.x) < 2.75 and p.z > -2.75 and p.z < 4.6 and p.y > -0.75 + minf(0.0, -p.z * 0.05) and p.y < 4.0

## Убрать камни, скатившиеся при укладке и трогании (до съёмки): в кадре — только то, что выпало в пути
func clean() -> void:
	state(); var sp := SpillWorld.get_me()
	for i in rid.size():
		if inside[i] == 0 and pos[i].y > -800.0 and sp != null: give(i, sp)              # не удаляются, а остаются в мире
		elif inside[i] == 0 and pos[i].y > -800.0: put(i, Transform3D(Basis(), Vector3(0, -900 - i, 0))); PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_SLEEPING, true)

## Сколько камней лежит вне кузова (выпало в пути или выгружено): [штук, кг]
func lost() -> Array:
	var n := 0; var m := 0.0
	for i in rid.size(): if inside[i] == 0 and pos[i].y > -800.0: n += 1; m += kg[i]
	for i in given.size(): if given[i] == 1: n += 1; m += kg[i]                      # отданные миру (SpillWorld) — тоже выпавшие
	return [n, snappedf(m, 1.0)]

## Масса и центр тяжести груза, который ещё в кузове (в осях машины), и его момент вокруг оси опрокидывания, Н·м (плюс — против подъёма)
## Уложенная насыпь едет вместе с кузовом (kg_l, c). Свободные камни давят на днище силой: нормальная составляющая веса и трение не больше
## μ·N; остальное держит куча за машиной. Поэтому у поднятого кузова опрокидывающий момент меньше, чем от полного веса породы в его объёме.
const FN := Vector3(0, 0.97883, 0.20467)       # нормаль днища в осях кузова (уклон 0,2091 к переду)
const FT := Vector3(0, 0.20467, -0.97883)      # к заднему краю
const FD := 0.2496                             # FN·p для точек днища
func state() -> Dictionary:
	var B := truck.body_pivot.global_transform; var inv := B.affine_inverse(); var ti := truck.global_transform.affine_inverse(); var h := B.origin; var f := truck.global_transform.basis.z; f.y = 0; f = f.normalized()
	var m := 0.0; var c := Vector3.ZERO; var mo := 0.0; var L := locked.size() > 0; var ml := 0.0
	if L and _lm > 0.0: var gc := B * _lc; ml = _lm; c = ti * gc; mo = _lm * 9.81 * (gc - h).dot(f)
	var fr := Vector3.ZERO
	for i in rid.size():
		if L and locked[i] == 1: inside[i] = 1; continue
		var w := kg[i]; var p: Vector3 = inv * pos[i]; var q := _in(p); inside[i] = int(q)
		if q: m += w; fr += (p - FN * (p.dot(FN) - FD)) * w
	var fv := Vector3.ZERO; var fp := h
	if m > 0.0:
		var g := B.basis.orthonormalized().transposed() * Vector3(0, -9.81, 0); var n := maxf(0.0, -g.dot(FN)) * m; var tq := clampf(g.dot(FT) * m, -0.42 * n, 0.42 * n)
		fv = B.basis.orthonormalized() * (FT * tq - FN * n); fp = B * (fr / m); var r := fp - h; mo += -fv.y * r.dot(f) + fv.dot(f) * r.y
	return {"kg": m + ml, "kg_l": ml, "c": c, "moment": mo, "f": fv, "fp": fp}

func _physics_process(dt: float) -> void:
	tray.global_transform = truck.body_pivot.global_transform; var made := 0; var sp := SpillWorld.get_me(); if sp != null and given.size() > 0: sp.keep_hot(truck.global_position, 16.0)
	_wind = DustClouds.get_me().wind().length(); _wet = DustClouds.get_me().wet()
	var L := locked.size() > 0
	if L and _lm > 0.0: _hold(dt)
	for i in rid.size():
		if L and locked[i] == 1: continue
		var x: Transform3D = PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_TRANSFORM); pos[i] = x.origin
		if inside[i] == 1: spd[i] = 0.0; continue
		var v: float = (PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY) as Vector3).length()
		if sp != null and x.origin.y > -800.0: _hand_over(i, x, v, dt, sp)
		if spd[i] - v > 1.6 and x.origin.y > -800.0:                                     # удар: скорость упала за шаг
			impacts += 1; hit_n += 1; hit_kg += kg[i]
			if dust_on: _dg += DustClouds.drop_g(kg[i], _wind, _wet) * 4.0 * clampf(spd[i] / 5.0, 0.2, 2.0)       # ×4 — свежевзорванная сухая порода с пылью на гранях, ОЦЕНКА
			if _dg > 0.0 and made < 4: made += 1; DustClouds.get_me().puff(x.origin, _dg, 0.45 + 0.10 * pow(kg[i], 0.333), Vector3(randf_range(-0.9, 0.9), randf_range(0.3, 1.3), randf_range(-0.9, 0.9))); _dg = 0.0
		spd[i] = v

func _process(_dt: float) -> void:
	var L := locked.size() > 0; var g := truck.body_pivot.global_transform
	for i in rid.size():
		var x: Transform3D = g * loc[i] if L and locked[i] == 1 else PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_TRANSFORM)
		mm[kind[i]].set_instance_transform(slot[i], x * Transform3D(Basis.from_scale(Vector3.ONE * size[i]), Vector3.ZERO))
