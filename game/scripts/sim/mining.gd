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
var rom_pile: RockHeap; var rom_fn := Callable(); var _rom_drawn := -1.0
var blasts: Array = []
var pit_m3: float = 0.0          # вынуто из целика массовыми взрывами, м³

func setup() -> void:
	for id in Layout.faces():
		var F: Dictionary = Layout.faces()[id]
		F.queue = []; F.loading = null; F.ex = null
		F.E0 = F.E; F.a = 25.0 if id == "EX1" else 0.0; F.p = 0.0; F.n = 0                    # сдвиг забоя вглубь и вдоль фронта, взорвано блоков (PitGrowth); №1 — сразу у подошвы уступа, а не в 25 м от неё
		place(F)
		F.pile = MuckPile.new(); F.pile.setup(F); add_child(F.pile)
		faces[id] = F
	rom_pile = RockHeap.new()
	add_child(rom_pile); set_rom(rom_t)
	_rom_complex()

## Рабочее место забоя по его сдвигу: экскаватор, место погрузки, карман ожидания, петля разворота, выезд
func place(F: Dictionary) -> void:
	F.E = (F.E0 as Vector3) + (F.f as Vector3) * float(F.a) + (F.s as Vector3) * float(F.p)
	F.S = F.E + F.s * 9.8 - F.f                                                      # как в Layout._face_from_queue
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
	WorkPads.publish(faces)
	F.exit_pt = _gy(Layout.face_local(F, -17, 0, S))

## Середина развала: на уровне площадки забоя (в самой точке рельеф может быть уже бровкой — навал «висел» на кромке)
## Высота навала породы над грунтом в точке: камера и люди не должны оказаться внутри него
func heap_at(x: float, z: float) -> float:
	var h: float = 0.0
	for F: Dictionary in faces.values():
		var P: MuckPile = F.get("pile")
		if P != null and Vector2(x - P.global_position.x, z - P.global_position.z).length() < 44.0:
			h = maxf(h, P.height(x, z))
	return h

func pile_at(F: Dictionary) -> Vector3:
	var c: Vector3 = F.E + F.f * 14.0
	return Vector3(c.x, minf(_gy(c).y, _gy(F.E).y), c.z)

func _gy(p: Vector3) -> Vector3:
	return Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z)

func set_rom(t: float) -> void:
	rom_t = t; if _rom_drawn >= 0.0 and absf(t - _rom_drawn) < maxf(_rom_drawn, 4000.0) * 0.03: return      # перестраивается, когда объём изменился на 3 %
	_rom_drawn = t; var V := maxf(t, 300.0) / 1.95; var hm := clampf(pow(V / 4.0, 0.3333), 2.0, 8.5); var q := hm / RockHeap.TAN; var lo := 0.0; var hi := 90.0      # насыпная плотность руды 1,95 т/м³ — ОЦЕНКА; выше 8,5 м бульдозер не толкает
	for i in 24:
		var b := (lo + hi) * 0.5; var a := b * 1.8
		if hm * (4.0 * a * b + 2.0 * (a + b) * q + PI * q * q / 3.0) > V: hi = b
		else: lo = b
	var ha := lo * 1.8; var zf := Layout.ROM_DUMP.z - 5.4; var cx := Layout.ROM_DUMP.x - 4.0 + maxf(0.0, ha + q - 28.0)      # растёт на восток и север: проезд к бункеру свободен
	rom_fn = RockHeap.stock(cx, zf, ha, lo, hm); rom_pile.shape(rom_fn, Rect2(cx - ha - q - 7.0, zf - lo * 2.0 - q * 1.72 - 7.0, (ha + q + 7.0) * 2.0, lo * 2.0 + q * 1.72 + 8.0), 0.45, true, 2600, 0.95, 3)

## Рудный склад: площадка, отбойная стенка из бетонных блоков у места разгрузки, щит с названием, дробильный комплекс (CrusherPlant)
func _rom_complex() -> void:
	var R := Layout.ROM_DUMP; var k := Kit.new(); var T: Terrain = G.world.terrain; var w := StandardMaterial3D.new(); w.albedo_color = Color(0.70, 0.69, 0.66); var conc: Material = TexLib.ext_mat(w, "concrete"); var paint := TexLib.facade(Color(0.74, 0.50, 0.05), 2, false, 0.0); var steel := TexLib.facade(Color(0.30, 0.32, 0.34), 2, false, 0.0); var r := RandomNumberGenerator.new(); r.seed = 12
	var zb := R.z - 4.5
	for row in 2: for i in 44:      # блоки ФБС 1,2×0,9×0,67 м в два ряда вперевязку, с фасками (эталон заказчика); каждый пятый верхний помечен
		var x := R.x - 26.0 + i * 1.20 + 0.6 * row; var y: float = T.height_at(x, zb) - 0.05 + 0.675 * row
		var rot := Vector3(r.randf_range(-0.008, 0.008), r.randf_range(-0.025, 0.025), r.randf_range(-0.008, 0.008)); var p := Vector3(x, y, zb + r.randf_range(-0.035, 0.035))
		var X := Transform3D(Basis.from_euler(rot), p)
		k.profile(conc, PackedVector2Array([Vector2(-0.45, 0.0), Vector2(0.45, 0.0), Vector2(0.45, 0.665), Vector2(-0.45, 0.665)]), 1.12, 0.0, 0.032, X)
		if row == 1:
			for sd: float in [-0.32, 0.32]: k.tube(Kit.mats().steel, [p + Vector3(sd, 0.66, -0.12), p + Vector3(sd, 0.75, -0.07), p + Vector3(sd, 0.75, 0.07), p + Vector3(sd, 0.66, 0.12)], 0.011)
			if i % 5 == 2: k.box(paint, Vector3(0.95, 0.16, 0.012), p + Vector3(0, 0.45, 0.458), rot)
	var bx := R.x + 33.0; var bz := R.z + 5.0; var by: float = T.height_at(bx, bz)
	for sd: float in [-2.6, 2.6]: k.box(steel, Vector3(0.12, 3.6, 0.12), Vector3(bx + sd, by + 1.7, bz)); k.box(conc, Vector3(0.5, 0.4, 0.5), Vector3(bx + sd, by, bz))
	k.box(TexLib.facade(Color(0.12, 0.30, 0.55), 2, false, 0.0), Vector3(6.0, 1.3, 0.05), Vector3(bx, by + 2.85, bz + 0.09)); k.build(self)
	var L := Label3D.new(); L.text = "РУДНЫЙ СКЛАД\nразгрузка по команде горного мастера"; L.font_size = 80; L.outline_size = 0; L.modulate = Color(0.85, 0.85, 0.84); L.shaded = true; L.double_sided = false; L.pixel_size = 0.0038; add_child(L); L.position = Vector3(bx, by + 2.85, bz + 0.12); var tw: float = OverlandConveyor.text_px(L) * L.pixel_size; if tw > 5.6: L.pixel_size *= 5.6 / tw
	CrusherPlant.build(self, T); OverlandConveyor.start(self, T); var sr := SlopeRadar.new(); add_child(sr); sr.setup(T); var pd := PitDrain.new(); add_child(pd); pd.setup(T); var ds := DroneSurvey.new(); add_child(ds); ds.setup(T); var cc := CrusherPlant.OUT_HEAD; var h := 7.0; var q := h / RockHeap.TAN + 3.0; var fine := RockHeap.new(); add_child(fine); fine.shape(RockHeap.cone(cc.x - 1.2, cc.z, h), Rect2(cc.x - 1.2 - q, cc.z - q, q * 2.0, q * 2.0), 0.3, true, 900, 0.30, 5)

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
	## Развал горной массы после взрыва — физически уменьшается при экскавации. 46 × 29 м, высота 6,5 м ≈ 5100 м³: столько занимает взорванный блок 3460 м³ (разрыхление 1,4 — ОЦЕНКА)
	var max_t := 9000.0
	var tonnes := 9000.0
	var F: Dictionary
	var heap: RockHeap; var _drawn := -1.0; var prof := Callable()
	var hm := 6.5                    # высота развала, м
	func setup(face: Dictionary) -> void: F = face
	## Высота — по объёму насыпи: откосы 37°, подошва 46 × 29 м
	func grow_to(m3: float) -> void:
		var lo := 2.0; var hi := 10.0
		for i in 16:
			var m := (lo + hi) * 0.5; var q := m / RockHeap.TAN
			if m * (1334.0 - 75.0 * q + 1.333 * q * q) < m3: lo = m
			else: hi = m
		hm = lo
	func _ready() -> void:
		global_position = (get_parent() as Mining).pile_at(F); heap = RockHeap.new(); add_child(heap); update_mesh()
	## Развал отступает от ковша: перестраивается через каждые 2 % объёма
	func update_mesh() -> void:
		var k := clampf(tonnes / max_t, 0.0, 1.0); if heap == null or (_drawn >= 0.0 and absf(k - _drawn) < 0.02 and k < 1.0 and k > 0.0): return
		_drawn = k; var c := global_position; prof = RockHeap.muck(c, F.f, F.s, k, hm, 23.0, 20.0); heap.shape(prof, Rect2(c.x - 31.0, c.z - 31.0, 62.0, 62.0), 0.46, F.material == "ore", int(300.0 + 1500.0 * k), 1.25, 9 if F.material == "ore" else 8)
	## Высота породы над площадкой забоя в точке мира
	func height(x: float, z: float) -> float: return maxf(0.0, prof.call(x, z)) if prof.is_valid() else 0.0
	func take(t: float) -> float:
		var got := minf(t, tonnes); tonnes -= got; update_mesh(); return got
	func refill() -> void:
		tonnes = max_t; _drawn = -1.0; update_mesh()
