class_name Alley
extends Node3D
## Аллея городка: мощёная дорожка 7,2 м от стоянки служебных машин до жилых корпусов, круглая площадь с фонтаном, лавки в карманах,
## перголы, фонари, изгородь, ряды деревьев, цветники; к югу от неё — супермаркет и центр отдыха и спорта.
## Покрытия входят в общий план TownGround (ground), предметы — в TownProps (props), посадки — в TownGreen (green).

const Z: float = 196.0                       # ось аллеи
const Z_N: float = 192.4                     # северная и южная кромки мощения
const Z_S: float = 199.6
const X0: float = 108.0
const X1: float = 244.8
const HUB: Vector2 = Vector2(200.0, 196.0)   # площадь с фонтаном
const HUB_R: float = 9.5
const BED_R: Vector2 = Vector2(6.75, 8.75)   # цветники на площади: внутренний и внешний радиус
const BED_A: float = 0.52                    # половина угла цветника
const MARKET: Vector3 = Vector3(222.0, 0.0, 214.0)
const SPORT: Vector3 = Vector3(152.0, 0.0, 222.0)
const BENCH_N: Array[float] = [117.0, 130.0, 144.0, 157.0, 179.0, 217.0, 229.5]
const BENCH_S: Array[float] = [114.0, 126.5, 139.5, 164.5, 188.0, 212.4, 230.6]
const PERG_N: Array[float] = [168.0]
const PERG_S: Array[float] = [176.5]
const LAMP_N: Array[float] = [110.2, 123.5, 137.0, 150.5, 162.6, 173.6, 185.5, 212.0, 223.4, 241.0]
const LAMP_S: Array[float] = [120.2, 133.0, 144.3, 159.8, 170.2, 183.0, 215.2, 228.6, 240.4]

# ---------- покрытия ----------
## Фигуры по убыванию приоритета; вызывается из TownGround.plan() сразу после домов.
static func ground() -> void:
	TownGround._add(TownGround.HOUSE, TownGround.rect(MARKET.x - 10.0, MARKET.z - 7.0, MARKET.x + 10.0, MARKET.z + 7.0))
	TownGround._add(TownGround.HOUSE, TownGround.rect(SPORT.x - 30.0, SPORT.z - 15.0, SPORT.x + 30.0, SPORT.z + 15.0))
	# площадь: середина под фонтаном, цветники, круг брусчатки
	TownGround._add(TownGround.PAVE, TownGround.disc(HUB.x, HUB.y, 4.9, 56))
	for i: int in 4:
		TownGround._add(TownGround.LAWN, bed(i))
	TownGround._add(TownGround.BRICK, TownGround.disc(HUB.x, HUB.y, HUB_R, 72))
	# полотно аллеи: по краям — полосы контрастной брусчатки
	TownGround._add(TownGround.BRICK, TownGround.rect(X0, Z_N, X1 - 1.6, Z_N + 0.6))
	TownGround._add(TownGround.BRICK, TownGround.rect(X0, Z_S - 0.6, X1 - 1.6, Z_S))
	TownGround._add(TownGround.PAVE, TownGround.rect(X0, Z_N, X1, Z_S))
	# карманы под лавки и перголы
	for x: float in BENCH_N:
		TownGround._add(TownGround.TILE, TownGround.rect(x - 1.55, Z_N - 1.7, x + 1.55, Z_N + 0.02))
	for x: float in BENCH_S:
		TownGround._add(TownGround.TILE, TownGround.rect(x - 1.55, Z_S - 0.02, x + 1.55, Z_S + 1.7))
	for x: float in PERG_N:
		TownGround._add(TownGround.TILE, TownGround.rect(x - 2.7, Z_N - 3.0, x + 2.7, Z_N + 0.02))
	for x: float in PERG_S:
		TownGround._add(TownGround.TILE, TownGround.rect(x - 2.7, Z_S - 0.02, x + 2.7, Z_S + 3.0))
	# подходы: центр спорта, супермаркет, курительный дворик у АБК, стоянка служебных машин
	TownGround._add(TownGround.PAVE, TownGround.rect(145.6, Z_S - 0.02, 158.4, 207.0))
	TownGround._add(TownGround.PAVE, TownGround.rect(216.6, Z_S - 0.02, 227.4, 207.0))
	TownGround._way(TownGround.TILE, [Vector2(190.7, 178.4), Vector2(191.2, 182.6), Vector2(193.6, 186.6), Vector2(196.4, 189.0)], 2.2)
	TownGround._way(TownGround.TILE, [Vector2(109.8, 192.6), Vector2(108.9, 184.0), Vector2(107.0, 173.0), Vector2(106.4, 162.0)], 2.4)
	# разгрузка супермаркета: заезд из хоздвора столовой через аллею
	TownGround._add(TownGround.ASPH, TownGround.rect(233.4, 182.2, 238.8, Z_N + 0.02))
	TownGround._add(TownGround.ASPH, TownGround.rect(233.4, Z_S - 0.02, 238.8, 229.4, 1.2))
	TownGround._add(TownGround.ASPH, TownGround.rect(211.0, 222.2, 234.8, 229.4, 1.2))
	# отмостка
	TownGround._add(TownGround.TILE, TownGround.rect(MARKET.x - 11.0, MARKET.z - 8.0, MARKET.x + 11.4, MARKET.z + 8.3))
	TownGround._add(TownGround.TILE, TownGround.rect(SPORT.x - 31.0, SPORT.z - 16.0, SPORT.x + 31.0, SPORT.z + 16.0))
	# газоны вокруг
	TownGround._add(TownGround.LAWN, TownGround.rect(102.0, 184.5, 240.6, 246.6, 2.0))
	TownGround._add(TownGround.LAWN, TownGround.rect(102.0, 165.9, 149.1, 184.6))

## Контур цветника на площади: сектор кольца между осями
static func bed(i: int) -> PackedVector2Array:
	var mid: float = PI / 4.0 + i * PI / 2.0
	var out: PackedVector2Array = PackedVector2Array()
	for q: int in 13:
		var a: float = mid - BED_A + 2.0 * BED_A * q / 12.0
		out.append(HUB + Vector2(cos(a), sin(a)) * BED_R.y)
	for q: int in 13:
		var a: float = mid + (BED_A - 2.0 * BED_A * q / 12.0) * 0.93
		out.append(HUB + Vector2(cos(a), sin(a)) * BED_R.x)
	return out

# ---------- предметы ----------
static func props(tp: TownProps) -> void:
	for x: float in BENCH_N:
		tp.add("bench", x - 0.28, Z_N - 1.05, 0.0, 1.2)
		tp.add("bin", x + 1.12, Z_N - 1.15, x * 3.7, 0.6)
	for x: float in BENCH_S:
		tp.add("bench", x + 0.28, Z_S + 1.05, PI, 1.2)
		tp.add("bin", x - 1.12, Z_S + 1.15, x * 3.7, 0.6)
	for x: float in PERG_N:
		for s: float in [-1.15, 1.15]:
			tp.add("bench", x + s, Z_N - 2.25, 0.0, 1.2)
		tp.spots.append([x, Z_N - 1.5, 3.4])
	for x: float in PERG_S:
		for s: float in [-1.15, 1.15]:
			tp.add("bench", x + s, Z_S + 2.25, PI, 1.2)
		tp.spots.append([x, Z_S + 1.5, 3.4])
	for x: float in LAMP_N:
		tp.lamp(x, Z_N - 0.55, 0.0, true)
	for x: float in LAMP_S:
		tp.lamp(x, Z_S + 0.55, PI, true)
	# площадь: лавки спиной к цветникам, лицом к фонтану
	for i: int in 4:
		var a: float = PI / 4.0 + i * PI / 2.0
		var p: Vector2 = HUB + Vector2(cos(a), sin(a)) * 6.05
		tp.add("bench", p.x, p.y, atan2(-cos(a), -sin(a)), 1.2)
		var b: Vector2 = HUB + Vector2(cos(a + 0.27), sin(a + 0.27)) * 6.15
		tp.add("bin", b.x, b.y, a, 0.6)
	for q: Array in [[206.9, 189.0, PI + 0.75], [193.1, 203.0, -0.75]]:
		tp.lamp(q[0], q[1], q[2], true)
	tp.signpost(191.4, 201.6, [["Спортцентр", _to(191.4, 201.6, SPORT.x + 6.0, 206.0)], ["Супермаркет", _to(191.4, 201.6, MARKET.x, 206.0)], ["АБК", _to(191.4, 201.6, 185.0, 175.0)], ["Городок", PI / 2.0]])

static func _to(x: float, z: float, tx: float, tz: float) -> float:
	return atan2(tx - x, tz - z)

# ---------- посадки ----------
static func green(g: TownGreen) -> void:
	for i: int in 19:
		var x: float = 112.5 + i * 7.0
		g.tree(x, Z_N - 3.9, 0 if i % 4 != 2 else 1, 1.30, 3.2, 0.9)
		g.tree(x + 3.2, Z_S + 3.9, 0 if i % 4 != 1 else 1, 1.30, 3.2, 0.9)
	for i: int in 19:
		g.tree(105.0 + i * 7.2, 242.8, i % 3 % 2, 1.45)
	for z: float in [209.0, 216.5, 224.0, 231.5]:
		g.tree(116.6, z, 0, 1.25)
		g.tree(110.4, z + 3.4, 1, 1.35)
		g.tree(188.6, z, 1, 1.2)
		g.tree(197.0, z + 3.0, 0, 1.3)
		g.tree(205.2, z, 1, 1.2)
	_hedge_row(g, Z_N - 0.5, BENCH_N, PERG_N, LAMP_N, [[108.0, 111.4], [HUB.x - 9.1, HUB.x + 9.1], [233.0, 239.2]])
	_hedge_row(g, Z_S + 0.5, BENCH_S, PERG_S, LAMP_S, [[145.2, 158.8], [HUB.x - 9.1, HUB.x + 9.1], [216.2, 227.8], [233.0, 239.2]])

## Стриженая изгородь вдоль кромки: разрывы у карманов, фонарей, подходов и заезда
static func _hedge_row(g: TownGreen, z: float, benches: Array[float], pergolas: Array[float], lamps: Array[float], gaps: Array) -> void:
	var cut: Array = gaps.duplicate()
	for x: float in benches:
		cut.append([x - 1.95, x + 1.95])
	for x: float in pergolas:
		cut.append([x - 3.1, x + 3.1])
	for x: float in lamps:
		cut.append([x - 0.55, x + 0.55])
	cut.sort_custom(func(a: Array, b: Array) -> bool: return float(a[0]) < float(b[0]))
	var at: float = X0 + 0.4
	for c: Array in cut:
		if float(c[0]) - at > 0.9:
			g.hedge(at, z, float(c[0]), z)
		at = maxf(at, float(c[1]))
	if X1 - 4.0 - at > 0.9:
		g.hedge(at, z, X1 - 4.0, z)

# ---------- фонтан, цветники, перголы, здания ----------
var _terrain: Terrain

func setup(t: Terrain, g: TownGreen) -> void:
	name = "Alley"
	_terrain = t
	var f: Fountain = Fountain.new()
	add_child(f)
	f.position = Vector3(HUB.x, _y(HUB.x, HUB.y), HUB.y)
	f.build()
	for x: float in PERG_N:
		_pergola(x, Z_N - 1.55)
	for x: float in PERG_S:
		_pergola(x, Z_S + 1.55)
	_flowers(g)

## Здания у аллеи: ставятся, если их сцены уже собраны
static func buildings(parent: Node3D) -> void:
	for q: Array in [["res://scripts/world/market.gd", MARKET], ["res://scripts/world/sport_center.gd", SPORT]]:
		if ResourceLoader.exists(q[0]):
			var s: GDScript = load(q[0])
			s.call("build", parent, q[1])

func _y(x: float, z: float) -> float:
	return _terrain.height_at(x, z) + TownGround.top(x, z)

func _pergola(x: float, z: float) -> void:
	var k: Kit = Kit.new()
	var wood: Material = TownProps.mat("wood")
	var steel: Material = TownProps.mat("dark")
	var y: float = _y(x, z)
	for sx: float in [-2.3, 2.3]:
		for sz: float in [-1.15, 1.15]:
			k.box(steel, Vector3(0.20, 0.012, 0.20), Vector3(x + sx, y + 0.006, z + sz))
			for bx: float in [-0.075, 0.075]:
				for bz: float in [-0.075, 0.075]:
					k.cyl(steel, 0.009, 0.009, 0.014, Vector3(x + sx + bx, y + 0.018, z + sz + bz), Vector3.ZERO, 6)
			k.box(steel, Vector3(0.10, 2.36, 0.10), Vector3(x + sx, y + 1.18, z + sz))
			for s: float in [-1.0, 1.0]:      # подкосы
				if sx * s < 0.0:
					k.box(steel, Vector3(0.05, 0.62, 0.05), Vector3(x + sx + s * 0.22, y + 2.13, z + sz), Vector3(0.0, 0.0, -s * 0.79))
	for sz: float in [-1.15, 1.15]:
		for o: float in [-0.075, 0.075]:
			k.box(wood, Vector3(5.5, 0.18, 0.045), Vector3(x, y + 2.42, z + sz + o))
	for i: int in 13:
		k.box(wood, Vector3(0.045, 0.14, 3.1), Vector3(x - 2.52 + i * 0.42, y + 2.565, z))
	for i: int in 7:
		k.box(wood, Vector3(5.3, 0.035, 0.045), Vector3(x, y + 2.652, z - 1.32 + i * 0.44))
	k.build(self)

func _flowers(g: TownGreen) -> void:
	var lib: Dictionary = TownGreen.lib("plants.glb")
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 4711
	var put: Dictionary = {}
	for i: int in 4:
		var mid: float = PI / 4.0 + i * PI / 2.0
		var r: float = BED_R.x + 0.22
		var row: int = 0
		while r < BED_R.y - 0.16:
			var id: String = "flower_ursinia" if row < 2 else ("flower_gazania" if row < 6 else "periwinkle_plant")
			var kinds: int = {"flower_ursinia": 5, "flower_gazania": 8, "periwinkle_plant": 6}[id]
			var half: float = BED_A * lerpf(0.93, 1.0, (r - BED_R.x) / (BED_R.y - BED_R.x)) - 0.16 / r
			var n: int = int(2.0 * half * r / 0.19)
			for q: int in n:
				var a: float = mid - half + 2.0 * half * (q + 0.5 + rng.randf_range(-0.3, 0.3)) / n
				var rr: float = r + rng.randf_range(-0.06, 0.06)
				var p: Vector2 = HUB + Vector2(cos(a), sin(a)) * rr
				var key: String = "%s_%d" % [id, rng.randi() % kinds]
				if not put.has(key):
					put[key] = []
				var s: float = rng.randf_range(0.85, 1.2)
				put[key].append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s), Vector3(p.x - HUB.x, _y(p.x, p.y) - 0.005, p.y - HUB.y)))
			r += 0.21
			row += 1
	var total: int = 0
	for key: String in put:
		var mk: String = "gazania" if key.contains("gazania") else ("ursinia" if key.contains("ursinia") else "periwinkle")
		for l: int in 2:
			var mm: MultiMesh = MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = lib["%s_l%d" % [key, l]]
			mm.instance_count = put[key].size()
			for i: int in put[key].size():
				mm.set_instance_transform(i, put[key][i])
			var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
			mi.multimesh = mm
			mi.material_override = g.mats[mk]
			mi.position = Vector3(HUB.x, 0.0, HUB.y)
			mi.visibility_range_begin = [0.0, 22.0][l]
			mi.visibility_range_end = [22.0, 120.0][l]
			mi.set_meta("rt", false)
			add_child(mi)
		total += put[key].size()
	print("аллея: цветов ", total)
