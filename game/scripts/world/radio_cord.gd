class_name RadioCord
extends Node3D
## Витой шнур тангенты рации (идея 490): концы закреплены, середина пружинит — качается вперёд-назад и вбок, на ухабах подпрыгивает.
const F := Vector3(3.1, 4.6, 3.1)            # частоты вбок, вверх, вдоль, Гц — ОЦЕНКА по шнуру Ø 11 мм длиной 15 см
var _sm: ShaderMaterial
var _d: Vector3 = Vector3.ZERO
var _u: Vector3 = Vector3.ZERO

static func make(root: Node3D, par: Node3D, at: Vector3, mi: MeshInstance3D, sm: ShaderMaterial) -> void:
	var c: RadioCord = RadioCord.new()
	c.name = "Cord"
	c.position = at
	c._sm = sm
	par.add_child(c)
	c.add_child(mi)
	CabMotion.of(root).add(c)

func cab_rest(_m: CabMotion) -> void:
	_d = Vector3.ZERO
	_u = Vector3.ZERO
	_sm.set_shader_parameter("sway", _d)

func cab_step(m: CabMotion, dt: float) -> void:
	if not m.close:
		return
	var root: Node3D = m.get_parent() as Node3D
	var t: Transform3D = root.global_transform.affine_inverse() * global_transform
	var f: Vector3 = t.basis.orthonormalized().inverse() * (m.force_at(t.origin) + Vector3(0, 9.81, 0))      # покой — под своим весом, он уже в форме сетки
	for i: int in 4:
		for k: int in 3:
			var w: float = TAU * F[k]
			_u[k] += (f[k] - _d[k] * w * w - _u[k] * 0.16 * w) * dt * 0.25
			_d[k] = clampf(_d[k] + _u[k] * dt * 0.25, -0.022, 0.022)
	_sm.set_shader_parameter("sway", _d)
