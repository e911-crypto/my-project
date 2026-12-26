class_name MirrorCharm
extends Node3D
## Подвеска на салонном зеркале (идеи 484 и 469): у каждой машины своя. Это цепочка звеньев, а не одна стрелка: шнур, сам предмет и кисти качаются каждый по-своему,
## кисть отстаёт от подвески, на сильном ухабе шнур провисает, на уклоне всё висит отвесно, на повороте предмет разворачивается вокруг шнура.
## Модели — tools/town/pickup/charms.py: tumar — кожаный тумар с кистями, beads — чётки, fob — брелок-подшипник на ремешке, pennant — вымпел с бахромой.
## Звено: [узел сетки, верхняя точка, нижняя точка, предыдущее звено, гибкое (тянет, но не толкает), масса, затухание 1/с]
const CH: Dictionary = {
	"tumar": [["tumar_a", Vector3(0, -0.0205, 0), Vector3(0, -0.0555, 0), -1, true, 0.10, 0.5], ["tumar_b", Vector3(0, -0.0555, 0), Vector3(0, -0.0975, 0), 0, false, 1.0, 0.35],
		["tumar_t0", Vector3(-0.020, -0.1117, 0), Vector3(-0.020, -0.1400, 0), 1, true, 0.05, 2.2], ["tumar_t1", Vector3(0, -0.1117, 0), Vector3(0, -0.1400, 0), 1, true, 0.05, 2.0], ["tumar_t2", Vector3(0.020, -0.1117, 0), Vector3(0.020, -0.1400, 0), 1, true, 0.05, 2.4]],
	"beads": [["beads_a", Vector3(0, 0.0, 0), Vector3(0, -0.0330, 0), -1, false, 0.5, 0.6], ["beads_b", Vector3(0, -0.0330, 0), Vector3(0, -0.0660, 0), 0, false, 0.5, 0.6], ["beads_c", Vector3(0, -0.0660, 0), Vector3(0, -0.0990, 0), 1, false, 0.5, 0.6],
		["beads_d", Vector3(0, -0.0990, 0), Vector3(0, -0.1320, 0), 2, false, 0.5, 0.6], ["beads_e", Vector3(0, -0.1320, 0), Vector3(0, -0.1560, 0), 3, true, 0.25, 0.8], ["beads_t0", Vector3(0, -0.1560, 0), Vector3(0, -0.2000, 0), 4, true, 0.06, 2.2]],
	"fob": [["fob_a", Vector3(0, -0.0220, 0), Vector3(0, -0.0770, 0), -1, false, 0.10, 0.7], ["fob_b", Vector3(0, -0.0770, 0), Vector3(0, -0.1090, 0), 0, false, 1.0, 0.25]],
	"pennant": [["pennant_a", Vector3(0, 0.0205, 0), Vector3(0, -0.0265, 0), -1, false, 0.7, 0.5], ["pennant_b", Vector3(0, -0.0265, 0), Vector3(0, -0.0800, 0), 0, false, 0.4, 2.6],
		["pennant_t0", Vector3(0.045, -0.0290, 0), Vector3(0.045, -0.0520, 0), 0, true, 0.04, 2.2], ["pennant_t1", Vector3(-0.045, -0.0290, 0), Vector3(-0.045, -0.0520, 0), 0, true, 0.04, 2.4]]}
const TW: Dictionary = {"tumar": 0.22, "beads": -0.5, "fob": 0.6, "pennant": 0.10}      # как предмет развёрнут в покое, рад
var _c: Array = []                  # описание звеньев
var _x: PackedVector3Array = PackedVector3Array()      # нижние точки звеньев, оси подвески
var _u: PackedVector3Array = PackedVector3Array()
var _n: Array[Node3D] = []
var _L: PackedFloat64Array = PackedFloat64Array()
var _tw0: float = 0.0
var _front: float = 0.0
var _tw: float = 0.0                # разворот вокруг шнура
var _tu: float = 0.0
var _flat: bool = false             # полотнище вымпела вбок гнётся только вместе с перекладиной
static var _src: Dictionary = {}

## at — точка подвеса под зеркалом в осях par; front — свободное место впереди, м (0 — стекло далеко): при торможении подвеска упирается, а не проходит насквозь
static func fit(par: Node3D, kind: String, at: Vector3, front: float = 0.0) -> void:
	if not ResourceLoader.exists("res://assets/models/props/charms.glb"):
		return
	var c: MirrorCharm = MirrorCharm.new()
	c.name = "Charm"
	c.position = at
	c._front = front
	par.add_child(c)
	c._make(kind)
	CabMotion.of(par).add(c)

func _make(kind: String) -> void:
	if _src.is_empty():
		var r: Node = (load("res://assets/models/props/charms.glb") as PackedScene).instantiate()
		for q: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
			_src[str(q.name)] = q.mesh
			for i: int in q.mesh.get_surface_count():
				q.mesh.surface_set_material(i, _mat(q.mesh.surface_get_material(i).resource_name))
		r.free()
	_c = CH[kind]
	_flat = kind == "pennant"
	if _src.has(kind):      # петля на ножке зеркала — неподвижна
		_piece(self, kind, Vector3.ZERO)
	for q: Array in _c:
		var h: Node3D = Node3D.new()
		h.name = q[0]
		add_child(h)
		_piece(h, q[0], q[1])
		_n.append(h)
		_x.append(q[2])
		_u.append(Vector3.ZERO)
		_L.append((q[1] as Vector3).distance_to(q[2]))
		if q[0] == "pennant_b":
			for s: float in [1.0, -1.0]:
				_logo(h, q[1], s)
	_tw0 = TW.get(kind, 0.0)
	_tw = _tw0
	_pose()

func _piece(par: Node3D, nm: String, o: Vector3) -> void:
	if not _src.has(nm):
		return
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "charm_" + nm
	mi.mesh = _src[nm]
	mi.position = -o
	mi.visibility_range_end = 20.0
	par.add_child(mi)
	CabinLight.mark(mi)

## Знак предприятия по волне полотнища, с обеих сторон (волна — та же формула, что в charms.py)
func _logo(par: Node3D, o: Vector3, s: float) -> void:
	var tx: Texture2D = load("res://assets/logos/grt_s.png")
	var w: float = 0.066
	var h: float = w * tx.get_height() / tx.get_width()
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j: int in 9:
		for i: int in 13:
			var x: float = (i / 12.0 - 0.5) * w * s
			var y: float = -0.034 - h * (1.0 - j / 8.0)
			var low: float = -0.0265 - 0.078 - 0.030 * (1.0 - absf(x) / 0.042)
			var q: float = (y + 0.0245) / (low + 0.0245)
			st.set_uv(Vector2(i / 12.0, 1.0 - j / 8.0))
			st.add_vertex(Vector3(x, y, 0.0022 * sin(x / 0.042 * 5.0 + q * 2.0) * q + s * 0.0013))
	for j: int in 8:
		for i: int in 12:
			for k: int in [0, 13, 1, 1, 13, 14]:
				st.add_index(j * 13 + i + k)
	st.generate_normals()
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_texture = tx
	m.albedo_color = Color(0.82, 0.82, 0.82)
	m.set_meta("real", true)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.roughness = 0.72
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "charm_logo"
	mi.mesh = st.commit()
	mi.material_override = m
	mi.position = -o
	mi.visibility_range_end = 20.0
	mi.set_meta("decal", true)
	par.add_child(mi)
	CabinLight.mark(mi)

static func _mat(nm: String) -> Material:
	var T: Dictionary = {"cord": [Color(0.075, 0.018, 0.016), 0.88, 0.0], "leather": [Color(0.115, 0.045, 0.020), 0.50, 0.0], "stitch": [Color(0.52, 0.44, 0.30), 0.80, 0.0], "silver": [Color(0.42, 0.42, 0.41), 0.34, 0.55], "stone": [Color(0.36, 0.035, 0.022), 0.16, 0.0], "wood": [Color(0.135, 0.062, 0.026), 0.36, 0.0], "tassel": [Color(0.30, 0.028, 0.024), 0.82, 0.0], "steel": [Color(0.40, 0.41, 0.42), 0.26, 0.6], "strap": [Color(0.030, 0.030, 0.032), 0.58, 0.0], "blue": [Color(0.012, 0.050, 0.200), 0.70, 0.0], "gold": [Color(0.60, 0.40, 0.075), 0.62, 0.0]}
	var a: Array = T.get(nm, [Color(0.2, 0.2, 0.2), 0.6, 0.0])
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.resource_name = nm
	m.set_meta("real", true)
	m.albedo_color = (a[0] as Color).linear_to_srgb()      # числа — в линейном цвете, как в проверочном кадре
	m.roughness = a[1]
	m.metallic = a[2]
	return m

func cab_rest(m: CabMotion) -> void:      # сразу отвесно по тяжести
	var dn: Vector3 = m.gr.normalized()
	for i: int in _c.size():
		_x[i] = _top(i) + dn * _L[i]
		_u[i] = Vector3.ZERO
	_tw = _tw0
	_tu = 0.0
	_pose()

func cab_step(m: CabMotion, dt: float) -> void:
	if not m.close:
		return
	var f: Vector3 = m.force_at(position)
	var n: int = clampi(ceili(dt / 0.0035), 1, 12)
	var h: float = dt / n
	for s: int in n:
		var old: PackedVector3Array = _x.duplicate()
		for i: int in _c.size():
			_u[i] = (_u[i] + f * h) * exp(-float(_c[i][6]) * h)
			_x[i] += _u[i] * h
		for it: int in 6:
			for i: int in _c.size():
				_link(i)
				if _front > 0.0 and _x[i].z > _front:      # упёрлась в стойку
					_x[i].z = _front
		for i: int in _c.size():
			_u[i] = (_x[i] - old[i]) / h
	# разворот вокруг шнура: при повороте машины предмет по инерции остаётся, шнур его возвращает
	_tu += (-m.al.y - (_tw - _tw0) * 9.0 - _tu * 0.9 + (_u[0].x * f.z - _u[0].z * f.x) * 1.6) * dt
	_tw = clampf(_tw + _tu * dt, _tw0 - 1.3, _tw0 + 1.3)
	_pose()

## Верх звена: точка подвеса либо место на предыдущем звене, которое уже повёрнуто
func _top(i: int) -> Vector3:
	var p: int = _c[i][3]
	if p < 0:
		return _c[i][1]
	var o: Vector3 = (_c[i][1] as Vector3) - (_c[p][2] as Vector3)
	return _x[p] if o.length_squared() < 1e-9 else _x[p] + _base(p) * o

func _base(i: int) -> Basis:
	var dn: Vector3 = (_x[i] - _top(i)).normalized()
	if dn.y > -0.05:
		dn = Vector3(dn.x, -0.05, dn.z).normalized()
	var x: Vector3 = Vector3(cos(_tw), 0, -sin(_tw)).slide(dn).normalized()
	return Basis(x, -dn, x.cross(-dn))

func _link(i: int) -> void:
	var a: Vector3 = _top(i)
	var d: Vector3 = _x[i] - a
	var L: float = _L[i]
	var l: float = d.length()
	if l < 1e-6 or (_c[i][4] and l < L):
		return
	var p: int = _c[i][3]
	var k: Vector3 = d * ((l - L) / l)
	if p < 0:
		_x[i] = a + d * (L / l)
		if _x[i].y > a.y - L * 0.35:      # выше упирается в корпус зеркала
			var e: Vector3 = Vector3(d.x, 0, d.z).normalized() * L * 0.937
			_x[i] = a + Vector3(e.x, -L * 0.35, e.z)
		return
	var wi: float = 1.0 / float(_c[i][5])
	var wp: float = 1.0 / float(_c[p][5]) if (_c[i][1] as Vector3).is_equal_approx(_c[p][2]) else 0.0      # кисть свой предмет не тянет
	_x[i] -= k * (wi / (wi + wp))
	_x[p] += k * (wp / (wi + wp))
	if _flat and p == 0 and not _c[i][4]:
		var bx: Vector3 = _base(0).x
		_x[i] -= bx * (_x[i] - _x[p]).dot(bx) * 0.9

func _pose() -> void:
	for i: int in _c.size():
		_n[i].transform = Transform3D(_base(i), _top(i))
