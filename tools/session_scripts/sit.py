p='world/warehouse.gd'; s=open(p).read()
def R(a,b):
    global s
    assert s.count(a)==1, a[:70]; s=s.replace(a,b)
R('''	## Отладочная поза (--lineuppose=elegant)''','''	## Двухзвенная обратная кинематика (плечо–предплечье, бедро–голень): сустав b1 ведёт конец цепи b3 в точку target
	## (координаты скелета), колено/локоть смотрит в сторону pole. Возвращает итоговый поворот звена b2 (для кисти/стопы).
	func _arc(a: Vector3, b: Vector3) -> Basis:
		if a.cross(b).length() < 1e-5: return Basis.IDENTITY
		return Basis(Quaternion(a.normalized(), b.normalized()))
	func _delta(i: int) -> Basis:
		if i < 0: return Basis.IDENTITY
		return skel.get_bone_global_pose(i).basis.orthonormalized() * skel.get_bone_global_rest(i).basis.orthonormalized().inverse()
	func _ik2(b1: String, b2: String, b3: String, target: Vector3, pole: Vector3) -> Basis:
		var i1: int = bi[b1]; var i2: int = bi[b2]; var i3: int = bi[b3]
		var r1 := skel.get_bone_global_rest(i1).origin; var r2 := skel.get_bone_global_rest(i2).origin; var r3 := skel.get_bone_global_rest(i3).origin
		var L1 := r1.distance_to(r2); var L2 := r2.distance_to(r3)
		var pd := _delta(skel.get_bone_parent(i1))
		var S := skel.get_bone_global_pose(i1).origin
		var dv := target - S; var dist := clampf(dv.length(), 0.05, L1 + L2 - 0.003); var dir := dv.normalized()
		var a := (L1 * L1 - L2 * L2 + dist * dist) / (2.0 * dist); var h := sqrt(maxf(0.0, L1 * L1 - a * a))
		var pp := pole - dir * pole.dot(dir)
		pp = pp.normalized() if pp.length() > 1e-4 else Vector3.UP
		var E := S + dir * a + pp * h; var T := S + dir * dist
		var D1 := _arc(r2 - r1, E - S); var D2 := _arc(r3 - r2, T - E)
		_wr(b1, pd.inverse() * D1); _wr(b2, D1.inverse() * D2)
		return D2
	## Посадка за руль: seat — цели в координатах машины-родителя (таз, руль, пол, педали); всё считается по габаритам деталей модели
	var seat := {}
	var _seat_placed := false
	func _veh_to_skel(p: Vector3) -> Vector3:
		return skel.global_transform.affine_inverse() * (get_parent().global_transform * p)
	func _pose_sit(dt: float) -> void:
		t += dt
		var bus: bool = seat.get("bus", false)
		_wr("pelvis", _e()); _wr("spine", _e(0.04 if bus else -0.06)); _wr("chest", _e(0.02 if bus else -0.04, 0.0, sin(t * 0.7) * 0.01))
		var pi4: int = bi["pelvis"]
		skel.set_bone_pose_position(pi4, skel.get_bone_rest(pi4).origin)
		if not _seat_placed:      # таз — точно над подушкой кресла (смещение считается один раз, дальше фигура едет вместе с машиной)
			var pel: Vector3 = skel.global_transform * skel.get_bone_global_rest(pi4).origin
			global_position += get_parent().global_transform * (seat.hip as Vector3) - pel
			_seat_placed = true
		var wc: Vector3 = seat.wheel; var wu: Vector3 = seat.wheel_up; var wr: float = seat.wheel_r
		for i in 2:
			var sd := "L" if i == 0 else "R"; var sg := 1.0 if i == 0 else -1.0
			# ноги: стопы на полу у педалей, колени вперёд-вверх, чуть разведены
			var hipj: Vector3 = skel.get_bone_global_pose(bi["thigh." + sd]).origin
			var hv: Vector3 = skel.global_transform * hipj
			var foot_v: Vector3 = get_parent().global_transform.affine_inverse() * hv
			foot_v = Vector3(foot_v.x + sg * 0.04, float(seat.floor) + 0.085, float(seat.pedal_z))
			var Dsh := _ik2("thigh." + sd, "shin." + sd, "foot." + sd, _veh_to_skel(foot_v), Vector3(sg * 0.15, 0.6, 1.0))
			_wr("foot." + sd, Dsh.inverse() * _e(-0.15))                        # стопа на полу, носок чуть приподнят к педали
			# руки на ободе руля «на 10 и 2 часа»; запястье чуть ближе к водителю, чем точка хвата
			var grip: Vector3 = wc + wu * (wr * 0.5) + Vector3(sg * wr * 0.866, 0, 0)
			var wrist: Vector3 = grip + Vector3(0, -0.02, -0.06)
			var Dfa := _ik2("upperarm." + sd, "forearm." + sd, "hand." + sd, _veh_to_skel(wrist), Vector3(sg * 0.8, -1.0, -0.3))
			_wr("hand." + sd, Dfa.inverse() * Dfa * _e(0.0, 0.0, -sg * 0.25)) # кисть по оси предплечья, ладонь повёрнута к ободу
			_fingers_to(sd, 0.85, dt)                                            # обхват обода
		_wr("neck", _e(-0.02 if bus else 0.06)); _wr("head", _e(0.0, sin(t * 0.25) * 0.12, 0.0))   # смотрит на дорогу, изредка по сторонам
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_face_anim(dt)
	## Отладочная поза (--lineuppose=elegant)''')
R('''	func _process_skel(dt: float) -> void:
''','''	func _process_skel(dt: float) -> void:
		if not seat.is_empty(): _pose_sit(dt); return
''')
open(p,'w').write(s)

p='sim/aux_vehicle.gd'; s=open(p).read()
R('''func _process(_dt: float) -> void:
	for c in cyls: c.update()''','''func _process(_dt: float) -> void:
	for c in cyls: c.update()
	if driver_fig != null and is_instance_valid(driver_fig):
		driver_fig.visible = moving or v_cur > 0.05 or status != "idle"      # на стоянке кабина пустая

## Водитель в кабине (пикапы, автобусы): кресло, руль и пол берутся из габаритов деталей модели (<модель>_body.glb.parts.json)
const SEAT_KINDS := ["hilux", "l200", "patriot", "paz", "kamaz_bus"]
var driver_fig = null
static func seat_def(dir: String) -> Dictionary:
	var f := FileAccess.open("res://assets/models/%s/%s_body.glb.parts.json" % [dir, dir], FileAccess.READ)
	if f == null: return {}
	var parts = JSON.parse_string(f.get_as_text())
	if not (parts is Array): return {}
	var cush := {}; var rim := {}
	var box := func(e: Dictionary) -> AABB:
		var l: Array = e.local; var o: Array = e.xf
		return AABB(Vector3(float(o[9]) + float(l[0]), float(o[10]) + float(l[1]), float(o[11]) + float(l[2])), Vector3(float(l[3]), float(l[4]), float(l[5])))
	for e in parts:
		var n: String = str(e.name)
		if (n.begins_with("seat_front_cushion") or n.begins_with("cab_seat_cushion")) and box.call(e).get_center().x > 0.0: cush = e
		if n.begins_with("cab_steering_wheel") or n.begins_with("cab_steering_rim"): rim = e
	if cush.is_empty() or rim.is_empty(): return {}
	var cb: AABB = box.call(cush); var rb: AABB = box.call(rim); var c := cb.get_center()
	var bus := str(cush.name).begins_with("cab_seat")
	var up := Vector3(0, rb.size.y, rb.size.z).normalized()
	return {"bus": bus, "hip": Vector3(c.x, cb.end.y + 0.09, c.z - 0.08), "wheel": rb.get_center(), "wheel_up": up, "wheel_r": rb.size.x * 0.5 - 0.017,
		"floor": c.y - (0.49 if bus else 0.2), "pedal_z": c.z + (0.66 if bus else 0.52)}
func _setup_driver() -> void:
	if not (kind in SEAT_KINDS) or G.staff == null: return
	var sd := seat_def(kind)
	if sd.is_empty(): return
	var p: Dictionary = G.staff.by_position("Водитель вахтового автобуса", "day") if kind in ["paz", "kamaz_bus"] else {}
	if p.is_empty() or kind == "paz":
		var pool: Array = G.staff.people.filter(func(q): return str(q.get("position", "")).find("Водитель") >= 0 or str(q.get("position", "")).find("мастер") >= 0)
		if pool.is_empty(): return
		p = pool[abs(hash(number)) % pool.size()]
	var w = Warehouse.Worker.new(p, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1))
	w.seat = sd; add_child(w); w.visible = false; driver_fig = w''')
open(p,'w').write(s)
print("OK")
