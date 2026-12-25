class_name SlideDoor
extends AutoDoor
## Автоматические раздвижные двери: две створки расходятся вдоль стены, когда рядом человек.
## Начало координат узла — середина проёма на уровне пола, створки ходят по местной оси X.

const RUN: float = 0.96             # ход каждой створки, м
const V: float = 0.95               # м/с
var _leaves: Array[MeshInstance3D] = []
var _bodies: Array[AnimatableBody3D] = []
var _base: Array[Vector3] = []
var _dir: Array[float] = []

## Створка: at — её место относительно проёма, dir — куда уезжает (−1 или +1)
func add_leaf(mi: MeshInstance3D, at: Vector3, dir: float) -> void:
	_free_dir = Vector3.ZERO
	var bb: AABB = mi.mesh.get_aabb()
	var b: AnimatableBody3D = AnimatableBody3D.new()
	b.sync_to_physics = false
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = bb.size.max(Vector3(0.04, 0.04, 0.04))
	cs.shape = bs
	cs.position = bb.get_center()
	b.add_child(cs)
	add_child(b)
	add_child(mi)
	mi.position = at
	b.position = at
	_leaves.append(mi)
	_bodies.append(b)
	_base.append(at)
	_dir.append(dir)
	leaf = _leaves[0]
	body = _bodies[0]

## Доля открытия 0…1 (для съёмки и проверок)
func set_open(k: float) -> void:
	angle = clampf(k, 0.0, 1.0)
	goal = angle
	_place()

func _place() -> void:
	var e: float = smoothstep(0.0, 1.0, angle) * RUN
	for i: int in _leaves.size():
		var p: Vector3 = _base[i] + Vector3(_dir[i] * e, 0.0, 0.0)
		_leaves[i].position = p
		_bodies[i].position = p

func _physics_process(dt: float) -> void:
	_chk -= dt
	if _chk <= 0.0:
		_chk = 0.15
		if _near() != Vector3.INF:
			goal = 1.0
			_hold = 1.6
		else:
			_hold -= 0.15
			if _hold <= 0.0 or locked:
				goal = 0.0
	if absf(angle - goal) > 0.001:
		angle = move_toward(angle, goal, V / RUN * dt)
		_place()
