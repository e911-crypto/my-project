class_name PitWork
extends Node
## Рабочие задания техники, у которой раньше не было своего дела: погрузчик кормит рудой приёмный бункер дробилки, второй бульдозер
## подгребает осыпь к рудному штабелю, грейдеры по очереди планируют технологические дороги, буровые станки обуривают блок на борту
## карьера, ПРМ, УАЗы и пикапы ездят по своим маршрутам. Самосвалы, экскаваторы, бульдозер отвала и автобусы работают по прежним циклам.
## Правило для всех: неисправность, ТО, буксировка прицепа и массовый взрыв важнее — задание прерывается и потом продолжается.

static var me: PitWork = null

var fed_t: float = 0.0            # руды подано погрузчиком в бункер, т
var buckets: int = 0
var ridges: int = 0               # проходов бульдозера у рудного штабеля
var holes: int = 0                # скважин пробурено на борту
var trips: Dictionary = {}        # борт → число законченных объездов

## Объезды: борт → [пауза между выездами, мин; остановки [узел, смещение от узла, минут стоянки, что делает]]
const ROUNDS: Dictionary = {
	"ПРМ": [70.0, [["B36_E", Vector3(14, 0, 14), 25.0, "смазка и осмотр ЭКС-2"], ["EX1_Q", Vector3(16, 0, 14), 25.0, "смазка и осмотр ЭКС-1"]]],
	"УАЗ-1": [40.0, [["FUEL", Vector3(-6, 0, -13), 6.0, "отбор проб топлива"], ["ROM", Vector3(16, 0, 12), 10.0, "запчасти на дробильный комплекс"]]],
	"УАЗ-2": [55.0, [["PIT_S", Vector3(10, 0, 12), 8.0, "осмотр южного борта"], ["PIT_TOP", Vector3(14, 0, 12), 8.0, "осмотр съезда"]]],
	"С-1": [90.0, [["PIT_TOP", Vector3(18, 0, 14), 12.0, "руководитель проекта осматривает карьер"], ["ROM", Vector3(20, 0, 14), 8.0, "рудный склад"]]],
	"С-2": [75.0, [["RMB_YARD", Vector3(10, 0, 9), 15.0, "главный механик на РМУ"], ["PARK", Vector3(-22, 0, -4), 10.0, "линия готовности"]]],
}

func setup() -> void:
	me = self
	for no: String in ROUNDS:
		_rounds(no)
	for v: Variant in G.world.vehicles:
		if not v is AuxVehicle:
			continue
		var a: AuxVehicle = v
		if a is DrillRig:
			_drill_loop(a as DrillRig)
		elif a.kind == "loader":
			_loader_loop(a)
		elif a.kind == "dozer" and a != G.world.dump_dozer:
			_dozer_loop(a)

func _wait(sec: float) -> void:
	await get_tree().create_timer(sec, false).timeout

func _aux(no: String) -> AuxVehicle:
	return G.world.field._aux(no)

static func _held(a: AuxVehicle) -> bool:
	return a.fault != null or a.service or a.at_service or a.trailer != null

# ================= объезды служебных машин =================
func _rounds(no: String) -> void:
	var a: AuxVehicle = _aux(no)
	if a == null:
		return
	var fs: FieldService = G.world.field
	var plan: Array = ROUNDS[no]
	await _wait(randf_range(60.0, 420.0))
	while is_instance_valid(a):
		if _held(a) or fs.busy.get(no, false) or a.moving:
			await _wait(60.0)
			continue
		fs.busy[no] = true
		for st: Array in plan[1]:
			if _held(a) or _blast_near(G.world.roads.nodes[st[0]].pos):
				break
			var p: Vector3 = _stop_at(st)
			if p == Vector3.INF:                       # ровного места нет — остановка пропускается, на откос машина не встаёт
				continue
			a.status_text = "Едет: " + str(st[3])
			await a.drive_to(st[0], [G.world._gy(p)], 9.0 if a.kind != "ural_prm" else 7.0)
			a.status_text = "На месте: " + str(st[3])
			await _wait(float(st[2]) * 60.0)
		await fs._home(a)
		trips[no] = int(trips.get(no, 0)) + 1
		fs.busy[no] = false
		await _wait(float(plan[0]) * 60.0 * randf_range(0.8, 1.2))

## Место остановки: у экскаватора — по рабочей площадке забоя, в прочих местах — ближайшее ровное к заданному
static func _stop_at(st: Array) -> Vector3:
	for id: String in G.world.mining.faces:
		if G.world.mining.faces[id].queue_node == st[0]:
			return ServiceSpot.at_face(G.world.mining.faces[id])
	var n: Vector3 = G.world.roads.nodes[st[0]].pos
	return ServiceSpot.near(n + (st[1] as Vector3), n)

static func _blast_near(p: Vector3) -> bool:
	var b: BlastService = G.world.blasting
	if b == null or not b.active.has("center"):
		return false
	return p.distance_to(b.active.center) < BlastService.R_DANGER + 40.0

# ================= погрузчик у приёмного бункера =================
const BUCKET_T: float = 5.4                       # ковш 3 м³ × 1,8 т/м³
const TIP_X: float = 208.45                       # середина погрузчика при разгрузке: колёса у отбойных блоков, кромка ковша над бункером
var _load: MeshInstance3D = null
var _pour: Pour = null
var _boom: float = 7.0
var _buck: float = 42.0

func _loader_loop(a: AuxVehicle) -> void:
	_bucket_load(a)
	await _wait(45.0)
	while is_instance_valid(a):
		if _held(a):
			_load.visible = false
			await _tool(a, 7.0, 42.0, 3.0)
			await _wait(60.0)
			continue
		if a.global_position.distance_to(Vector3(CrusherPlant.HOP.x, 0.0, CrusherPlant.HOP.z)) > 70.0:
			a.status = "moving"
			a.status_text = "Едет к рудному штабелю"
			await a.drive_to("ROM", _path_in(), 6.0)
			continue
		if G.world.mining.rom_t < 900.0:
			a.status = "idle"
			a.status_text = "Ждёт руду: штабель выработан"
			await _wait(300.0)
			continue
		await _feed(a)

## От узла склада западнее стенки, мимо торца штабеля и бункера на площадку к северу от штабеля
static func _path_in() -> Array:
	return [Vector3(224, 0, -158), Vector3(213, 0, -166), Vector3(211.5, 0, -184), Vector3(212, 0, -206), Vector3(212, 0, -226), Vector3(215, 0, -235), Vector3(223, 0, -238)]

## Цикл «V»: набор с северной стороны штабеля, назад с поворотом, к бункеру, разгрузка, назад к штабелю. Все манёвры — дуги с заданным
## курсом в конце (радиус не меньше 7 м — проверено расчётом); курс 0 — на штабель (юг), −90° — на бункер (запад)
func _feed(a: AuxVehicle) -> void:
	a.status = "work"
	a.status_text = "Подходит к штабелю"
	var x: float = 232.6 - float(buckets % 4) * 2.2
	var toe: float = _toe(x)
	var z: float = CrusherPlant.HOP.z
	await _arc(a, Vector3(x, 0, toe - 8.0), 0.0, false, 2.6)
	a.status_text = "Набирает руду из штабеля"
	await _tool(a, 0.5, 0.0, 1.6)
	await _arc(a, Vector3(x, 0, toe - 3.2), 0.0, false, 1.6)
	_crowd(a)
	await _arc(a, Vector3(x, 0, toe - 2.0), 0.0, false, 0.7)
	_load.visible = true
	G.world.fx.dust(a.global_position + a.fwd() * 4.2 + Vector3.UP * 0.8, 8, 1.6)
	await _tool(a, 16.0, 44.0, 2.2)
	G.world.mining.set_rom(maxf(0.0, G.world.mining.rom_t - BUCKET_T))
	a.status_text = "Везёт руду в приёмный бункер"
	await _arc(a, Vector3(x + 5.5, 0, toe - 14.5), -PI * 0.25, true, 2.4)
	await _arc(a, Vector3(212.8, 0, z), -PI * 0.5, false, 2.8)
	await _tool(a, 83.0, 40.0, 4.0)
	await _arc(a, Vector3(TIP_X, 0, z), -PI * 0.5, false, 0.9)
	a.status_text = "Разгружает ковш в бункер"
	_pour.start(a)
	_drop_load()
	await _tool(a, 83.0, -38.0, 2.4)
	await _wait(1.2)
	await _tool(a, 83.0, 10.0, 1.4)
	buckets += 1
	fed_t += BUCKET_T
	a.status_text = "Возвращается к штабелю"
	await _arc(a, Vector3(212.8, 0, z), -PI * 0.5, true, 1.2)
	_tool(a, 7.0, 30.0, 4.0)
	await _arc(a, Vector3(232.6 - float(buckets % 4) * 2.2, 0, toe - 15.0), 0.0, true, 2.2)

## Плавная дуга (кубическая кривая) от нынешнего места и курса до точки с заданным курсом; back — задним ходом
func _arc(a: AuxVehicle, to: Vector3, yaw_to: float, back: bool, vmax: float) -> void:
	a.moving = false
	a.parked = false
	var sg: float = -1.0 if back else 1.0
	var f: Vector3 = a.fwd()
	var y0: float = atan2(f.x, f.z)
	var p0: Vector2 = Vector2(a.global_position.x, a.global_position.z)
	var p1: Vector2 = Vector2(to.x, to.z)
	var d: float = p0.distance_to(p1)
	if d < 0.15:
		return
	var m0: Vector2 = Vector2(sin(y0), cos(y0)) * sg * d
	var m1: Vector2 = Vector2(sin(yaw_to), cos(yaw_to)) * sg * d
	var n: int = maxi(8, int(d * 5.0))
	var pts: PackedVector2Array = PackedVector2Array()
	var way: PackedFloat32Array = PackedFloat32Array([0.0])
	for i: int in n + 1:
		var t: float = float(i) / n
		pts.append(p0 * (2.0 * t * t * t - 3.0 * t * t + 1.0) + m0 * (t * t * t - 2.0 * t * t + t) + p1 * (3.0 * t * t - 2.0 * t * t * t) + m1 * (t * t * t - t * t))
		if i > 0:
			way.append(way[i - 1] + pts[i].distance_to(pts[i - 1]))
	var L: float = way[n]
	var s: float = 0.0
	var v: float = 0.0
	var k: int = 1
	var idle: float = 0.0
	var last: float = y0
	while is_instance_valid(a) and s < L - 0.02:
		await get_tree().physics_frame
		var dt: float = a._dz_dt()
		var h: Vector2 = Vector2(sin(last), cos(last)) * sg
		var want: float = minf(vmax, sqrt(1.6 * (L - s)) + 0.04)
		if a._gap_ahead(h) < 4.0:
			want = 0.0
		v = move_toward(v, want, dt * (1.0 if want > v else 2.0))
		idle = idle + dt if v < 0.02 else 0.0
		if idle > 240.0:
			break
		s = minf(L, s + v * dt)
		while k < n and way[k] < s:
			k += 1
		var u: float = clampf((s - way[k - 1]) / maxf(0.0001, way[k] - way[k - 1]), 0.0, 1.0)
		var q: Vector2 = pts[k - 1].lerp(pts[k], u)
		var e0: Vector2 = (pts[k] - pts[k - 1]).normalized()
		var e1: Vector2 = (pts[mini(k + 1, n)] - pts[mini(k, n - 1)]).normalized()
		var e: Vector2 = e0.lerp(e1, u).normalized() * sg
		var yaw: float = atan2(e.x, e.y)
		var turn: float = wrapf(yaw - last, -PI, PI)
		if v * dt > 0.0005:
			a._steer = move_toward(a._steer, clampf(atan(turn / (v * dt) * a.wheelbase) * sg, -0.6, 0.6), dt * 1.2)
		a.v_cur = v
		last = yaw
		a._pose(Vector3(q.x, a.global_position.y, q.y), yaw)
	a.v_cur = 0.0

## Подошва штабеля по линии x с севера, м по z
func _toe(x: float) -> float:
	var fn: Callable = G.world.mining.rom_fn
	if not fn.is_valid():
		return -210.0
	var z: float = -236.0
	while z < -176.0 and float(fn.call(x, z)) < 0.35:
		z += 0.5
	return z

func _crowd(a: AuxVehicle) -> void:
	await _wait(0.4)
	_tool(a, 5.0, 38.0, 1.8)

## Стрела и ковш: плавно к заданным углам
var _tw: Tween = null
func _tool(a: AuxVehicle, boom: float, buck: float, sec: float) -> void:
	if _tw != null and _tw.is_running():
		_tw.kill()
	_tw = create_tween().set_parallel(true)
	_tw.tween_property(self, "_boom", boom, sec).set_trans(Tween.TRANS_SINE)
	_tw.tween_property(self, "_buck", buck, sec).set_trans(Tween.TRANS_SINE)
	var end: float = sec + 0.02
	var t: float = 0.0
	while t < end and is_instance_valid(a):
		await get_tree().physics_frame
		t += a._dz_dt()
		Zl50.pose(a, _boom, _buck)

## Руда в ковше: шапка над плоскостью зева и камни (оси ковша: зев смотрит вперёд и вверх)
func _bucket_load(a: AuxVehicle) -> void:
	var nz: FastNoiseLite = FastNoiseLite.new()
	nz.seed = 31
	nz.frequency = 1.3
	var lip: Vector2 = Vector2(1.00, -0.18)
	var top: Vector2 = Vector2(0.50, 0.80)
	var n: Vector2 = Vector2(0.89, 0.455)
	var nu: int = 12
	var nv: int = 22
	var rows: Array = []
	for i: int in nu + 1:
		var u: float = float(i) / nu
		var row: PackedVector3Array = PackedVector3Array()
		for j: int in nv + 1:
			var w: float = float(j) / nv
			var x: float = lerpf(-1.42, 1.42, w)
			var d: float = (1.0 - pow(absf(2.0 * u - 1.0), 3.0)) * (1.0 - pow(absf(2.0 * w - 1.0), 4.0))
			var q: Vector2 = lip.lerp(top, u) + n * (-0.10 + 0.42 * d + nz.get_noise_2d(x * 2.0, u * 3.0) * 0.14 * minf(d * 3.0, 1.0))
			row.append(Vector3(x, q.y, q.x))
		rows.append(row)
	var t: SurfaceTool = SurfaceTool.new()
	t.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in nu:
		for j: int in nv:
			for q: Vector3 in [rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j], rows[i + 1][j + 1], rows[i][j + 1]]:
				t.set_smooth_group(0)
				t.add_vertex(q)
	t.index()
	t.generate_normals()
	_load = MeshInstance3D.new()
	_load.name = "OreLoad"
	_load.mesh = t.commit()
	_load.material_override = RockMat.heap("ore")
	_load.visible = false
	(a.parts["bucket"] as Node3D).add_child(_load)
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 9
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = RockShapes.hull(5)
	mm.instance_count = 46
	for i: int in 46:
		var at: Vector3 = rows[r.randi_range(1, nu - 1)][r.randi_range(1, nv - 1)]
		var size: float = r.randf_range(0.07, 0.20) * (1.0 if i % 6 != 0 else 1.7)
		mm.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(r.randf() * TAU, r.randf() * TAU, 0.0)).scaled(Vector3.ONE * size), at))
	var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = RockMat.stone("ore")
	_load.add_child(mi)
	_pour = Pour.new()
	add_child(_pour)

func _drop_load() -> void:
	await _wait(1.3)
	_load.visible = false
	G.world.fx.dust(Vector3(CrusherPlant.HOP.x + 1.5, G.world.terrain.height_at(CrusherPlant.HOP.x, CrusherPlant.HOP.z) + 3.4, CrusherPlant.HOP.z), 10, 1.8)

## Руда, летящая из ковша в бункер
class Pour extends MultiMeshInstance3D:
	const N: int = 70
	var t: float = -1.0
	var src: AuxVehicle = null
	var from: PackedVector3Array = PackedVector3Array()
	var vel: PackedVector3Array = PackedVector3Array()
	var t0: PackedFloat32Array = PackedFloat32Array()
	var size: PackedFloat32Array = PackedFloat32Array()
	var axis: PackedVector3Array = PackedVector3Array()
	func _ready() -> void:
		top_level = true
		multimesh = MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = RockShapes.hull(7)
		multimesh.instance_count = N
		material_override = RockMat.stone("ore")
		visible = false
		set_process(false)
	func start(a: AuxVehicle) -> void:
		src = a
		t = 0.0
		from.resize(N)
		vel.resize(N)
		t0.resize(N)
		size.resize(N)
		axis.resize(N)
		for i: int in N:
			t0[i] = 0.7 + randf() * 1.3
			size[i] = randf_range(0.06, 0.18) * (1.0 if i % 6 != 0 else 1.8)
			axis[i] = Vector3(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0), 0.3).normalized()
			from[i] = Vector3.INF
		visible = true
		set_process(true)
	func _process(dt: float) -> void:
		t += dt
		var live: bool = false
		var nul: Transform3D = Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -500, 0))
		for i: int in N:
			var q: float = t - t0[i]
			if q < 0.0:
				live = true
				multimesh.set_instance_transform(i, nul)
				continue
			if from[i] == Vector3.INF:
				from[i] = (src.parts["bucket"] as Node3D).global_transform * Vector3(randf_range(-1.25, 1.25), randf_range(-0.15, 0.25), randf_range(0.85, 1.05))
				vel[i] = src.fwd() * randf_range(0.5, 1.3) + Vector3.DOWN * 0.4
			var p: Vector3 = from[i] + vel[i] * q + Vector3(0.0, -4.905 * q * q, 0.0)
			if q > 0.75:
				multimesh.set_instance_transform(i, nul)
				continue
			live = true
			multimesh.set_instance_transform(i, Transform3D(Basis(axis[i], q * 5.0).scaled(Vector3.ONE * size[i]), p))
		if not live:
			visible = false
			set_process(false)

# ================= второй бульдозер: планировка забоев (FaceDozer) и подгребание рудного штабеля =================
func _dozer_loop(a: AuxVehicle) -> void:
	await _wait(20.0)
	while is_instance_valid(a):
		for id: String in ["EX1", "EX2"]:
			if _held(a):
				await _wait(60.0)
				continue
			await FaceDozer.round_of(a, G.world.mining.faces[id])
			await _wait(5.0)
		await _ridge(a)

## Шесть проходов у рудного штабеля
func _ridge(a: AuxVehicle) -> void:
	if _held(a):
		await _wait(60.0)
		return
	a.status = "moving"
	a.status_text = "Едет на рудный склад"
	if a.global_position.distance_to(Vector3(258, 0, -222)) > 60.0:
		await a.drive_to("ROM", [Vector3(290, 0, -160), Vector3(296, 0, -186), Vector3(288, 0, -214), Vector3(266, 0, -228)], 2.8)
	if a.global_position.distance_to(Vector3(258, 0, -222)) > 60.0:
		await _wait(30.0)
		return
	a.status = "work"
	a.status_text = "Подгребает осыпь к рудному штабелю"
	var w: BladeWork = BladeWork.of(a)
	var x: float = 250.0
	var toe: float = _toe(x)
	for i: int in 6:
		x = 250.0 + i * 3.4
		toe = _toe(x)
		var sp: SpillWorld = SpillWorld.get_me()
		if sp != null and sp.thick(x, toe - 4.0) < 0.05:           # руда осыпалась со штабеля на площадку
			sp.pour(Vector3(x, 0, toe - 4.0), 2600.0, 1.9)
			G.world.mining.set_rom(maxf(0.0, G.world.mining.rom_t - 2.6))
		await w.go([Vector3(x, 0, toe - 17.0)], 1.7, false, a.fwd().z > 0.3)
		await w.go([Vector3(x, 0, toe - 4.6)], 1.0, true)
		G.world.mining.set_rom(G.world.mining.rom_t + 2.6)
		ridges += 1
	await w.go([Vector3(x, 0, toe - 17.0)], 1.7, false, true)

# ================= автогрейдеры: плановая планировка дорог =================
const ROAD_PLAN: Dictionary = {
	"121": [["PIT_TOP", "DUMP_J"], ["DUMP_J", "DUMP_IN"]],
	"128": [["HJ", "J_F"], ["HJ", "ORE_J"], ["ORE_J", "ROM"]],
}
static var _claim: Dictionary = {}               # борт → ребро, на котором сейчас работает
static var _step: Dictionary = {}

static func road_free(a: AuxVehicle, e: Dictionary) -> bool:
	for no: String in _claim:
		if no != a.number and _claim[no] == e.id:
			return false
	return true

static func claim(a: AuxVehicle, e: Dictionary) -> void:
	_claim[a.number] = e.id

static func release(a: AuxVehicle) -> void:
	_claim.erase(a.number)

## Очередной участок плановой планировки: 60 м по правой стороне; участки идут подряд, в конце дороги — обратной стороной
static func next_section(a: AuxVehicle) -> Dictionary:
	if not ROAD_PLAN.has(a.number):
		return {}
	var R: Roads = G.world.roads
	var list: Array = []
	for pair: Array in ROAD_PLAN[a.number]:
		var hit: Dictionary = R.edge_between(pair[0], pair[1])
		if hit.is_empty():
			continue
		var e: Dictionary = hit.e
		if not R._cums.has(e.id):
			R._cum(e)
		var n: int = maxi(1, int((float(e.len) - 60.0) / 90.0))
		for side: int in [1, 0]:
			for k: int in n:
				list.append([e, side, 30.0 + 90.0 * k if side == 1 else float(e.len) - 90.0 - 90.0 * k])
	if list.is_empty():
		return {}
	var i: int = int(_step.get(a.number, 0))
	_step[a.number] = i + 1
	var q: Array = list[i % list.size()]
	var ax: Array = []
	for k: int in 13:
		ax.append(R._at(q[0], clampf(float(q[2]) + k * 5.0, 2.0, float(q[0].len) - 2.0))[0])
	if q[1] == 0:
		ax.reverse()
	return {"e": q[0], "node": q[0].a if q[1] == 1 else q[0].b, "axis": ax, "hw": float(q[0].w) * 0.5, "kg": 0.0, "plan": true}

# ================= буровые станки: обуривание блока на борту =================
## Блок на поверхности у восточного борта, 7 × 7 м; у каждого станка свои ряды. Массовый взрыв в забое важнее: станок складывает мачту и уходит
const DRILL_AT: Vector3 = Vector3(-6.0, 0.0, -78.0)
func _drill_loop(d: DrillRig) -> void:
	var lane: int = 0 if d.number.ends_with("1") else 1
	var n: int = 0
	await _wait(40.0 + lane * 90.0)
	while is_instance_valid(d):
		if _held(d) or d.get_meta("called", false):
			d.set_meta("own_work", false)
			await _wait(60.0)
			continue
		d.set_meta("own_work", true)
		d.status = "work"
		var up: bool = d.mast.rotation.x > -0.1
		var row: int = n % 6
		var col: int = int(n / 6.0) % 3
		var k: int = row if col % 2 == 0 else 5 - row
		var p: Vector3 = DRILL_AT + Vector3(float(k) * 7.0, 0.0, float(lane * 3 + col) * 7.0)
		d.status_text = "Переезд на скважину" if up else "Переезд на блок (восточный борт)"
		if d.global_position.distance_to(p) > 40.0:
			await d.follow([d.global_position + d.fwd() * 6.0, p + Vector3(14.0, 0, -10.0 if lane == 0 else 10.0), p], false, 0.9)
		else:
			await d.follow([p], false, 0.5)
		if d.get_meta("called", false):
			await _give_up(d)
			continue
		if not up:
			await d.set_up()
		await d.drill_hole()
		n += 1
		holes += 1
		if d.get_meta("called", false) or _held(d):
			await _give_up(d)

func _give_up(d: DrillRig) -> void:
	d.status_text = "Складывание мачты"
	await d.stow()
	d.set_meta("own_work", false)

## Для службы БВР: станок нужен на блоке забоя — дождаться, пока он закончит скважину и сложит мачту
static func call_rig(d: DrillRig) -> void:
	d.set_meta("called", true)
	while d.get_meta("own_work", false):
		await d.get_tree().create_timer(5.0, false).timeout

static func free_rig(d: DrillRig) -> void:
	d.set_meta("called", false)

func render() -> String:
	var t: String = "\n[b][color=#f4b400]Вспомогательные работы[/color][/b]\n"
	t += "Погрузчик: %d ковшей, %d т в бункер\nБульдозер у штабеля: %d проходов\nБуровые станки: %d скважин на восточном борту\n" % [buckets, int(fed_t), ridges, holes]
	for no: String in ROUNDS:
		t += "%s: %d объездов\n" % [no, int(trips.get(no, 0))]
	return t
