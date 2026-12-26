class_name CabMotion
extends Node3D
## Движение кабины для всего, что в ней висит, лежит и колышется. Раз в шаг физики снимаются скорость, ускорение и вращение кузова (разгон, торможение,
## поворот, ухабы, крен на подвеске) и раздаются вещам: подвеске, шнуру рации, шторам, ремням, журналу, мачте с флажком.
## Снимать надо в шаге физики: по кадрам экрана (144 Гц против 60) половина кадров видела машину стоящей, а на следующем — рывок в 25 м/с².
const NEAR := 24.0                           # дальше вещи в кабине не разглядеть, м
static var everywhere: bool = false          # показ и проверка: считать без камеры
var vel: Vector3 = Vector3.ZERO              # скорость кабины в мире, м/с
var acc: Vector3 = Vector3.ZERO              # ускорение в осях кабины, м/с²
var om: Vector3 = Vector3.ZERO               # угловая скорость в осях кабины, рад/с
var al: Vector3 = Vector3.ZERO               # угловое ускорение, рад/с²
var gr: Vector3 = Vector3(0, -9.81, 0)       # тяжесть в осях кабины
var close: bool = false
var _u: Array[Node] = []                     # кто на ней едет: cab_step(m, dt) — шаг, cab_rest(m) — сразу в покой
var _p: Vector3 = Vector3.INF
var _v: Vector3 = Vector3.ZERO
var _q: Basis = Basis.IDENTITY
var _w: Vector3 = Vector3.ZERO
var _n: int = 0
var _rested: bool = false

static func of(par: Node3D) -> CabMotion:
	var c: CabMotion = par.get_node_or_null("CabMotion") as CabMotion
	if c == null:
		c = CabMotion.new()
		c.name = "CabMotion"
		c.position = Vector3(0, 1.3, 0)
		par.add_child(c)
	return c

func add(u: Node) -> void:
	_u.append(u)

## Сила на килограмм в точке p (оси кабины): тяжесть минус ускорение этой точки
func force_at(p: Vector3) -> Vector3:
	var r: Vector3 = p - position
	return gr - acc - al.cross(r) - om.cross(om.cross(r))

func _physics_process(dt: float) -> void:
	if G.world == null or G.paused or dt <= 0.0 or not is_visible_in_tree():
		return
	var cam: Camera3D = get_viewport().get_camera_3d()
	var p: Vector3 = global_position
	close = everywhere or (cam != null and cam.global_position.distance_squared_to(p) < NEAR * NEAR)
	var q: Basis = global_basis.orthonormalized()
	gr = q.inverse() * Vector3(0, -9.81, 0)
	if _p == Vector3.INF or p.distance_to(_p) > maxf(5.0, 40.0 * dt) or G.fixed_dt > 0.0 or dt > 0.055:      # поставили в другое место, съёмка или игра ускорена
		vel = (p - _p) / dt if dt > 0.055 and _p != Vector3.INF else Vector3.ZERO
		_p = p
		_q = q
		_v = vel
		_n = 0
		acc = Vector3.ZERO
		om = Vector3.ZERO
		al = Vector3.ZERO
		for u: Node in _u:
			u.call("cab_rest", self)
		return
	vel = (p - _p) / dt
	var d: Basis = _q.inverse() * q
	var w: Vector3 = Vector3(d.y.z - d.z.y, d.z.x - d.x.z, d.x.y - d.y.x) * 0.5 / dt      # малый поворот за шаг
	if _n >= 2:
		acc = acc.lerp(q.inverse() * ((vel - _v) / dt).limit_length(45.0), 0.6)
		al = al.lerp(((w - _w) / dt).limit_length(60.0), 0.6)
	om = w
	_p = p
	_q = q
	_v = vel
	_w = w
	_n += 1
	for u: Node in _u:
		u.call("cab_step", self, dt)
