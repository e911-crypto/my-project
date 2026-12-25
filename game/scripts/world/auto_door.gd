class_name AutoDoor
extends Node3D
## Дверная створка на петле (из <здание>_doors.glb): начало координат узла — ось петли, вращение вокруг вертикали.
## Открывается от подошедшего (игрок от первого лица, сотрудник) на ~95° в сторону от него, закрывается через 1,5 с
## после того как рядом никого нет. Створка имеет свою коллизию и вращается вместе с ней.

var leaf: MeshInstance3D
var body: AnimatableBody3D
var angle := 0.0
var goal := 0.0
var _free_dir := Vector3.RIGHT      # от петли к свободному краю (локально)
var _hold := 0.0
var _chk := 0.0
const OPEN := 1.66                  # ≈95°
var lim := Vector2(OPEN, OPEN)      # предел хода в стороны + и − (мебель, унитаз в кабинке): <здание>_doors.json, считает tools/blender/door_geom.py --limits
var reach := 1.7                    # м: с какого расстояния открывается от подошедшего (кабины — ближе: третье число в <здание>_doors.json)
var locked := false                 # занято: створка заперта (кабина душа)
const SPEED := 2.2                  # рад/с — около 0,8 с на открытие

func setup(mi: MeshInstance3D) -> void:
	leaf = mi
	var bb: AABB = mi.mesh.get_aabb()
	var c := bb.get_center(); _free_dir = Vector3(c.x, 0, c.z).normalized() if Vector2(c.x, c.z).length() > 0.05 else Vector3.RIGHT
	body = AnimatableBody3D.new(); body.sync_to_physics = false
	var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = bb.size.max(Vector3(0.04, 0.04, 0.04)); cs.shape = bs; cs.position = c
	body.add_child(cs); add_child(body)

func _near() -> Vector3:
	var best := Vector3.INF; var bd := reach
	if locked: return best
	var me := global_position + global_transform.basis * (_free_dir * 0.45)
	var cam := get_viewport().get_camera_3d()
	if cam != null and cam.global_position.distance_squared_to(me) > 1600.0 and goal == 0.0: return best    # дальше 40 м от камеры дверь не открываем — не видно
	var fp = G.world.get("fp") if G.world else null
	if fp != null and is_instance_valid(fp):
		var d: float = Vector2(fp.global_position.x - me.x, fp.global_position.z - me.z).length()
		if d < bd and absf(fp.global_position.y - me.y) < 2.4: bd = d; best = fp.global_position      # двери другого этажа не открываются
	for w in get_tree().get_nodes_in_group("workers_all"):
		if not (w is Node3D) or not w.is_visible_in_tree(): continue
		var d2: float = Vector2(w.global_position.x - me.x, w.global_position.z - me.z).length()
		if d2 < bd and absf(w.global_position.y - me.y) < 2.4: bd = d2; best = w.global_position
	return best

func _physics_process(dt: float) -> void:
	_chk -= dt
	if _chk <= 0.0:
		_chk = 0.15 + randf() * 0.1
		var p := _near()
		if p != Vector3.INF:
			if goal == 0.0:
				# сторона, где стоит человек, относительно плоскости закрытой створки: открываем от него
				var side := (global_transform.basis * Vector3.UP.cross(_free_dir)).dot(p - global_position)
				goal = -lim.y if side > 0.0 else lim.x
				if absf(goal) < 1.4 and maxf(lim.x, lim.y) > absf(goal): goal = lim.x if lim.x > lim.y else -lim.y      # в ту сторону не открыться — дверь односторонняя
			_hold = 1.5
		else:
			_hold -= 0.15
			if _hold <= 0.0 or locked: goal = 0.0
	if absf(angle - goal) > 0.001:
		angle = move_toward(angle, goal, SPEED * dt)
		var e := sin(clampf(absf(angle) / OPEN, 0.0, 1.0) * PI * 0.5) * OPEN * signf(angle)   # плавный ход в конце
		leaf.rotation.y = e; body.rotation.y = e
