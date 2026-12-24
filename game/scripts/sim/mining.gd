class_name Mining
extends Node3D
## Горные работы: забои и развалы горной массы, отвал вскрыши, приёмный бункер руды,
## учёт объёмов, заявки на буровзрывные работы.

var faces := {}
var dump_count := 0
var dump_piles: Array = []    # навалы самосвалов на площадке отсыпки, ещё не спланированные бульдозером: {p, t}
var rom_index := 0
var ore_t := 0.0
var dumped_t := 0.0
var day_ore := 0.0
var day_over := 0.0
var rom_t := 25000.0
var rom_pile: MeshInstance3D
var blasts: Array = []

func setup() -> void:
	for id in Layout.faces():
		var F: Dictionary = Layout.faces()[id]
		F.queue = []; F.loading = null; F.ex = null
		var S: Vector3 = F.S
		F.spot = _gy(S)
		# плавный S-образный отход в карман ожидания (радиус ≥ 10 м), затем петля разворота
		F.wait_route = []
		for w in [[-27, 3], [-22, 8], [-18, 13.5], [-15, 18]]: F.wait_route.append(_gy(Layout.face_local(F, w[0], w[1], S)))
		F.wait_pt = F.wait_route[F.wait_route.size() - 1]
		F.uturn = [_gy(Layout.face_local(F, -10, 21, S))]
		for a in [0.0, PI / 4.0, PI / 2.0, 3.0 * PI / 4.0, PI]:
			F.uturn.append(_gy(Layout.face_local(F, -4.0 + 11.0 * sin(a), 11.0 + 11.0 * cos(a), S)))
		F.uturn.append(_gy(Layout.face_local(F, -17, 0, S)))
		F.exit_pt = _gy(Layout.face_local(F, -17, 0, S))
		F.pile = MuckPile.new(); F.pile.setup(F); add_child(F.pile)
		faces[id] = F
	rom_pile = MeshInstance3D.new()
	rom_pile.mesh = _rom_mesh(); rom_pile.material_override = Kit.mats().ore
	add_child(rom_pile); set_rom(rom_t)
	_rom_complex()

func _gy(p: Vector3) -> Vector3:
	return Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z)

func set_rom(t: float) -> void:
	rom_t = t; var r := 8.0 + sqrt(t) * 0.12; var h := 2.0 + sqrt(t) * 0.055
	# штабель растёт назад от отбойного вала (самосвалы разгружаются у вала, навал не наползает на площадку разгрузки)
	var c := Vector3(Layout.ROM_DUMP.x - 4, 0, Layout.ROM_DUMP.z - 7.0 - r * 0.85)
	rom_pile.scale = Vector3(r, h, r); rom_pile.global_position = Vector3(c.x, G.world.terrain.height_at(c.x, c.z) - 0.3, c.z)

## Штабель руды: конус из «кусков» (шум двух масштабов, гранёная светотень), подошва неровная
func _rom_mesh() -> ArrayMesh:
	var nz := FastNoiseLite.new(); nz.frequency = 2.4; nz.seed = 11
	var nb := FastNoiseLite.new(); nb.noise_type = FastNoiseLite.TYPE_CELLULAR; nb.frequency = 8.0; nb.seed = 5
	var seg := 72; var rings := 18
	var pts := []
	for j in rings + 1:
		var row := []
		var hy := 1.0 - float(j) / rings                       # j = 0 — вершина, j = rings — подошва
		for i in seg:
			var a := TAU * i / seg
			var rr := float(j) / rings
			var q := Vector3(cos(a) * rr, hy, sin(a) * rr)
			var k := 1.0 + nz.get_noise_3dv(q * 1.3) * 0.16 + nb.get_noise_3dv(q) * 0.05
			var y := hy * (1.0 + nz.get_noise_3dv(q + Vector3(5, 0, 0)) * 0.1)
			if j == rings: y = 0.0
			row.append(Vector3(q.x * k, y, q.z * k))
		pts.append(row)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in rings:
		for i in seg:
			var i2 := (i + 1) % seg
			var a0: Vector3 = pts[j][i]; var a1: Vector3 = pts[j][i2]; var b0: Vector3 = pts[j + 1][i]; var b1: Vector3 = pts[j + 1][i2]
			for v in [a0, b0, a1, a1, b0, b1]: st.add_vertex(v)
	st.generate_normals()
	return st.commit()

## Рудный склад: площадка, отбойный вал из бетонных блоков у места разгрузки, табличка; приёмный бункер с колосниковой
## решёткой, наклонная конвейерная галерея на опорах и корпус крупного дробления (руда со склада подаётся погрузчиком)
func _rom_complex() -> void:
	var R := Layout.ROM_DUMP; var M := Kit.mats(); var k := Kit.new()
	var T = G.world.terrain
	var gy := func(x: float, z: float) -> float: return T.height_at(x, z)
	# отбойный вал: бетонные блоки 2×1,4 м вдоль линии разгрузки (5 мест по 9 м)
	var zb := R.z - 4.5
	for i in 25:
		var x := R.x - 26.0 + i * 2.15
		k.box(M.grey, Vector3(2.0, 1.4, 1.5), Vector3(x, gy.call(x, zb) + 0.7, zb), Vector3(0, randf_range(-0.03, 0.03), 0))
		if i % 5 == 2: k.box(M.yellow, Vector3(2.02, 0.25, 1.52), Vector3(x, gy.call(x, zb) + 1.3, zb))   # жёлтая маркировка мест
	# приёмный бункер (западнее штабеля)
	var hx := R.x - 52.0; var hz := R.z - 34.0; var hy: float = gy.call(hx, hz)
	for sx in [-3.5, 3.5]:
		for sz in [-3.5, 3.5]: k.box(M.steel, Vector3(0.5, 6.0, 0.5), Vector3(hx + sx, hy + 3.0, hz + sz))
	k.cyl(M.yellow_dirty, 6.2, 2.0, 4.5, Vector3(hx, hy + 8.2, hz), Vector3(0, PI / 4.0, 0), 4)            # воронка бункера
	for i in 9: k.box(M.steel, Vector3(8.2, 0.18, 0.22), Vector3(hx, hy + 10.5, hz - 3.6 + i * 0.9))     # колосниковая решётка
	k.box(M.steel, Vector3(9.0, 0.3, 9.0), Vector3(hx, hy + 6.0, hz))
	# конвейерная галерея: от бункера к корпусу дробления, подъём 16 м, опоры каждые 12 м
	var a := Vector3(hx, hy + 5.5, hz); var cx := R.x - 120.0; var cz := R.z - 70.0; var cy: float = gy.call(cx, cz)
	var b := Vector3(cx + 9.0, cy + 16.0, cz + 5.0)
	var d := b - a; var L := d.length()
	var yaw := atan2(d.x, d.z); var pitch := -asin(d.y / L)
	k.box(M.blue_light, Vector3(3.2, 2.6, L), (a + b) * 0.5, Vector3(pitch, yaw, 0))                     # кожух галереи
	k.box(M.dark_grey, Vector3(3.4, 0.25, L), (a + b) * 0.5 - Vector3(0, 1.4, 0), Vector3(pitch, yaw, 0))
	var n := int(L / 12.0)
	for i in range(1, n):
		var p := a.lerp(b, float(i) / n); var g: float = gy.call(p.x, p.z)
		k.box(M.steel, Vector3(0.6, p.y - 1.4 - g, 0.6), Vector3(p.x, (p.y - 1.4 + g) * 0.5, p.z))
	# корпус крупного дробления
	k.box(M.blue_light, Vector3(20, 18, 16), Vector3(cx, cy + 9.0, cz))
	k.box(M.dark_grey, Vector3(21, 0.6, 17), Vector3(cx, cy + 18.3, cz))
	k.box(M.steel, Vector3(6, 6, 0.3), Vector3(cx, cy + 3.0, cz + 8.05))                                   # ворота
	for i in 4: k.box(M.glass, Vector3(3.0, 1.2, 0.1), Vector3(cx - 6.0 + i * 4.0, cy + 13.0, cz + 8.05))   # ленточное остекление
	k.build(self)
	var pl := Kit.plate("РУДНЫЙ СКЛАД · ПРИЁМНЫЙ БУНКЕР", 7.0, 1.0, Color(0.1, 0.38, 0.78), Color.WHITE); add_child(pl)
	pl.global_position = Vector3(R.x + 32.0, gy.call(R.x + 32.0, R.z + 6.0) + 3.2, R.z + 6.0)
	var pl2 := Kit.plate("КОРПУС КРУПНОГО ДРОБЛЕНИЯ", 9.0, 1.2, Color(0.1, 0.38, 0.78), Color.WHITE); add_child(pl2)
	pl2.global_position = Vector3(cx, cy + 15.5, cz + 8.2)

func rom_spot() -> Dictionary:
	var R := Layout.ROM_DUMP; var k := (rom_index % 5) - 2; rom_index += 1
	var p := Vector3(R.x + k * 9, 0, R.z + 2)
	return _back_in(p, "rom")

## Манёвр установки задним ходом к валу/бункеру (разгрузка — на север, −z):
## подъезд слева, петля разворота R=11 м, выход на ось места передом на юг, затем задний ход к валу.
func _back_in(p: Vector3, kind: String) -> Dictionary:
	var loop := [_gy(p + Vector3(-22, 0, 46)), _gy(p + Vector3(-22, 0, 30))]
	for a in [135.0, 90.0, 45.0, 0.0]:
		var r := deg_to_rad(a); loop.append(_gy(p + Vector3(-11 + 11 * cos(r), 0, 30 - 11 * sin(r))))
	loop.append(_gy(p + Vector3(0, 0, 38)))
	return {"p": _gy(p), "loop": loop, "approach": _gy(p + Vector3(0, 0, 30)), "kind": kind}

## Навал для бульдозера: самый ранний, отлежавшийся не меньше 8 мин, в стороне от самосвалов на разгрузке (≥ 28 м)
func pile_for_dozer() -> Dictionary:
	while dump_piles.size() > 200: dump_piles.pop_front()
	for pl: Dictionary in dump_piles:
		if G.total_minutes() - float(pl.t) < 8.0: continue
		var busy := false
		for v in G.world.vehicles:
			if v is HaulTruck and is_instance_valid(v) and (v as Node3D).global_position.distance_to(pl.p) < 28.0: busy = true; break
		if not busy: return pl
	return {}

## Отсыпка отвала рядами: от дальней (северной) бровки к въезду
## Самосвалы поднимаются на верхнюю площадку и разгружаются у северной бровки (перед предохранительным валом): место —
## по фактическому положению бровки (она продвигается по мере отсыпки), места чередуются вдоль фронта
func dump_spot() -> Dictionary:
	var F := Layout.DUMP_FRONT; var cols := 10; var i := dump_count; dump_count += 1
	var col := (i * 3) % cols                                                  # через два места — разгрузки не рядом друг с другом
	var x: float = F.x0 + col * ((F.x1 - F.x0) / (cols - 1))
	var p := Vector3(x, 0, dump_crest_z(x) + 11.0)                             # самосвал в 11 м от бровки, навал — у вала
	return _back_in(p, "dump")

## Бровка верхней площадки отвала (север) на линии x: от проезда вдоль фронта на север, пока площадка не оборвётся
func dump_crest_z(x: float) -> float:
	var T: Terrain = G.world.terrain
	var top := T.height_at(x, Layout.DUMP_FRONT.road_z - 15.0)
	var z: float = Layout.DUMP_FRONT.road_z - 15.0
	while z > -990.0 and T.height_at(x, z - 1.0) > top - 1.5: z -= 1.0
	return z

func register_dump(v, site: Dictionary, t: float, mat: String) -> void:
	var f: Vector3 = v.fwd(); var p: Vector3 = v.global_position - f * 8.0
	if site.kind == "dump":
		if SpillWorld.get_me() != null: SpillWorld.get_me().pour(p, t * 1000.0, 3.4)              # навал — рыхлый слой той же массы; прежний бугор (≈ 111 м³ при любой массе) — только без SpillWorld
		else: G.world.terrain.add_mound(p.x, p.z, 7.0, 2.4)
		dumped_t += t; day_over += t
		dump_piles.append({"p": p, "t": G.total_minutes()})
	else:
		set_rom(rom_t + t); ore_t += t; day_ore += t
		G.add_money("ore", G.PRICES.ore * t, "Руда %d т (№%s)" % [int(t), v.number])
	ShiftDocs.trip(v, site, t)
	G.world.fx.dust(p + Vector3(0, 2, 0), 30, 2.0)

func request_blast(F: Dictionary) -> void:
	if G.world.get("blasting"): G.world.blasting.request(F); return   # регламент БВР
	for b in blasts: if b.face == F: return
	blasts.append({"face": F, "timer": 3600.0})
	G.add_log("Горный мастер", F.name + ": развал отработан, заявка на буровзрывные работы", "info")

func _physics_process(dt: float) -> void:
	for b in blasts.duplicate():
		b.timer -= dt
		if b.timer <= 0.0:
			blasts.erase(b)
			b.face.pile.refill()
			G.world.fx.dust(b.face.pile.global_position + Vector3(0, 3, 0), 140, 5.0)
			G.add_log("Горный мастер", "Произведён массовый взрыв. %s: развал %d т готов к отработке" % [b.face.name, int(b.face.pile.max_t)], "good")

class MuckPile extends MeshInstance3D:
	## Развал горной массы после взрыва — физически уменьшается при экскавации
	var max_t := 9000.0
	var tonnes := 9000.0
	var F: Dictionary
	func setup(face: Dictionary) -> void:
		F = face
		# развал: плотная полусфера с крупными «кусками» (два масштаба шума), нормали пересчитаны — объёмная светотень, а не плоская заливка
		var sm := SphereMesh.new(); sm.radius = 1.0; sm.height = 2.0; sm.radial_segments = 64; sm.rings = 24; sm.is_hemisphere = true
		var arr := sm.get_mesh_arrays(); var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nz := FastNoiseLite.new(); nz.frequency = 2.2; nz.seed = randi()
		var nb := FastNoiseLite.new(); nb.noise_type = FastNoiseLite.TYPE_CELLULAR; nb.frequency = 7.0; nb.seed = randi()
		for i in v.size():
			var q: Vector3 = v[i]
			var r := 0.84 + nz.get_noise_3dv(q) * 0.22 + nb.get_noise_3dv(q) * 0.07
			if q.y < 0.02: r = 1.0 + nz.get_noise_3dv(q) * 0.15      # подошва — ровный край по площадке
			v[i] = Vector3(q.x * r, q.y * r, q.z * r)
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i in idx: st.add_vertex(v[i])
		st.generate_normals()
		var am := st.commit()
		am.surface_set_material(0, Kit.mats().ore if face.material == "ore" else Kit.mats().rock)
		mesh = am
	func _ready() -> void:
		var c: Vector3 = F.E + F.f * 14.0
		# на уровне площадки забоя у подошвы уступа (в точке c рельеф может быть уже бровкой — навал «висел» на кромке)
		var floor_y: float = minf(G.world.terrain.height_at(c.x, c.z), G.world.terrain.height_at(F.E.x, F.E.z))
		global_position = Vector3(c.x, floor_y - 0.3, c.z)
		rotation.y = atan2(F.f.x, F.f.z)
		update_mesh()
	func update_mesh() -> void:
		var k := maxf(0.05, tonnes / max_t)
		scale = Vector3(9.0 * (0.5 + 0.5 * k), 4.5 * k + 0.3, 6.0 * (0.6 + 0.4 * k))
	func take(t: float) -> float:
		var got := minf(t, tonnes); tonnes -= got; update_mesh(); return got
	func refill() -> void:
		tonnes = max_t; update_mesh()
