class_name Tumbleweed
extends Node3D
## Перекати-поле (солянка, качим): сухой шар ветвей 0,35…0,85 м. Катится по ветру, подпрыгивает на кочках, застревает у ограды и валов, копится там кучкой.
## Сила ветра — ½ρ·C·S·w² по скорости воздуха на высоте шара, трение качения 0,18 веса, масса 0,35…1,6 кг — ОЦЕНКА. Осенью и зимой шаров больше: растение отламывается, когда высохнет.
const KINDS: int = 4
const FENCE_CELL: float = 16.0
static var me: Tumbleweed
var all: Array = []                  ## {n, p, v, r, m, q}
var _lines: Dictionary = {}          ## клетка → [[a, b], …] пролёты оград
var _mesh: Array[ArrayMesh] = []
var _mt: ShaderMaterial
var rng: RandomNumberGenerator = RandomNumberGenerator.new()

static func start(w: Node) -> void:
	me = Tumbleweed.new()
	me.name = "Tumbleweed"
	w.add_child(me)

func _ready() -> void:
	rng.seed = 5150
	_mt = ShaderMaterial.new()
	_mt.shader = load("res://shaders/vcol.gdshader")
	_mt.set_shader_parameter("rough", 0.92)
	_mt.set_shader_parameter("spec", 0.15)
	_mt.set_shader_parameter("through", Vector3(0.06, 0.045, 0.025))
	for i: int in KINDS:
		_mesh.append(_ball())
	for s: Array in TownProps.panels:
		var c: Vector2 = ((s[0] as Vector2) + s[1]) * 0.5
		var k: Vector2i = Vector2i(floori(c.x / FENCE_CELL), floori(c.y / FENCE_CELL))
		if not _lines.has(k):
			_lines[k] = []
		_lines[k].append(s)
	var mon: int = G.date().month
	var free: int = 8 if mon in [5, 6, 7] else 20
	for i: int in free:
		for t: int in 20:
			var p: Vector3 = Vector3(rng.randf_range(-300.0, 440.0), 0.0, rng.randf_range(-420.0, 300.0))
			if DustDevils.bare(p) and G.world.terrain.zone_at(p.x, p.z) == 0:
				_add(p)
				break
	var P: Array = TownProps.panels.duplicate()      # у оград — застрявшие с прошлой осени, кучками с подветренной к степи стороны
	for i: int in mini(9 if free == 8 else 16, P.size()):
		var s: Array = P[rng.randi() % P.size()]
		var a: Vector2 = s[0]
		var b: Vector2 = s[1]
		var d: Vector2 = (b - a).normalized()
		var side: Vector2 = Vector2(-d.y, d.x)
		if side.dot(Vector2(0.9, 0.3)) > 0.0:       # чаще дует с запада и юго-запада: наносит с западной стороны
			side = -side
		for j: int in rng.randi_range(1, 4):
			var r: float = rng.randf_range(0.18, 0.40)
			var q: Vector2 = a.lerp(b, rng.randf()) + side * (r * rng.randf_range(0.85, 1.6)) + d * rng.randf_range(-0.6, 0.6)
			_add(Vector3(q.x, 0.0, q.y), r)
	print("перекати-поле: ", all.size(), " шаров, пролётов ограды ", P.size())

func _add(p: Vector3, r: float = -1.0) -> Dictionary:
	var R: float = r if r > 0.0 else rng.randf_range(0.18, 0.43)
	var n: MeshInstance3D = MeshInstance3D.new()
	n.mesh = _mesh[rng.randi() % KINDS]
	n.material_override = _mt
	n.visibility_range_end = 260.0
	add_child(n)
	var d: Dictionary = {"n": n, "p": p, "v": Vector3.ZERO, "r": R, "m": 0.55 * pow(R / 0.30, 2.2), "q": Basis.from_euler(Vector3(rng.randf(), rng.randf(), rng.randf()) * TAU)}
	d.p.y = G.world.ground_at(p.x, p.z) + R * 0.86
	all.append(d)
	_show(d)
	return d

func _show(d: Dictionary) -> void:
	(d.n as Node3D).transform = Transform3D((d.q as Basis).scaled(Vector3.ONE * float(d.r)), d.p)

func _process(dt: float) -> void:
	if G.world == null or G.paused or G.fixed_dt > 0.0:
		return
	var w: Vector3 = G.world.env_ctrl.wind_now
	var U: float = Vector2(w.x, w.z).length()
	var wet: float = G.world.env_ctrl.ground_wet
	for d: Dictionary in all:
		if U > 3.0 or (d.v as Vector3).length_squared() > 0.001:
			_step(d, w, minf(dt, 0.05), wet)

func _step(d: Dictionary, w: Vector3, dt: float, wet: float) -> void:
	var R: float = d.r
	var p: Vector3 = d.p
	var v: Vector3 = d.v
	var gy: float = G.world.ground_at(p.x, p.z)
	var on: bool = p.y - R * 0.86 < gy + 0.03
	var k: float = log((p.y - gy + 0.05) / 0.01) / log(10.0 / 0.01)      # ветер у земли слабее
	var rel: Vector3 = Vector3(w.x, 0.0, w.z) * clampf(k, 0.35, 0.8) - v
	var a: Vector3 = rel * rel.length() * (0.5 * 1.2 * 0.75 * PI * R * R / float(d.m)) + Vector3(0, -9.8, 0)
	if on:
		var gx: float = (G.world.ground_at(p.x + 0.4, p.z) - G.world.ground_at(p.x - 0.4, p.z)) / 0.8
		var gz: float = (G.world.ground_at(p.x, p.z + 0.4) - G.world.ground_at(p.x, p.z - 0.4)) / 0.8
		var f: Vector3 = Vector3(a.x - 9.8 * clampf(gx, -0.9, 0.9), 0.0, a.z - 9.8 * clampf(gz, -0.9, 0.9))
		var mu: float = 9.8 * (0.18 + 0.25 * wet)
		var h: Vector3 = Vector3(v.x, 0.0, v.z)
		if h.length() < 0.05 and f.length() < mu * 1.35:
			d.v = Vector3.ZERO
			return
		f -= (h if h.length() > 0.05 else f).normalized() * mu
		a = Vector3(f.x, maxf(a.y, 0.0), f.z)
		v.y = maxf(v.y, 0.0)
		if rng.randf() < h.length() * dt * 0.9:      # кочка или сломанная ветка — подскок
			v.y += h.length() * rng.randf_range(0.10, 0.38)
	v += a * dt
	var q: Vector3 = p + v * dt
	var ny: float = G.world.ground_at(q.x, q.z)
	if ny - gy > 0.45 and q.y - R < ny:              # стена, борт — дальше не катится
		v = Vector3(-v.x, v.y, -v.z) * 0.15
		q = p
		ny = gy
	var c: Vector2i = Vector2i(floori(q.x / FENCE_CELL), floori(q.z / FENCE_CELL))
	for j: int in range(-1, 2):
		for i: int in range(-1, 2):
			for s: Array in _lines.get(c + Vector2i(i, j), []):
				var o: Vector2 = Geometry2D.get_closest_point_to_segment(Vector2(q.x, q.z), s[0], s[1])
				var away: Vector2 = Vector2(q.x, q.z) - o
				if away.length() < R * 0.9 and q.y - ny < 1.3:
					var n: Vector2 = away.normalized() if away.length() > 0.001 else Vector2(1, 0)
					q.x = o.x + n.x * R * 0.9
					q.z = o.y + n.y * R * 0.9
					var into: float = Vector2(v.x, v.z).dot(n)
					if into < 0.0:
						v.x -= n.x * into * 1.15
						v.z -= n.y * into * 1.15
					v.x *= 0.96
					v.z *= 0.96
	q.y = maxf(q.y, ny + R * 0.86)
	if absf(q.x) > 960.0 or absf(q.z) > 960.0:      # укатился за край — придёт другой с наветренной стороны
		var u: Vector3 = Vector3(w.x, 0.0, w.z).normalized()
		q = Vector3(clampf(-u.x * 420.0 + 60.0, -900.0, 900.0), 0.0, rng.randf_range(-400.0, 300.0))
		q.y = G.world.ground_at(q.x, q.z) + R
	var m: Vector3 = q - p
	m.y = 0.0
	if m.length() > 0.0005:
		d.q = (Basis(Vector3(m.z, 0.0, -m.x).normalized(), m.length() / R) * (d.q as Basis)).orthonormalized()
	d.p = q
	d.v = v
	_show(d)

## Шар: дуги стеблей от корневой шейки к поверхности, на каждой — кривые веточки
func _ball() -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tip: Array = []      # концы ветвей: от них плетётся наружная путаница
	for i: int in 17:      # стебель ветвится у самого корня, дуги расходятся и загибаются внутрь
		var f: float = (i + 0.5) / 17.0
		var y: float = 0.92 - 1.45 * f
		var a: float = i * 2.39996 + rng.randf_range(-0.35, 0.35)
		var out: Vector3 = Vector3(cos(a) * sqrt(1.0 - y * y), y, sin(a) * sqrt(1.0 - y * y))
		var c0: Vector3 = Vector3(rng.randfn(0, 0.02), -0.60, rng.randfn(0, 0.02))
		var turn: Vector3 = out.cross(Vector3.UP).normalized() * rng.randf_range(-0.35, 0.35)
		var mid: Vector3 = (c0 + out) * 0.5 + Vector3(out.x, 0.0, out.z) * 0.42 + turn
		var pts: PackedVector3Array = PackedVector3Array()
		var L: float = rng.randf_range(0.74, 0.96)
		for j: int in 8:
			var t: float = j / 7.0
			pts.append((c0 * (1 - t) * (1 - t) + mid * 2.0 * t * (1 - t) + out * L * t * t) + Vector3(rng.randfn(0, 0.03), rng.randfn(0, 0.03), rng.randfn(0, 0.03)) * minf(t * 3.0, 1.0))
		var col: Color = _straw() * rng.randf_range(0.70, 0.95)
		_twig(st, pts, 0.013, 0.004, col)
		for j: int in range(1, 8):
			for s: int in 3:
				var e: Vector3 = _curl(st, pts[j], pts[j] - pts[j - 1], rng.randf_range(0.22, 0.46), 0.0050, col * rng.randf_range(0.95, 1.2))
				tip.append(e)
	for i: int in tip.size():      # тонкие веточки цепляются друг за друга по поверхности шара
		var b: Vector3 = tip[i]
		for s: int in 2:
			_curl(st, b, b.cross(Vector3(rng.randfn(), rng.randfn(), rng.randfn())), rng.randf_range(0.16, 0.36), 0.0030, _straw() * rng.randf_range(0.85, 1.15))
	return st.commit()

func _straw() -> Color:
	return Color(0.400, 0.335, 0.235).lerp(Color(0.560, 0.500, 0.385), rng.randf())

## Кривая веточка от точки b: идёт вдоль шара, гнётся и не выходит за его поверхность; возвращает конец
func _curl(st: SurfaceTool, b: Vector3, d0: Vector3, l: float, r0: float, col: Color) -> Vector3:
	var o: Vector3 = b.normalized() if b.length() > 0.05 else Vector3.UP
	var d: Vector3 = (d0.normalized() * 0.55 + Vector3(rng.randfn(0, 0.55), rng.randfn(0, 0.55), rng.randfn(0, 0.55)) + o * 0.25).normalized()
	var bend: Vector3 = Vector3(rng.randfn(0, 0.42), rng.randfn(0, 0.42), rng.randfn(0, 0.42))
	var pts: PackedVector3Array = PackedVector3Array([b])
	var p: Vector3 = b
	for i: int in 4:
		p += d * l * 0.25
		if p.length() > 1.0:
			p = p.normalized() * rng.randf_range(0.96, 1.01)
		pts.append(p)
		d = (d + bend - p * 0.22 * p.length()).normalized()
	_twig(st, pts, r0, r0 * 0.45, col)
	return p

func _twig(st: SurfaceTool, pts: PackedVector3Array, r0: float, r1: float, col: Color) -> void:
	var c: Color = Color(clampf(col.r, 0, 1), clampf(col.g, 0, 1), clampf(col.b, 0, 1))
	var was: Array[Vector3] = []
	var wn: Array[Vector3] = []
	for i: int in pts.size():
		var d: Vector3 = (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		var u: Vector3 = d.cross(Vector3(0.31, 0.89, 0.33)).normalized()
		var v: Vector3 = u.cross(d)
		var r: float = lerpf(r0, r1, float(i) / (pts.size() - 1))
		var now: Array[Vector3] = []
		var nn: Array[Vector3] = []
		for s: int in 3:
			var n: Vector3 = u * cos(TAU * s / 3.0) + v * sin(TAU * s / 3.0)
			now.append(pts[i] + n * r)
			nn.append(n)
		if i > 0:
			for s: int in 3:
				var t: int = (s + 1) % 3
				for q: Array in [[was[s], wn[s]], [now[t], nn[t]], [now[s], nn[s]], [was[s], wn[s]], [was[t], wn[t]], [now[t], nn[t]]]:
					st.set_color(c)
					st.set_normal(q[1])
					st.add_vertex(q[0])
		was = now
		wn = nn

func state() -> Array:
	return all.map(func(d: Dictionary) -> Array: return [d.p, d.r])

func restore(a: Array) -> void:
	for i: int in mini(a.size(), all.size()):
		all[i].p = a[i][0]
		all[i].r = a[i][1]
		all[i].v = Vector3.ZERO
		_show(all[i])
