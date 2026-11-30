class_name Mining
extends Node3D
## Горные работы: забои и развалы горной массы, отвал вскрыши, приёмный бункер руды,
## учёт объёмов, заявки на буровзрывные работы.

var faces := {}
var dump_count := 0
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
	var cm := CylinderMesh.new(); cm.top_radius = 0.05; cm.bottom_radius = 1.0; cm.height = 1.0; cm.radial_segments = 24
	rom_pile.mesh = cm; rom_pile.material_override = Kit.mats().ore
	add_child(rom_pile); set_rom(rom_t)

func _gy(p: Vector3) -> Vector3:
	return Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z)

func set_rom(t: float) -> void:
	rom_t = t; var r := 8.0 + sqrt(t) * 0.12; var h := 2.0 + sqrt(t) * 0.055
	rom_pile.scale = Vector3(r, h, r); rom_pile.global_position = Vector3(Layout.ROM_DUMP.x - 8, h / 2.0 - 0.3, Layout.ROM_DUMP.z - 16)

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

## Отсыпка отвала рядами: от дальней (северной) бровки к въезду
func dump_spot() -> Dictionary:
	var D := Layout.DUMP_ZONE; var cols := 14; var i := dump_count; dump_count += 1
	var col := i % cols; var row := (i / cols) % 6
	var p := Vector3(D.x0 + 12 + col * ((D.x1 - D.x0 - 24) / (cols - 1)), 0, D.z0 + 12 + row * 13)
	return _back_in(p, "dump")

func register_dump(v, site: Dictionary, t: float, mat: String) -> void:
	var f: Vector3 = v.fwd(); var p: Vector3 = v.global_position - f * 8.0
	if site.kind == "dump":
		G.world.terrain.add_mound(p.x, p.z, 7.0, 2.4); dumped_t += t; day_over += t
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
