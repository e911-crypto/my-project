class_name RoadMesh
extends RefCounted
## Сетки полотна дорог, площадок и сопряжений с настоящими неровностями (RoadRough): ряд через 1 м на щебне и 0,5 м на асфальте, вершины общие,
## ленты считаются в четыре потока. Подъём полотна над рельефом — тот же, что в Roads.lift_at: колесо стоит ровно на видимом покрытии.

const RUT_FADE: float = 9.0      # колея сходит на нет у сопряжения, м

## Подъём с неровностями: у самой кромки неровности гаснут — край уходит под грунт ровно
static func up(x: float, z: float, lift: float) -> float:
	return lift + RoadRough.h(x, z) * smoothstep(0.0, 0.05, lift) if lift > 0.0 else lift

static func nrm(T: Terrain, x: float, z: float) -> Vector3:
	var g: Vector2 = RoadRough.grad(x, z)
	return Vector3(T.height_at(x - 1.0, z) - T.height_at(x + 1.0, z) - 2.0 * g.x, 2.0, T.height_at(x, z - 1.0) - T.height_at(x, z + 1.0) - 2.0 * g.y).normalized()

static func mesh(v: PackedVector3Array, n: PackedVector3Array, c: PackedColorArray, uv: PackedVector2Array, ix: PackedInt32Array) -> ArrayMesh:
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = v
	A[Mesh.ARRAY_NORMAL] = n
	A[Mesh.ARRAY_COLOR] = c
	A[Mesh.ARRAY_TEX_UV] = uv
	A[Mesh.ARRAY_INDEX] = ix
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	return m

## Сетка nr × nc: порядок обхода — лицом вверх, как у прежних лент
static func grid(nr: int, nc: int) -> PackedInt32Array:
	var ix: PackedInt32Array = PackedInt32Array()
	ix.resize((nr - 1) * (nc - 1) * 6)
	var w: int = 0
	for i: int in nr - 1:
		for j: int in nc - 1:
			var a: int = i * nc + j
			ix[w] = a
			ix[w + 1] = a + nc
			ix[w + 2] = a + nc + 1
			ix[w + 3] = a
			ix[w + 4] = a + nc + 1
			ix[w + 5] = a + 1
			w += 6
	return ix

## Ленты всех рёбер: массивы считаются потоками, сетки создаёт главный
static func strips(R: Roads, T: Terrain, trim: Dictionary) -> Array:
	var out: Array = []
	out.resize(R.edges.size())
	var lock: Mutex = Mutex.new()
	var job: Callable = func(i: int) -> void:
		var q: Array = _strip(R, T, R.edges[i], trim)
		lock.lock()
		out[i] = q
		lock.unlock()
	var id: int = WorkerThreadPool.add_group_task(job, R.edges.size(), -1, true, "ленты дорог")
	WorkerThreadPool.wait_for_group_task_completion(id)
	var res: Array = []
	for q: Array in out:
		res.append(mesh(q[0], q[1], q[2], q[3], q[4]))
	return res

static func _strip(R: Roads, T: Terrain, e: Dictionary, trim: Dictionary) -> Array:
	var s0: float = trim[str(e.id) + "a"]
	var s1: float = float(e.len) - float(trim[str(e.id) + "b"])
	var pav: bool = TownGround.paved(e)
	var hw: float = float(e.w) / 2.0
	var n: int = maxi(1, ceili((s1 - s0) / (0.5 if pav else 1.0)))
	var offs: PackedFloat32Array = RoadSide.offsets(hw)
	var nc: int = offs.size()
	var v: PackedVector3Array = PackedVector3Array()
	var nn: PackedVector3Array = PackedVector3Array()
	var cc: PackedColorArray = PackedColorArray()
	var uv: PackedVector2Array = PackedVector2Array()
	v.resize((n + 1) * nc)
	nn.resize((n + 1) * nc)
	cc.resize((n + 1) * nc)
	uv.resize((n + 1) * nc)
	var w: int = 0
	for i: int in n + 1:
		var s: float = lerpf(s0, s1, float(i) / n)
		var pd: Array = R._at(e, s)
		var d: Vector2 = pd[1]
		var rut: float = 0.0 if pav else clampf(minf(s - s0, s1 - s) / RUT_FADE, 0.0, 1.0)      # асфальт — без колей
		for c: int in nc:
			var o: float = offs[c]
			var x: float = pd[0].x - d.y * o
			var z: float = pd[0].z + d.x * o
			v[w] = Vector3(x, T.height_at(x, z) + up(x, z, RoadSide.lift(absf(o), hw, rut)), z)
			nn[w] = RoadSide.tilt(nrm(T, x, z), d, o, hw, rut)
			cc[w] = Color(clampf((hw - absf(o)) / Roads.EDGE_W, 0.0, 1.0), rut, hw / 32.0)
			uv[w] = Vector2(o, s)
			w += 1
	return [v, nn, cc, uv, grid(n + 1, nc)]

## Площадка: ровный шаг step внутри, кромка с плавным сходом по периметру
static func pad(T: Terrain, x0: float, z0: float, x1: float, z1: float, step: float) -> ArrayMesh:
	var xs: PackedFloat32Array = _axis(x0, x1, step)
	var zs: PackedFloat32Array = _axis(z0, z1, step)
	var v: PackedVector3Array = PackedVector3Array()
	var nn: PackedVector3Array = PackedVector3Array()
	var cc: PackedColorArray = PackedColorArray()
	var uv: PackedVector2Array = PackedVector2Array()
	for i: int in xs.size():      # ряды вдоль x, столбцы вдоль z: обход треугольников — лицом вверх
		for j: int in zs.size():
			var edge: float = 0.0 if i == 0 or j == 0 or i == xs.size() - 1 or j == zs.size() - 1 else 1.0
			v.append(Vector3(xs[i], T.height_at(xs[i], zs[j]) + up(xs[i], zs[j], Roads.LIFT_PAD if edge > 0.5 else RoadSide.BURY), zs[j]))
			nn.append(nrm(T, xs[i], zs[j]))
			cc.append(Color(edge, 0.0, 0.0))
			uv.append(Vector2(0.5, 0.0))
	return mesh(v, nn, cc, uv, grid(xs.size(), zs.size()))

static func _axis(a: float, b: float, step: float) -> PackedFloat32Array:
	var o: PackedFloat32Array = PackedFloat32Array([a])
	var L: float = b - a - 2.0 * Roads.EDGE_W
	var n: int = maxi(1, roundi(L / step))
	for i: int in n + 1:
		o.append(a + Roads.EDGE_W + L * i / n)
	o.append(b)
	return o
