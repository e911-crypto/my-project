class_name LooseItem
extends Node3D
## Вещь, которая лежит на торпедо или стоит в подстаканнике. Держит её только трение: на спокойном ходу лежит, при резком торможении съезжает к стеклу и там остаётся,
## на сильном ухабе подпрыгивает. slide — журнал и перчатки; roll — ручка на обложке, катается от каждого поворота; cup — стакан, кренится в гнезде на свой зазор.
var kind: String = "slide"
var mu: float = 0.5                          # трение покоя; скольжения — на 20 % меньше
var lim: Vector4 = Vector4(-0.03, 0.03, -0.03, 0.03)      # куда может съехать: −x, +x, −z, +z в осях опоры, м
var ax: Vector3 = Vector3.RIGHT              # куда катится ручка
var rad: float = 0.0043
var arm: Node3D = null                       # шнурок ручки: поворачивается за ней вокруг угла журнала
var _s: Vector2 = Vector2.ZERO
var _u: Vector2 = Vector2.ZERO
var _h: float = 0.0
var _vh: float = 0.0
var _yaw: float = 0.0
var _p0: Vector3
var _b0: Basis
var _at: Node3D                              # место в осях кабины

## Вещи n (дети узла места) переезжают в подвижный узел
static func make(place: Node3D, parts: Array[Node3D], knd: String, m: float, l: Vector4, o := Vector3.ZERO) -> LooseItem:
	var c: LooseItem = LooseItem.new()
	c.name = "Loose_" + knd
	c.kind = knd
	c.mu = m
	c.lim = l
	c.position = o
	c._p0 = o
	c._at = place
	place.add_child(c)
	for q: Node3D in parts:
		var t: Transform3D = q.transform
		q.get_parent().remove_child(q)
		c.add_child(q)
		q.transform = Transform3D(t.basis, t.origin - o)
	return c

func cab_rest(_m: CabMotion) -> void:
	_u = Vector2.ZERO
	_vh = 0.0
	_h = 0.0

func cab_step(m: CabMotion, dt: float) -> void:
	if not m.close:
		return
	var par: Node3D = m.get_parent() as Node3D
	var t: Transform3D = par.global_transform.affine_inverse() * _at.global_transform
	var f: Vector3 = t.basis.orthonormalized().inverse() * m.force_at(t.origin)
	var n: float = maxf(-f.y, 0.0)
	var q: Vector2 = Vector2(f.x, f.z)
	if kind == "cup":
		var aim: Vector2 = (q / maxf(n, 2.0) * 0.10).limit_length(0.030)
		var w: float = TAU * 6.5
		for i: int in 4:
			_u += ((aim - _s) * w * w - _u * 0.44 * w) * dt * 0.25
			_s += _u * dt * 0.25
		basis = Basis(Vector3(0, 0, -1), _s.x) * Basis(Vector3.RIGHT, _s.y)
		return
	if kind == "roll":
		var a: float = f.dot(ax) * 0.667
		var r: float = 0.035 * n
		_u.x = move_toward(_u.x + a * dt, 0.0, r * dt)
		_s.x += _u.x * dt
		if _s.x < lim.x or _s.x > lim.y:
			_s.x = clampf(_s.x, lim.x, lim.y)
			_u.x *= -0.25
		position = _p0 + ax * _s.x
		basis = Basis(Vector3.UP.cross(ax).normalized(), clampf(_s.x / rad, -0.9, 0.9))
		if arm != null:
			arm.rotation.y = _s.x / 0.131
		return
	# подпрыгнула — в воздухе трения нет
	if _h > 0.0 or f.y > 0.0:
		_vh += f.y * dt
		_h += _vh * dt
		n = 0.0
		if _h <= 0.0:
			_h = 0.0
			_vh = -_vh * 0.15 if _vh < -0.15 else 0.0
	if _u.length() > 1e-3 or q.length() > mu * n:
		var o: Vector2 = _u
		_u += q * dt
		_u = _u.move_toward(Vector2.ZERO, mu * 0.8 * n * dt)
		_s += (_u + o) * 0.5 * dt
		_yaw = clampf(_yaw + _u.x * 1.6 * dt, -0.10, 0.10)
		var c: Vector2 = Vector2(clampf(_s.x, lim.x, lim.y), clampf(_s.y, lim.z, lim.w))
		if c.x != _s.x:
			_u.x *= -0.1
		if c.y != _s.y:
			_u.y *= -0.1
		_s = c
	position = _p0 + Vector3(_s.x, _h, _s.y)
	rotation = Vector3(0, _yaw, 0)
