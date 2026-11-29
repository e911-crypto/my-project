class_name SiteDetail
extends Node3D
## Детальная проработка производственных объектов: КПП (будка, автоматический шлагбаум, проходная),
## АЗС карьерной техники (навес, колонки со шлангами, резервуарный парк в обваловании, операторская),
## оснащение бокса РМУ (кран-балка, верстаки, инструмент, масла, компрессор, сварочный пост, кабинет старшего механика),
## мойка техники и шиномонтажный участок.

var M: Dictionary
var k: Kit
var boom: Node3D              # стрела шлагбаума КПП
var gate_pos := Vector3.ZERO
var _lights: Array = []

func _y(x: float, z: float) -> float: return G.world.terrain.height_at(x, z)
func _m(c: Color, r := 0.7, met := 0.0) -> StandardMaterial3D:
	var s := StandardMaterial3D.new(); s.albedo_color = c; s.roughness = r; s.metallic = met; return s
func _glow(c: Color, e := 1.5) -> StandardMaterial3D:
	var s := _m(c, 0.4); s.emission_enabled = true; s.emission = c; s.emission_energy_multiplier = e; return s

func _text(text: String, pos: Vector3, rot_y: float, h: float, col := Color.BLACK, width := 0.0) -> void:
	var l := Label3D.new(); l.text = text; l.font_size = 64; l.pixel_size = h / 64.0; l.modulate = col; l.outline_size = 0
	l.position = pos; l.rotation.y = rot_y; l.double_sided = false
	if width > 0.0: l.width = width / l.pixel_size; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(l)

## Табличка: пластина с текстом на лицевой стороне (нормаль — по повороту rot_y, лицом в +z при 0)
func _plate(pos: Vector3, rot_y: float, w: float, h: float, bg: Material, text: String, th: float, fg := Color.WHITE) -> void:
	k.box(bg, Vector3(w, h, 0.04), pos, Vector3(0, rot_y, 0))
	_text(text, pos + Basis(Vector3.UP, rot_y) * Vector3(0, 0, 0.03), rot_y, th, fg, w - 0.1)

func _lamp(pos: Vector3, energy := 1.2, rng := 14.0, always := false) -> void:
	var l := OmniLight3D.new(); l.position = pos; l.light_energy = energy; l.omni_range = rng; l.light_color = Color(1.0, 0.93, 0.8)
	l.shadow_enabled = false
	if not always: l.visible = false; l.add_to_group("night_lights")   # в помещениях свет горит постоянно, на улице — в тёмное время
	add_child(l)

## Отбойник: жёлто-чёрный столбик
func _bollard(x: float, z: float, h := 1.0) -> void:
	var y := _y(x, z)
	k.cyl(M.yellow, 0.09, 0.09, h, Vector3(x, y + h / 2.0, z), Vector3.ZERO, 10)
	k.cyl(M.black_paint, 0.093, 0.093, h * 0.18, Vector3(x, y + h * 0.55, z), Vector3.ZERO, 10)
	k.cyl(M.black_paint, 0.093, 0.093, h * 0.18, Vector3(x, y + h * 0.2, z), Vector3.ZERO, 10)

## Огнетушитель на полу/у стены
func _ext(p: Vector3) -> void:
	k.cyl(M.red, 0.09, 0.09, 0.5, p + Vector3(0, 0.25, 0), Vector3.ZERO, 10); k.cyl(M.black_paint, 0.03, 0.03, 0.12, p + Vector3(0, 0.56, 0), Vector3.ZERO, 8)

## Бочка 200 л
func _drum(p: Vector3, m: Material) -> void:
	k.cyl(m, 0.29, 0.29, 0.88, p + Vector3(0, 0.44, 0), Vector3.ZERO, 16)
	for h in [0.02, 0.3, 0.58, 0.86]: k.cyl(M.steel, 0.3, 0.3, 0.03, p + Vector3(0, h, 0), Vector3.ZERO, 16)

func build() -> void:
	M = Kit.mats(); k = Kit.new()
	_gate(Vector3(345, 0, 140))
	_fuel(Vector3(55, 0, 8))
	_rmu(Vector3(140, 0, 98))
	_store(Vector3(178, 0, 100))
	_wash(Vector3(190, 0, 42))
	_tyre(Vector3(160, 0, 43))
	k.build(self)

# ============================== КПП ==============================
func _gate(o: Vector3) -> void:
	var bx := o.x; var bz := o.z + 9.6; var y := _y(bx, bz)
	var wall := _m(Color(0.93, 0.93, 0.9)); var band: Material = M.blue; var plinth: Material = M.dark_grey
	# будка 4,6 × 3,2 м из сэндвич-панелей: цоколь, синяя полоса, окна на три стороны, дверь с крыльцом
	k.box(plinth, Vector3(4.7, 0.35, 3.3), Vector3(bx, y + 0.175, bz))
	k.box(wall, Vector3(4.6, 2.6, 3.2), Vector3(bx, y + 1.65, bz))
	k.box(band, Vector3(4.64, 0.35, 3.24), Vector3(bx, y + 0.75, bz))
	k.box(M.glass, Vector3(3.6, 1.0, 3.28), Vector3(bx, y + 1.95, bz))                      # окна на дорогу и во двор
	k.box(M.glass, Vector3(4.68, 1.0, 2.2), Vector3(bx, y + 1.95, bz))                      # окна в торцах
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]: k.box(wall, Vector3(0.5, 2.6, 0.5), Vector3(bx + sx * 2.06, y + 1.65, bz + sz * 1.36))   # угловые простенки
	for sz in [-1.0, 1.0]: k.box(M.steel_light, Vector3(0.06, 1.0, 0.04), Vector3(bx, y + 1.95, bz + sz * 1.64))       # импосты
	# односкатная синяя кровля со свесом, водосток
	k.box(band, Vector3(5.4, 0.14, 4.0), Vector3(bx, y + 3.1, bz), Vector3(0.06, 0, 0))
	k.box(M.steel_light, Vector3(5.4, 0.1, 0.1), Vector3(bx, y + 2.93, bz - 2.0))
	# дверь в восточном торце, крыльцо, перила, козырёк
	k.box(_m(Color(0.25, 0.3, 0.38)), Vector3(0.06, 2.0, 0.9), Vector3(bx + 2.32, y + 1.35, bz + 0.6))
	k.box(M.chrome, Vector3(0.05, 0.04, 0.14), Vector3(bx + 2.36, y + 1.35, bz + 0.28))
	k.box(M.grey, Vector3(1.2, 0.3, 1.6), Vector3(bx + 2.95, y + 0.15, bz + 0.6))
	for sz in [-0.75, 0.75]:
		k.box(M.yellow, Vector3(0.05, 0.95, 0.05), Vector3(bx + 3.5, y + 0.77, bz + 0.6 + sz)); k.box(M.yellow, Vector3(1.1, 0.05, 0.05), Vector3(bx + 2.97, y + 1.25, bz + 0.6 + sz))
	k.box(band, Vector3(1.3, 0.06, 1.8), Vector3(bx + 2.95, y + 2.55, bz + 0.6))
	# кондиционер, прожектор, антенна, камера видеонаблюдения
	k.box(M.white, Vector3(0.8, 0.55, 0.3), Vector3(bx - 1.2, y + 2.3, bz + 1.76)); k.cyl(M.dark_grey, 0.2, 0.2, 0.04, Vector3(bx - 1.2, y + 2.3, bz + 1.92), Vector3(PI / 2, 0, 0), 12)
	k.box(M.dark_grey, Vector3(0.35, 0.25, 0.2), Vector3(bx - 1.9, y + 3.3, bz - 1.7), Vector3(0.5, 0, 0)); k.box(_glow(Color(1, 0.95, 0.8), 0.6), Vector3(0.3, 0.2, 0.02), Vector3(bx - 1.9, y + 3.25, bz - 1.81), Vector3(0.5, 0, 0))
	k.cyl(M.steel, 0.02, 0.02, 2.2, Vector3(bx + 1.9, y + 4.2, bz + 1.2), Vector3.ZERO, 6)
	k.box(M.white, Vector3(0.12, 0.1, 0.28), Vector3(bx - 2.2, y + 2.8, bz - 1.75)); k.cyl(M.black_paint, 0.04, 0.04, 0.05, Vector3(bx - 2.2, y + 2.8, bz - 1.9), Vector3(PI / 2, 0, 0), 8)
	_plate(Vector3(bx, y + 2.72, bz - 1.63), PI, 2.2, 0.36, band, "КПП · ПРОЕКТ «ЁШЛИК-1»", 0.2)
	_plate(Vector3(bx + 1.4, y + 1.2, bz - 1.63), PI, 1.3, 0.5, M.white, "ПРЕДЪЯВИ ПРОПУСК\nв развёрнутом виде", 0.13, Color(0.75, 0.05, 0.05))
	_lamp(Vector3(bx, y + 2.6, bz), 0.8, 7.0); _lamp(Vector3(bx - 1.9, y + 3.0, bz - 4.0), 1.5, 16.0)
	# внутри: стол охранника, монитор, стул
	k.box(_m(Color(0.6, 0.45, 0.3)), Vector3(2.2, 0.05, 0.7), Vector3(bx - 0.4, y + 1.1, bz - 1.1)); k.box(M.black_paint, Vector3(0.5, 0.32, 0.04), Vector3(bx - 0.6, y + 1.33, bz - 1.2))
	k.box(M.dark_grey, Vector3(0.45, 0.08, 0.45), Vector3(bx - 0.4, y + 0.8, bz - 0.4)); k.box(M.dark_grey, Vector3(0.45, 0.5, 0.06), Vector3(bx - 0.4, y + 1.1, bz - 0.18))
	# шлагбаум: тумба у будки, полосатая стрела 8,6 м на шарнире (поднимается перед транспортом), противовес, опорная стойка
	var px := bx - 1.4; var pz := bz - 2.2; var py := _y(px, pz)
	gate_pos = Vector3(px, py, pz - 4.3)
	k.box(M.yellow, Vector3(0.4, 1.05, 0.4), Vector3(px, py + 0.525, pz)); k.box(M.black_paint, Vector3(0.42, 0.12, 0.42), Vector3(px, py + 0.25, pz)); k.box(M.black_paint, Vector3(0.42, 0.12, 0.42), Vector3(px, py + 0.7, pz))
	k.box(_glow(Color(1, 0.2, 0.1), 1.0), Vector3(0.12, 0.12, 0.12), Vector3(px, py + 1.16, pz))
	boom = Node3D.new(); boom.position = Vector3(px, py + 0.95, pz); add_child(boom)
	var kb := Kit.new()
	for i in 9:
		kb.box(M.red if i % 2 == 0 else M.white, Vector3(0.1, 0.12, 0.96), Vector3(0.26, 0, -0.5 - i * 0.955))
	kb.box(M.dark_grey, Vector3(0.14, 0.3, 0.7), Vector3(0.26, -0.05, 0.45))            # противовес
	kb.cyl(M.steel, 0.04, 0.04, 0.4, Vector3(0.1, 0, 0), Vector3(0, 0, PI / 2), 8)
	kb.box(_m(Color(0.95, 0.95, 0.95)), Vector3(0.02, 0.5, 0.5), Vector3(0.32, -0.3, -4.3)); kb.box(M.red, Vector3(0.022, 0.4, 0.4), Vector3(0.325, -0.3, -4.3))   # знак «проезд без остановки запрещён»
	kb.build(boom)
	var ez := pz - 8.9
	k.box(M.yellow, Vector3(0.12, 0.95, 0.12), Vector3(px + 0.26, _y(px, ez) + 0.475, ez)); k.box(M.yellow, Vector3(0.3, 0.1, 0.12), Vector3(px + 0.26, _y(px, ez) + 0.95, ez))
	# стоп-линия, «лежачие полицейские», отбойники у будки
	for dx in [-6.0, 6.0]:
		for i in 8: k.box(M.yellow if i % 2 == 0 else M.black_paint, Vector3(0.5, 0.07, 1.0), Vector3(px + dx, _y(px + dx, pz - 4.3) + 0.035, pz - 0.6 - i * 1.0))
	for dx in [-2.6, 2.6]: k.box(M.white, Vector3(0.3, 0.03, 8.0), Vector3(px + dx, _y(px + dx, pz - 4.3) + 0.04, pz - 4.4))
	for dz in [-1.9, -2.7]:
		for dx in [-2.2, 2.2]: _bollard(bx + dx, bz + dz, 0.9)
	# проходная для пешеходов: калитка-турникет в ограждении рядом с будкой
	var tz := bz + 2.6
	for dx in [-0.6, 0.6]: k.box(M.steel, Vector3(0.08, 1.2, 0.08), Vector3(bx + dx, _y(bx, tz) + 0.6, tz))
	for a in 3: k.cyl(M.chrome, 0.02, 0.02, 0.55, Vector3(bx, _y(bx, tz) + 0.95, tz), Vector3(0, a * TAU / 3.0, PI / 2), 6)
	k.cyl(M.dark_grey, 0.06, 0.06, 1.0, Vector3(bx, _y(bx, tz) + 0.5, tz), Vector3.ZERO, 8)
	_plate(Vector3(bx, _y(bx, tz) + 1.55, tz), PI / 2, 1.1, 0.3, M.blue, "ПРОХОДНАЯ", 0.16)

func _process(dt: float) -> void:
	if boom == null: return
	var open := false
	for v in G.world.vehicles:
		if is_instance_valid(v) and Vector2(v.global_position.x - gate_pos.x, v.global_position.z - gate_pos.z).length() < 16.0 and absf(v.global_position.z - gate_pos.z) < 7.0: open = true; break
	boom.rotation.x = move_toward(boom.rotation.x, 1.45 if open else 0.0, dt * 0.9)

# ============================== АЗС ==============================
func _fuel(o: Vector3) -> void:
	var y := _y(o.x, o.z)
	k.box(M.grey, Vector3(44, 0.3, 30), Vector3(o.x, y + 0.15, o.z))
	# навес: колонны с отбойниками, красная кровля, белый фриз с надписью, светильники
	for x in [o.x - 16.0, o.x + 16.0]:
		for z in [o.z - 10.5, o.z + 10.5]:
			k.box(M.steel_light, Vector3(0.45, 9.5, 0.45), Vector3(x, y + 4.75, z)); k.box(M.grey, Vector3(1.0, 0.5, 1.0), Vector3(x, y + 0.5, z))
			for d in [Vector2(-0.9, -0.9), Vector2(0.9, -0.9), Vector2(-0.9, 0.9), Vector2(0.9, 0.9)]: _bollard(x + d.x, z + d.y, 1.1)
	k.box(M.red, Vector3(34, 0.5, 22), Vector3(o.x, y + 9.9, o.z))
	k.box(M.white, Vector3(34.2, 0.9, 22.2), Vector3(o.x, y + 9.3, o.z)); k.box(M.steel, Vector3(33.6, 0.92, 21.6), Vector3(o.x, y + 9.28, o.z))
	for sz in [-1.0, 1.0]: _text("АЗС КАРЬЕРНОЙ ТЕХНИКИ · ГРТ", Vector3(o.x, y + 9.3, o.z + sz * 11.12), 0.0 if sz > 0 else PI, 0.6, Color(0.8, 0.05, 0.05))
	for sx in [-1.0, 1.0]: _text("ДТ", Vector3(o.x + sx * 17.12, y + 9.3, o.z), sx * PI / 2, 0.6, Color(0.8, 0.05, 0.05))
	for x in [-10.0, 0.0, 10.0]:
		for z in [-5.0, 5.0]: k.box(_glow(Color(1, 0.97, 0.88), 0.8), Vector3(1.6, 0.06, 0.5), Vector3(o.x + x, y + 8.8, o.z + z))
	_lamp(Vector3(o.x - 8, y + 8.0, o.z), 2.0, 22.0); _lamp(Vector3(o.x + 8, y + 8.0, o.z), 2.0, 22.0)
	# островок: две скоростные колонки с табло, пистолетами и шлангами, огнетушители, заземление, отбойники
	k.box(M.grey, Vector3(10, 0.35, 1.8), Vector3(o.x, y + 0.3, o.z)); k.box(M.yellow, Vector3(10.1, 0.12, 1.9), Vector3(o.x, y + 0.2, o.z))
	for dx in [-2.2, 2.2]:
		var c := Vector3(o.x + dx, y + 0.47, o.z)
		k.box(M.white, Vector3(1.1, 1.9, 0.75), c + Vector3(0, 0.95, 0)); k.box(M.red, Vector3(1.14, 0.45, 0.79), c + Vector3(0, 1.75, 0)); k.box(M.dark_grey, Vector3(1.14, 0.2, 0.79), c + Vector3(0, 0.1, 0))
		for sz in [-1.0, 1.0]:
			k.box(M.black_paint, Vector3(0.6, 0.32, 0.02), c + Vector3(0, 1.25, sz * 0.385)); k.box(_glow(Color(0.3, 1.0, 0.4), 0.7), Vector3(0.5, 0.08, 0.025), c + Vector3(0, 1.3, sz * 0.39))
			k.box(M.black_paint, Vector3(0.1, 0.3, 0.08), c + Vector3(0.35, 0.85, sz * 0.42)); k.cyl(M.chrome, 0.02, 0.02, 0.25, c + Vector3(0.35, 0.68, sz * 0.47), Vector3(0.6 * sz, 0, 0), 6)   # пистолет
			k.tube(M.hose, [c + Vector3(0.35, 1.0, sz * 0.43), c + Vector3(0.1, 0.45, sz * 0.75), c + Vector3(-0.3, 0.25, sz * 0.8), c + Vector3(-0.5, 0.7, sz * 0.45), c + Vector3(-0.45, 1.5, sz * 0.4)], 0.03, 6)
		_plate(c + Vector3(0, 1.75, 0.4), 0.0, 0.9, 0.3, M.red, "ДТ-З-К5", 0.16); _plate(c + Vector3(0, 1.75, -0.4), PI, 0.9, 0.3, M.red, "ДТ-З-К5", 0.16)
	for dx in [-4.6, 4.6]:
		_ext(Vector3(o.x + dx * 0.72, y + 0.47, o.z + 0.3)); _ext(Vector3(o.x + dx * 0.72, y + 0.47, o.z - 0.3))
		for sz in [-0.7, 0.7]: _bollard(o.x + dx * 1.13, o.z + sz, 1.1)
	k.cyl(M.steel, 0.03, 0.03, 1.4, Vector3(o.x, y + 1.17, o.z), Vector3.ZERO, 6); k.cyl(M.yellow, 0.16, 0.16, 0.08, Vector3(o.x, y + 1.6, o.z), Vector3(PI / 2, 0, 0), 12)   # катушка заземления
	# резервуарный парк: два горизонтальных резервуара на опорах, люки, дыхательные клапаны, площадка обслуживания, обвалование
	var tz := o.z + 19.0
	for i in 2:
		var tx := o.x - 7.0 + i * 14.0
		k.cyl(M.white, 1.6, 1.6, 12.0, Vector3(tx, y + 2.3, tz), Vector3(0, 0, PI / 2), 24)
		for e in [-1.0, 1.0]:
			k.sphere(M.white, 1.6, Vector3(tx + e * 6.0, y + 2.3, tz), Vector3(0.3, 1, 1), 20)
			k.box(M.grey, Vector3(0.5, 1.2, 3.0), Vector3(tx + e * 4.0, y + 0.6, tz))
		k.cyl(M.steel, 0.35, 0.35, 0.25, Vector3(tx - 2.0, y + 4.0, tz), Vector3.ZERO, 14); k.cyl(M.steel_light, 0.42, 0.42, 0.04, Vector3(tx - 2.0, y + 4.14, tz), Vector3.ZERO, 14)   # люк-лаз
		k.cyl(M.steel, 0.05, 0.05, 1.6, Vector3(tx + 2.5, y + 4.7, tz), Vector3.ZERO, 8); k.cyl(M.steel, 0.12, 0.12, 0.2, Vector3(tx + 2.5, y + 5.55, tz), Vector3.ZERO, 8)             # дыхательный клапан
		k.box(M.red, Vector3(12.02, 0.25, 0.02), Vector3(tx, y + 2.3, tz - 1.6))
		_text("ОГНЕОПАСНО · ДТ · 50 м³", Vector3(tx, y + 2.3, tz - 1.63), PI, 0.2, Color.WHITE)
		_text("РГС-%d" % (i + 1), Vector3(tx - 4.5, y + 3.0, tz - 1.45), PI, 0.35, Color(0.1, 0.1, 0.1))
		k.tube(M.steel, [Vector3(tx, y + 0.9, tz - 1.3), Vector3(tx, y + 0.45, tz - 2.5), Vector3(tx, y + 0.45, o.z + 12.0), Vector3(o.x + (-2.2 if i == 0 else 2.2), y + 0.45, o.z + 12.0)], 0.06, 8)   # трубопровод к колонкам
	k.box(M.steel, Vector3(16.0, 0.06, 0.9), Vector3(o.x, y + 4.0, tz))                                        # площадка обслуживания
	for sz in [-0.45, 0.45]: k.box(M.yellow, Vector3(16.0, 0.05, 0.05), Vector3(o.x, y + 5.0, tz + sz))
	for x in range(-8, 9, 2):
		for sz in [-0.45, 0.45]: k.box(M.yellow, Vector3(0.05, 1.0, 0.05), Vector3(o.x + x, y + 4.5, tz + sz))
	for st in 12: k.box(M.steel, Vector3(0.7, 0.04, 0.25), Vector3(o.x - 8.6 - st * 0.3, y + 4.0 - st * 0.32, tz))   # лестница
	k.box(M.grey, Vector3(34, 1.0, 0.4), Vector3(o.x, y + 0.5, o.z + 15.5)); k.box(M.grey, Vector3(34, 1.0, 0.4), Vector3(o.x, y + 0.5, o.z + 22.5))
	for sx in [-1.0, 1.0]: k.box(M.grey, Vector3(0.4, 1.0, 7.4), Vector3(o.x + sx * 17.0, y + 0.5, tz))
	k.cyl(M.steel, 0.05, 0.03, 14.0, Vector3(o.x + 18.5, y + 7.0, o.z + 23.5), Vector3.ZERO, 8)                 # молниеотвод
	# операторская, пожарный щит с ящиком песка, комплект ЛАРН, знаки
	var ox := o.x - 18.5; var oz := o.z - 12.0
	k.box(M.dark_grey, Vector3(3.3, 0.3, 2.5), Vector3(ox, y + 0.15, oz)); k.box(_m(Color(0.93, 0.93, 0.9)), Vector3(3.2, 2.4, 2.4), Vector3(ox, y + 1.5, oz))
	k.box(M.glass, Vector3(2.2, 0.9, 2.44), Vector3(ox, y + 1.8, oz)); k.box(M.red, Vector3(3.5, 0.12, 2.8), Vector3(ox, y + 2.76, oz))
	k.box(_m(Color(0.25, 0.3, 0.38)), Vector3(0.05, 1.9, 0.8), Vector3(ox + 1.62, y + 1.25, oz + 0.5))
	_plate(Vector3(ox, y + 2.5, oz + 1.22), 0.0, 2.0, 0.3, M.red, "ОПЕРАТОРСКАЯ АЗС", 0.17)
	var fx := ox + 3.6
	k.box(M.red, Vector3(1.6, 1.3, 0.06), Vector3(fx, y + 1.5, oz)); for sx in [-0.7, 0.7]: k.box(M.red, Vector3(0.06, 2.2, 0.06), Vector3(fx + sx, y + 1.1, oz))
	k.box(M.steel, Vector3(0.05, 0.9, 0.03), Vector3(fx - 0.4, y + 1.5, oz + 0.05), Vector3(0, 0, 0.3)); k.box(M.steel, Vector3(0.05, 0.9, 0.03), Vector3(fx + 0.1, y + 1.5, oz + 0.05), Vector3(0, 0, -0.3))
	k.cyl(M.red, 0.14, 0.11, 0.3, Vector3(fx + 0.5, y + 1.6, oz + 0.1), Vector3.ZERO, 10)
	k.box(M.red, Vector3(1.2, 0.7, 0.8), Vector3(fx + 1.9, y + 0.65, oz)); _text("ПЕСОК", Vector3(fx + 1.9, y + 0.7, oz + 0.41), 0.0, 0.2, Color.WHITE)
	k.box(M.yellow, Vector3(0.9, 0.9, 0.7), Vector3(fx + 3.3, y + 0.75, oz)); _text("ЛАРН\nсорбент", Vector3(fx + 3.3, y + 0.8, oz + 0.36), 0.0, 0.14, Color.BLACK)
	_ext(Vector3(fx - 1.1, y + 0.3, oz + 0.2)); _ext(Vector3(fx - 1.35, y + 0.3, oz + 0.2))
	for sg in [[o.x - 21.0, o.z + 3.0, "ЗАГЛУШИ ДВИГАТЕЛЬ"], [o.x + 21.0, o.z + 13.0, "СКОРОСТЬ 5 км/ч"]]:
		var sx: float = sg[0]; var sz: float = sg[1]
		k.cyl(M.steel, 0.04, 0.04, 2.4, Vector3(sx, y + 1.2, sz - 5.0), Vector3.ZERO, 6)
		_plate(Vector3(sx, y + 2.2, sz - 5.0), PI / 2 if sx < o.x else -PI / 2, 1.5, 0.45, M.yellow, sg[2], 0.17, Color.BLACK)

## Офисное кресло: пятилучевая база на роликах, газлифт, сиденье, спинка, подлокотники. yaw — куда смотрит сидящий.
func _office_chair(c: Vector3, yaw: float) -> void:
	var b := Basis(Vector3.UP, yaw)
	var plast := _m(Color(0.16, 0.17, 0.19), 0.5); var cloth := _m(Color(0.12, 0.14, 0.2), 0.9)
	for a5 in 5:
		var ang := a5 * TAU / 5.0
		k.box(plast, Vector3(0.3, 0.03, 0.05), c + Vector3(cos(ang) * 0.15, 0.08, sin(ang) * 0.15), Vector3(0, -ang, 0)); k.cyl(plast, 0.03, 0.03, 0.04, c + Vector3(cos(ang) * 0.3, 0.03, sin(ang) * 0.3), Vector3(PI / 2, 0, 0), 8)
	k.cyl(M.chrome, 0.025, 0.025, 0.3, c + Vector3(0, 0.25, 0), Vector3.ZERO, 8)
	k.box(cloth, Vector3(0.5, 0.09, 0.5), c + Vector3(0, 0.45, 0), Vector3(0, yaw, 0))
	k.box(cloth, Vector3(0.46, 0.6, 0.08), c + b * Vector3(0, 0.82, -0.24), Vector3(-0.12, yaw, 0))          # спинка — позади сидящего
	for e in [-0.27, 0.27]:
		k.box(plast, Vector3(0.05, 0.03, 0.3), c + b * Vector3(e, 0.66, 0), Vector3(0, yaw, 0)); k.box(plast, Vector3(0.03, 0.2, 0.03), c + b * Vector3(e, 0.56, 0.05), Vector3(0, yaw, 0))

## Раскрытый ноутбук на столе: p — центр клавиатурной части на столешнице, yaw — куда обращён экран (к сидящему)
func _laptop(p: Vector3, yaw: float) -> void:
	var b := Basis(Vector3.UP, yaw); var plast := _m(Color(0.16, 0.17, 0.19), 0.5)
	k.box(plast, Vector3(0.36, 0.018, 0.26), p + Vector3(0, 0.009, 0), Vector3(0, yaw, 0))
	k.box(_m(Color(0.3, 0.31, 0.33), 0.6), Vector3(0.3, 0.004, 0.13), p + b * Vector3(0, 0.02, -0.03), Vector3(0, yaw, 0))      # клавиатура
	k.box(plast, Vector3(0.36, 0.25, 0.016), p + b * Vector3(0, 0.13, -0.155), Vector3(-0.25, yaw, 0))                         # крышка с экраном, отклонена назад
	k.box(_glow(Color(0.55, 0.75, 1.0), 0.9), Vector3(0.32, 0.21, 0.004), p + b * Vector3(0, 0.13, -0.145), Vector3(-0.25, yaw, 0))
	k.box(plast, Vector3(0.06, 0.03, 0.1), p + b * Vector3(0.28, 0.015, 0.02), Vector3(0, yaw, 0))                              # мышь

# ============================== РМУ (оснащение бокса) ==============================
func _rmu(o: Vector3) -> void:
	var y := _y(o.x, o.z)
	var x0 := o.x - 13.0; var x1 := o.x + 13.0; var zb := o.z + 9.0; var zf := o.z - 9.0
	# фасад: ригель с вывеской, поднятые секционные ворота, отбойники у колонн
	k.box(M.yellow, Vector3(26.2, 1.4, 0.3), Vector3(o.x, y + 9.3, zf))
	_text("РМУ · РЕМОНТНО-МЕХАНИЧЕСКИЙ УЧАСТОК", Vector3(o.x, y + 9.3, zf - 0.17), PI, 0.75, Color(0.1, 0.1, 0.1))
	for x in [-12, 12]:   # отбойники только у крайних колонн — проходы для людей и техники свободны
		_bollard(o.x + x - 0.6, zf - 0.6, 1.2); _bollard(o.x + x + 0.6, zf - 0.6, 1.2)
	for b in 4: k.box(M.steel_light, Vector3(5.5, 0.9, 0.5), Vector3(o.x - 9.0 + b * 6.0, y + 8.1, zf + 0.45))    # короба поднятых ворот
	# кран-балка 5 т: подкрановые пути, мост, тельфер с крюком
	for sz in [-7.6, 7.6]: k.box(M.yellow, Vector3(25.6, 0.4, 0.3), Vector3(o.x, y + 7.4, o.z + sz))
	var cx := o.x + 4.0
	k.box(M.yellow, Vector3(0.5, 0.6, 15.6), Vector3(cx, y + 7.9, o.z)); _text("г/п 5 т", Vector3(cx - 0.26, y + 7.9, o.z), -PI / 2, 0.35, Color.BLACK)
	k.box(M.orange, Vector3(0.8, 0.5, 0.9), Vector3(cx, y + 7.35, o.z - 2.0)); k.cyl(M.steel, 0.015, 0.015, 2.6, Vector3(cx, y + 5.8, o.z - 2.0), Vector3.ZERO, 6)
	k.box(M.yellow, Vector3(0.25, 0.3, 0.12), Vector3(cx, y + 4.4, o.z - 2.0)); k.cyl(M.steel, 0.1, 0.1, 0.04, Vector3(cx, y + 4.15, o.z - 2.0), Vector3(PI / 2, 0, 0), 10)
	k.tube(M.black_paint, [Vector3(cx + 0.3, y + 7.2, o.z - 2.0), Vector3(cx + 0.5, y + 4.5, o.z - 1.8), Vector3(cx + 0.5, y + 1.5, o.z - 1.8)], 0.012, 5); k.box(M.yellow, Vector3(0.08, 0.25, 0.06), Vector3(cx + 0.5, y + 1.4, o.z - 1.8))   # пульт
	# освещение: подвесные светильники
	for x in [-8.0, 0.0, 8.0]:
		for z in [-4.0, 4.0]:
			k.cyl(M.steel, 0.01, 0.01, 1.0, Vector3(o.x + x, y + 9.5, o.z + z), Vector3.ZERO, 4); k.cyl(M.dark_grey, 0.12, 0.3, 0.25, Vector3(o.x + x, y + 8.9, o.z + z), Vector3.ZERO, 12)
			k.cyl(_glow(Color(1, 0.97, 0.9), 1.2), 0.26, 0.26, 0.02, Vector3(o.x + x, y + 8.77, o.z + z), Vector3.ZERO, 12)
	for lx in [-8.0, 0.0, 8.0]: _lamp(Vector3(o.x + lx, y + 7.5, o.z + 1.0), 3.0, 22.0, true)
	# разметка: проходы, зона ремонта
	for sx in [-1.0, 1.0]: k.box(M.yellow, Vector3(0.12, 0.02, 15.0), Vector3(o.x + sx * 4.6, y + 0.235, o.z - 1.0))
	k.box(M.yellow, Vector3(9.3, 0.02, 0.12), Vector3(o.x, y + 0.235, o.z + 6.5))
	# западная стена: верстаки с тисками, перфопанель с инструментом, инструментальные тележки
	var wx := x0 + 0.75
	for i in 2:
		var bz := o.z - 5.0 + i * 3.6
		k.box(_m(Color(0.45, 0.32, 0.2)), Vector3(1.0, 0.08, 2.8), Vector3(wx, y + 1.1, bz)); k.box(M.blue, Vector3(0.9, 0.85, 2.6), Vector3(wx, y + 0.63, bz))
		for d in 3: k.box(M.steel_light, Vector3(0.02, 0.2, 0.7), Vector3(wx + 0.46, y + 0.35 + d * 0.27, bz - 0.8));
		k.box(M.dark_grey, Vector3(0.25, 0.2, 0.18), Vector3(wx + 0.2, y + 1.24, bz + 0.9)); k.box(M.steel, Vector3(0.35, 0.1, 0.08), Vector3(wx + 0.25, y + 1.3, bz + 1.03)); k.cyl(M.steel, 0.012, 0.012, 0.4, Vector3(wx + 0.42, y + 1.25, bz + 1.0), Vector3(PI / 2, 0, 0), 5)   # тиски
		k.box(_m(Color(0.75, 0.75, 0.72)), Vector3(0.04, 1.3, 2.6), Vector3(x0 + 0.1, y + 2.2, bz))                                # перфопанель
		for t in 9:
			var tm: Material = [M.steel, M.red, M.chrome, M.yellow][t % 4]
			k.box(tm, Vector3(0.03, 0.18 + (t % 3) * 0.12, 0.05), Vector3(x0 + 0.14, y + 2.3 + (t % 2) * 0.3, bz - 1.1 + t * 0.27), Vector3((t % 3 - 1) * 0.2, 0, 0))
	for i in 2:
		var p := Vector3(wx + 1.6, y + 0.2, o.z - 6.0 + i * 1.4)
		k.box(M.red, Vector3(0.75, 0.9, 0.5), p + Vector3(0, 0.6, 0)); for d in 5: k.box(M.chrome, Vector3(0.5, 0.02, 0.02), p + Vector3(0, 0.3 + d * 0.16, -0.26))
		for wx2 in [-0.3, 0.3]: k.cyl(M.rubber, 0.07, 0.07, 0.04, p + Vector3(wx2, 0.07, 0), Vector3(PI / 2, 0, 0), 8)
	_plate(Vector3(x0 + 0.1, y + 4.0, o.z - 3.2), PI / 2, 3.0, 0.9, M.yellow, "РАБОТАЙ В СИЗ\nУбери инструмент после работы", 0.24, Color.BLACK)
	# масла: бочки на поддоне-уловителе, раздаточная тележка, ёмкость отработки
	var px := x0 + 1.2; var pz := o.z + 3.4
	k.box(M.yellow, Vector3(1.5, 0.25, 2.8), Vector3(px, y + 0.33, pz))
	var dm: Array = [M.blue, _m(Color(0.1, 0.45, 0.2)), M.blue, _m(Color(0.75, 0.6, 0.1))]
	for i in 4: _drum(Vector3(px - 0.32 + (i % 2) * 0.64, y + 0.45, pz - 0.7 + (i / 2) * 1.4), dm[i])
	k.cyl(M.steel, 0.02, 0.02, 0.5, Vector3(px - 0.32, y + 1.58, pz - 0.7), Vector3.ZERO, 6); k.box(M.red, Vector3(0.12, 0.08, 0.3), Vector3(px - 0.32, y + 1.85, pz - 0.58))   # насос
	_plate(Vector3(x0 + 0.1, y + 2.4, pz), PI / 2, 2.2, 0.5, M.white, "МАСЛА И СПЕЦЖИДКОСТИ", 0.2, Color(0.1, 0.1, 0.1))
	# компрессор с ресивером, катушка пневмошланга
	var kx := x0 + 1.3; var kz := zb - 1.4
	k.cyl(M.blue, 0.38, 0.38, 1.6, Vector3(kx, y + 0.75, kz), Vector3(0, 0, PI / 2), 16); for e in [-0.8, 0.8]: k.sphere(M.blue, 0.38, Vector3(kx + e, y + 0.75, kz), Vector3(0.35, 1, 1), 12)
	k.box(M.dark_grey, Vector3(0.6, 0.45, 0.4), Vector3(kx - 0.3, y + 1.35, kz)); k.cyl(M.steel, 0.2, 0.2, 0.3, Vector3(kx + 0.4, y + 1.33, kz), Vector3(0, 0, PI / 2), 12)
	for e in [-0.6, 0.6]: k.box(M.steel, Vector3(0.08, 0.35, 0.6), Vector3(kx + e, y + 0.38, kz))
	k.cyl(M.orange, 0.25, 0.25, 0.12, Vector3(x0 + 0.2, y + 2.2, kz - 1.5), Vector3(0, 0, PI / 2), 14)
	# сварочный пост у задней стены: стол, аппарат, баллоны в клети, защитный экран
	var sx0 := o.x + 1.5; var sz0 := zb - 1.2
	k.box(M.steel, Vector3(1.8, 0.06, 0.9), Vector3(sx0, y + 1.05, sz0)); for d in [Vector2(-0.8, -0.35), Vector2(0.8, -0.35), Vector2(-0.8, 0.35), Vector2(0.8, 0.35)]: k.box(M.steel, Vector3(0.06, 0.85, 0.06), Vector3(sx0 + d.x, y + 0.62, sz0 + d.y))
	k.box(M.orange, Vector3(0.5, 0.6, 0.75), Vector3(sx0 + 1.6, y + 0.5, sz0)); k.box(M.black_paint, Vector3(0.3, 0.2, 0.02), Vector3(sx0 + 1.6, y + 0.6, sz0 - 0.38))
	k.tube(M.black_paint, [Vector3(sx0 + 1.4, y + 0.4, sz0 - 0.38), Vector3(sx0 + 0.9, y + 0.23, sz0 - 0.8), Vector3(sx0 + 0.2, y + 0.23, sz0 - 0.7), Vector3(sx0, y + 1.1, sz0 - 0.2)], 0.015, 5)
	var gx := sx0 + 2.8
	for i in 3:
		var gm: Material = [M.blue_light, M.red, M.white][i]
		k.cyl(gm, 0.11, 0.11, 1.4, Vector3(gx + i * 0.3, y + 0.9, zb - 0.5), Vector3.ZERO, 12); k.cyl(M.steel, 0.04, 0.04, 0.15, Vector3(gx + i * 0.3, y + 1.68, zb - 0.5), Vector3.ZERO, 8)
	for e in [-0.25, 0.85]: k.box(M.yellow, Vector3(0.04, 1.6, 0.04), Vector3(gx + e, y + 1.0, zb - 0.75))
	k.box(M.yellow, Vector3(1.14, 0.04, 0.04), Vector3(gx + 0.3, y + 1.2, zb - 0.75)); k.box(M.yellow, Vector3(1.14, 0.04, 0.04), Vector3(gx + 0.3, y + 0.6, zb - 0.75))
	k.box(_m(Color(0.75, 0.3, 0.05, 0.75)), Vector3(0.04, 1.8, 2.0), Vector3(sx0 - 1.3, y + 1.1, sz0 - 0.2))
	_plate(Vector3(sx0 + 0.5, y + 2.6, zb - 0.1), PI, 2.4, 0.5, M.red, "СВАРОЧНЫЙ ПОСТ · ОГНЕВЫЕ РАБОТЫ ПО НАРЯДУ-ДОПУСКУ", 0.15)
	_ext(Vector3(sx0 - 1.8, y + 0.2, zb - 0.4)); _ext(Vector3(sx0 - 2.05, y + 0.2, zb - 0.4))
	# домкрат, подставки, поддон с запчастями, ведро с ветошью
	k.box(M.red, Vector3(0.5, 0.25, 1.1), Vector3(o.x - 2.5, y + 0.33, o.z + 2.0)); k.cyl(M.steel, 0.02, 0.02, 1.1, Vector3(o.x - 2.5, y + 0.8, o.z + 2.7), Vector3(-0.7, 0, 0), 6)
	for i in 3: k.cyl(M.yellow, 0.1, 0.2, 0.6, Vector3(o.x - 1.2 + i * 0.5, y + 0.5, o.z + 2.4), Vector3.ZERO, 8)
	k.box(_m(Color(0.6, 0.48, 0.3)), Vector3(1.2, 0.14, 0.8), Vector3(o.x + 5.0, y + 0.27, o.z - 6.5)); k.box(M.steel, Vector3(0.9, 0.4, 0.6), Vector3(o.x + 5.0, y + 0.54, o.z - 6.5)); k.cyl(M.rubber, 0.35, 0.35, 0.25, Vector3(o.x + 6.1, y + 0.33, o.z - 6.5), Vector3.ZERO, 14)
	# кабинет старшего механика в северо-восточном углу: перегородки со стеклом, дверь, стол, стул, компьютер, шкаф
	var ax := x1 - 8.4; var az := zb - 5.2           # угол кабинета (x: ax..x1, z: az..zb)
	var pw := _m(Color(0.88, 0.9, 0.92))
	var gl := _m(Color(0.75, 0.88, 0.95, 0.22), 0.05); gl.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA   # прозрачное остекление — кабинет просматривается
	k.box(pw, Vector3(8.4, 1.0, 0.1), Vector3((ax + x1) / 2.0, y + 0.7, az)); k.box(gl, Vector3(8.4, 1.4, 0.06), Vector3((ax + x1) / 2.0, y + 1.9, az)); k.box(pw, Vector3(8.4, 0.4, 0.1), Vector3((ax + x1) / 2.0, y + 2.8, az))
	k.box(pw, Vector3(0.1, 1.0, 3.9), Vector3(ax, y + 0.7, az + 3.25)); k.box(gl, Vector3(0.06, 1.4, 3.9), Vector3(ax, y + 1.9, az + 3.25)); k.box(pw, Vector3(0.1, 2.8, 0.1), Vector3(ax, y + 1.6, az))
	k.box(pw, Vector3(0.1, 0.4, 5.2), Vector3(ax, y + 2.8, az + 2.6)); k.box(pw, Vector3(8.5, 0.08, 5.3), Vector3((ax + x1) / 2.0, y + 3.04, az + 2.6))
	k.box(_m(Color(0.4, 0.28, 0.18)), Vector3(0.9, 2.0, 0.05), Vector3(ax - 0.47, y + 1.2, az + 1.27))        # дверь открыта настежь (вдоль прохода, проём свободен)
	_plate(Vector3(ax - 0.06, y + 2.8, az + 2.9), -PI / 2, 3.6, 0.3, M.blue, "СТАРШИЙ МЕХАНИК · ОППЕРМАН В.В.", 0.15)   # над дверью, на стене со стороны бокса
	var dx := x1 - 2.4; var dz := az + 1.6
	k.box(_m(Color(0.72, 0.58, 0.4)), Vector3(1.6, 0.05, 0.8), Vector3(dx, y + 0.95, dz)); for e in [-0.75, 0.75]: k.box(_m(Color(0.66, 0.52, 0.36)), Vector3(0.05, 0.75, 0.75), Vector3(dx + e, y + 0.57, dz))
	_laptop(Vector3(dx - 0.2, y + 0.975, dz + 0.05), PI)        # крышка у дальнего края стола, экран обращён к сидящему (кресло с южной стороны)
	k.box(M.white, Vector3(0.3, 0.02, 0.21), Vector3(dx + 0.45, y + 0.99, dz - 0.05), Vector3(0, 0.2, 0)); k.cyl(M.red, 0.04, 0.035, 0.1, Vector3(dx + 0.6, y + 1.03, dz + 0.25), Vector3.ZERO, 10)   # бумаги, кружка
	_office_chair(Vector3(dx - 0.1, y + 0.2, dz - 0.8), 0.0)
	k.box(_m(Color(0.6, 0.62, 0.65)), Vector3(0.9, 1.9, 0.45), Vector3(x1 - 0.4, y + 1.17, az + 0.8), Vector3(0, PI / 2, 0))     # шкаф для документов
	k.box(M.red, Vector3(0.3, 0.3, 0.1), Vector3(ax + 0.12, y + 1.3, az + 4.4)); k.box(M.white, Vector3(0.2, 0.06, 0.02), Vector3(ax + 0.18, y + 1.3, az + 4.4))     # аптечка
	_lamp(Vector3((ax + x1) / 2.0, y + 2.6, az + 2.6), 1.6, 8.0, true)
	_office_erkabaev(x1, az, y, pw, gl)

## Кабинет инженера по планированию и учёту Еркабаева А.Е. — рядом с кабинетом старшего механика (общая перегородка),
## вдоль восточной стены: офисный стол, кресло, ноутбук, принтер, стеллажи с папками документации, доска с графиком ППР.
func _office_erkabaev(x1: float, zn: float, y: float, pw: Material, gl: Material) -> void:
	var xw := x1 - 6.2; var zs := zn - 5.0        # кабинет: x от xw до x1, z от zs до zn (zn — перегородка кабинета Оппермана)
	var xc := (xw + x1) / 2.0; var zc := (zs + zn) / 2.0
	# перегородки: южная и западная (с дверью), потолок
	k.box(pw, Vector3(6.2, 1.0, 0.1), Vector3(xc, y + 0.7, zs)); k.box(gl, Vector3(6.2, 1.4, 0.06), Vector3(xc, y + 1.9, zs)); k.box(pw, Vector3(6.2, 0.4, 0.1), Vector3(xc, y + 2.8, zs))
	k.box(pw, Vector3(0.1, 1.0, 3.8), Vector3(xw, y + 0.7, zs + 1.9)); k.box(gl, Vector3(0.06, 1.4, 3.8), Vector3(xw, y + 1.9, zs + 1.9)); k.box(pw, Vector3(0.1, 0.4, 5.0), Vector3(xw, y + 2.8, zc))
	k.box(pw, Vector3(0.1, 2.8, 0.1), Vector3(xw, y + 1.6, zs)); k.box(pw, Vector3(0.1, 2.8, 0.1), Vector3(xw, y + 1.6, zs + 3.8))
	k.box(pw, Vector3(6.3, 0.08, 5.1), Vector3(xc, y + 3.04, zc))
	k.box(_m(Color(0.4, 0.28, 0.18)), Vector3(0.9, 2.0, 0.05), Vector3(xw - 0.47, y + 1.2, zs + 3.83))        # дверь открыта настежь, проём свободен
	_plate(Vector3(xw - 0.06, y + 2.8, zs + 1.9), -PI / 2, 3.6, 0.3, M.blue, "ИНЖЕНЕР ПО ПЛАНИРОВАНИЮ И УЧЁТУ · ЕРКАБАЕВ А.Е.", 0.13)
	_lamp(Vector3(xc, y + 2.6, zc), 1.6, 8.0, true)
	k.box(_glow(Color(1, 0.98, 0.92), 1.0), Vector3(1.2, 0.04, 0.3), Vector3(xc, y + 2.98, zc))                                 # потолочный светильник
	var wood := _m(Color(0.74, 0.6, 0.42)); var wood_d := _m(Color(0.62, 0.48, 0.32)); var plast := _m(Color(0.16, 0.17, 0.19), 0.5)
	# офисный стол (Г-образный) у восточной стены, тумба с ящиками
	var dx := x1 - 1.0; var dz := zc
	k.box(wood, Vector3(0.8, 0.04, 2.0), Vector3(dx, y + 0.96, dz)); k.box(wood, Vector3(1.4, 0.04, 0.7), Vector3(dx - 1.0, y + 0.96, dz + 0.65))
	for e in [-0.98, 0.98]: k.box(wood_d, Vector3(0.76, 0.75, 0.04), Vector3(dx, y + 0.58, dz + e))
	k.box(wood_d, Vector3(0.04, 0.75, 0.66), Vector3(dx - 1.68, y + 0.58, dz + 0.65))
	k.box(wood_d, Vector3(0.5, 0.62, 0.55), Vector3(dx + 0.1, y + 0.52, dz - 0.6)); for d in 3: k.box(M.chrome, Vector3(0.02, 0.02, 0.2), Vector3(dx - 0.16, y + 0.35 + d * 0.19, dz - 0.6))
	# ноутбук (раскрыт, экран светится), мышь, телефон, лотки с бумагами, настольная лампа, кружка, ключи от УАЗ
	k.box(plast, Vector3(0.26, 0.018, 0.36), Vector3(dx - 0.05, y + 0.99, dz + 0.1)); k.box(plast, Vector3(0.016, 0.25, 0.36), Vector3(dx + 0.1, y + 1.11, dz + 0.1), Vector3(0, 0, -0.25))
	k.box(_glow(Color(0.55, 0.75, 1.0), 0.9), Vector3(0.004, 0.21, 0.32), Vector3(dx + 0.088, y + 1.11, dz + 0.1), Vector3(0, 0, -0.25))
	k.box(plast, Vector3(0.1, 0.03, 0.06), Vector3(dx - 0.1, y + 0.995, dz - 0.2))
	k.box(plast, Vector3(0.16, 0.06, 0.2), Vector3(dx + 0.15, y + 1.01, dz + 0.7)); k.box(plast, Vector3(0.05, 0.04, 0.2), Vector3(dx + 0.08, y + 1.06, dz + 0.7))
	for t in 3: k.box(_m(Color(0.25, 0.27, 0.3)), Vector3(0.25, 0.012, 0.33), Vector3(dx - 1.1, y + 1.0 + t * 0.07, dz + 0.7)); 
	for t in 3: k.box(M.white, Vector3(0.22, 0.03, 0.3), Vector3(dx - 1.1, y + 1.02 + t * 0.07, dz + 0.7))
	k.cyl(plast, 0.07, 0.09, 0.02, Vector3(dx + 0.2, y + 0.99, dz - 0.75), Vector3.ZERO, 12); k.cyl(M.chrome, 0.008, 0.008, 0.4, Vector3(dx + 0.2, y + 1.19, dz - 0.75), Vector3(0, 0, 0.2), 6)
	k.cyl(plast, 0.03, 0.07, 0.09, Vector3(dx + 0.11, y + 1.4, dz - 0.75), Vector3(0, 0, 1.0), 10)
	k.cyl(_m(Color(0.1, 0.35, 0.7)), 0.04, 0.035, 0.1, Vector3(dx - 0.2, y + 1.03, dz + 0.45), Vector3.ZERO, 10)
	k.box(M.chrome, Vector3(0.05, 0.006, 0.02), Vector3(dx - 0.25, y + 0.985, dz - 0.45)); k.box(plast, Vector3(0.03, 0.012, 0.04), Vector3(dx - 0.29, y + 0.988, dz - 0.45))
	# офисное кресло: пятилучевая база на роликах, газлифт, сиденье, спинка, подлокотники
	var cx := dx - 0.85; var cz := dz - 0.05
	for a5 in 5:
		var ang := a5 * TAU / 5.0
		k.box(plast, Vector3(0.3, 0.03, 0.05), Vector3(cx + cos(ang) * 0.15, y + 0.28, cz + sin(ang) * 0.15), Vector3(0, -ang, 0)); k.cyl(plast, 0.03, 0.03, 0.04, Vector3(cx + cos(ang) * 0.3, y + 0.23, cz + sin(ang) * 0.3), Vector3(PI / 2, 0, 0), 8)
	k.cyl(M.chrome, 0.025, 0.025, 0.3, Vector3(cx, y + 0.45, cz), Vector3.ZERO, 8)
	var cloth := _m(Color(0.12, 0.14, 0.2), 0.9)
	k.box(cloth, Vector3(0.5, 0.09, 0.5), Vector3(cx, y + 0.65, cz)); k.box(cloth, Vector3(0.08, 0.6, 0.46), Vector3(cx - 0.24, y + 1.02, cz), Vector3(0, 0, 0.12))
	for e in [-0.27, 0.27]:
		k.box(plast, Vector3(0.3, 0.03, 0.05), Vector3(cx, y + 0.86, cz + e)); k.box(plast, Vector3(0.03, 0.2, 0.03), Vector3(cx + 0.05, y + 0.76, cz + e))
	# принтер (МФУ) на тумбе у южной перегородки: корпус, лоток с бумагой, панель, пачки бумаги
	var px := xw + 1.0; var pz := zs + 0.5
	k.box(wood_d, Vector3(0.9, 0.7, 0.5), Vector3(px, y + 0.55, pz)); k.box(M.chrome, Vector3(0.2, 0.02, 0.02), Vector3(px, y + 0.7, pz + 0.26))
	k.box(_m(Color(0.9, 0.9, 0.88), 0.5), Vector3(0.5, 0.3, 0.42), Vector3(px, y + 1.05, pz)); k.box(plast, Vector3(0.5, 0.06, 0.42), Vector3(px, y + 1.23, pz)); k.box(plast, Vector3(0.52, 0.02, 0.44), Vector3(px, y + 0.91, pz))
	k.box(M.white, Vector3(0.3, 0.012, 0.22), Vector3(px, y + 1.0, pz + 0.3)); k.box(_glow(Color(0.3, 0.9, 0.5), 0.8), Vector3(0.06, 0.03, 0.005), Vector3(px + 0.18, y + 1.12, pz + 0.212))
	for r in 2: k.box(M.white, Vector3(0.22, 0.055, 0.3), Vector3(px + 0.55, y + 0.93 + r * 0.06, pz + 0.05)); 
	k.cyl(plast, 0.13, 0.11, 0.3, Vector3(px + 1.2, y + 0.35, pz + 0.05), Vector3.ZERO, 10)                                      # корзина для бумаг
	# стеллажи с папками документации вдоль северной перегородки: 2 секции по 4 полки, папки-регистраторы с корешками
	var folder_cols: Array = [M.blue, M.red, _m(Color(0.1, 0.45, 0.2)), _m(Color(0.15, 0.15, 0.17)), M.white, _m(Color(0.85, 0.65, 0.1))]
	for sec in 2:
		var sx := xw + 1.0 + sec * 1.5; var sz := zn - 0.28
		for e in [-0.6, 0.6]: k.box(wood, Vector3(0.03, 2.0, 0.34), Vector3(sx + e, y + 1.2, sz))
		k.box(wood_d, Vector3(1.2, 2.0, 0.02), Vector3(sx, y + 1.2, sz + 0.16))
		for sh in 5: k.box(wood, Vector3(1.2, 0.03, 0.34), Vector3(sx, y + 0.22 + sh * 0.49, sz))
		for sh in 4:
			var n := 9 if (sh + sec) % 2 == 0 else 7
			for f in n:
				var fc: Material = folder_cols[(f * 3 + sh + sec * 2) % folder_cols.size()]
				var lean := 0.0 if f < n - 1 or n == 9 else 0.22
				k.box(fc, Vector3(0.075, 0.32, 0.26), Vector3(sx - 0.5 + f * 0.085 + lean * 0.3, y + 0.4 + sh * 0.49, sz - 0.02), Vector3(0, 0, -lean))
				k.box(M.white, Vector3(0.05, 0.1, 0.004), Vector3(sx - 0.5 + f * 0.085 + lean * 0.3, y + 0.44 + sh * 0.49, sz - 0.152), Vector3(0, 0, -lean))   # ярлык на корешке
			if n == 7: k.box(_m(Color(0.72, 0.58, 0.4)), Vector3(0.3, 0.2, 0.24), Vector3(sx + 0.35, y + 0.34 + sh * 0.49, sz - 0.02))   # архивный короб
	_text("ППР · ТО · VHMS · Акты · Списание · Наряды", Vector3(xw + 1.75, y + 2.32, zn - 0.47), PI, 0.09, Color(0.2, 0.2, 0.2))
	# доска с графиком ППР на восточной стене над столом, календарь, вешалка с курткой
	var bw := x1 - 0.08
	k.box(M.white, Vector3(0.03, 0.9, 1.6), Vector3(bw, y + 2.0, dz)); k.box(M.steel_light, Vector3(0.035, 0.96, 1.66), Vector3(bw + 0.005, y + 2.0, dz))
	for r in 6:
		for c in 12:
			var cm: Material = [_m(Color(0.3, 0.7, 0.35)), _m(Color(0.95, 0.75, 0.2)), _m(Color(0.85, 0.3, 0.25)), M.white][(r * 5 + c * 3) % 4]
			k.box(cm, Vector3(0.006, 0.09, 0.1), Vector3(bw - 0.02, y + 1.68 + r * 0.12, dz - 0.66 + c * 0.12))
	_text("ГРАФИК ППР · ДЕКАБРЬ 2026", Vector3(bw - 0.03, y + 2.4, dz), -PI / 2, 0.07, Color(0.1, 0.1, 0.3))
	# напольная вешалка в углу у восточной стены: стойка, крючки, сигнальная куртка (не на стекле)
	var hx := x1 - 0.45; var hz := zs + 0.45
	k.cyl(plast, 0.22, 0.24, 0.03, Vector3(hx, y + 0.22, hz), Vector3.ZERO, 12); k.cyl(M.chrome, 0.02, 0.02, 1.75, Vector3(hx, y + 1.1, hz), Vector3.ZERO, 8)
	for a4 in 4: k.cyl(M.chrome, 0.008, 0.008, 0.16, Vector3(hx + cos(a4 * PI / 2) * 0.07, y + 1.9, hz + sin(a4 * PI / 2) * 0.07), Vector3(0, -a4 * PI / 2, PI / 2 - 0.4), 5)
	k.box(_m(Color(1.0, 0.45, 0.0), 0.9), Vector3(0.42, 0.7, 0.14), Vector3(hx - 0.02, y + 1.5, hz + 0.12)); k.box(_m(Color(0.9, 0.9, 0.3), 0.6), Vector3(0.43, 0.06, 0.145), Vector3(hx - 0.02, y + 1.45, hz + 0.12))   # сигнальная куртка

# ============================== Мойка ==============================
func _wash(o: Vector3) -> void:
	var y := _y(o.x, o.z)
	k.box(M.grey, Vector3(16, 0.3, 14), Vector3(o.x, y + 0.15, o.z))
	for sx in [-1.0, 1.0]:
		k.box(M.grey, Vector3(0.5, 3.0, 14), Vector3(o.x + sx * 7.8, y + 1.5, o.z)); k.box(M.blue, Vector3(0.3, 5.4, 14), Vector3(o.x + sx * 7.85, y + 5.7, o.z))
		for sz in [-1.0, 1.0]: k.box(M.steel, Vector3(0.35, 8.4, 0.35), Vector3(o.x + sx * 7.8, y + 4.2, o.z + sz * 6.8))
		k.box(M.yellow, Vector3(0.25, 0.3, 13.0), Vector3(o.x + sx * 3.4, y + 0.4, o.z))               # направляющие колёс
	k.box(M.blue, Vector3(16.4, 0.3, 14.4), Vector3(o.x, y + 8.5, o.z))
	# моечная рамка с форсунками, сливные лотки с решётками, лужа
	for sz in [-3.0, 3.0]:
		for sx in [-6.8, 6.8]: k.cyl(M.steel_light, 0.06, 0.06, 7.6, Vector3(o.x + sx, y + 4.0, o.z + sz), Vector3.ZERO, 8)
		k.cyl(M.steel_light, 0.06, 0.06, 13.6, Vector3(o.x, y + 7.8, o.z + sz), Vector3(0, 0, PI / 2), 8)
		for n in 9: k.cyl(M.chrome, 0.03, 0.05, 0.15, Vector3(o.x - 6.0 + n * 1.5, y + 7.68, o.z + sz), Vector3.ZERO, 6)
		for sx in [-6.8, 6.8]:
			for n in 5: k.cyl(M.chrome, 0.03, 0.05, 0.15, Vector3(o.x + sx * 0.985, y + 1.5 + n * 1.3, o.z + sz), Vector3(0, 0, PI / 2), 6)
	for sz in [-5.0, 0.0, 5.0]:
		k.box(M.dark_grey, Vector3(13.0, 0.04, 0.5), Vector3(o.x, y + 0.325, o.z + sz))
		for g in 26: k.box(M.steel, Vector3(0.05, 0.05, 0.5), Vector3(o.x - 6.25 + g * 0.5, y + 0.35, o.z + sz))
	var water := _m(Color(0.35, 0.45, 0.55, 0.55), 0.02); water.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	k.cyl(water, 1.8, 1.8, 0.01, Vector3(o.x + 1.0, y + 0.33, o.z - 2.5), Vector3.ZERO, 20); k.cyl(water, 1.4, 1.4, 0.01, Vector3(o.x - 2.5, y + 0.33, o.z + 2.7), Vector3.ZERO, 16)
	# насосная станция высокого давления, бак оборотной воды, катушки шлангов с пистолетами
	var px := o.x + 9.6
	k.box(M.blue, Vector3(1.4, 1.3, 2.2), Vector3(px, y + 0.8, o.z - 3.0)); k.box(M.black_paint, Vector3(0.02, 0.4, 0.5), Vector3(px - 0.71, y + 1.1, o.z - 3.0)); k.cyl(M.dark_grey, 0.25, 0.25, 0.6, Vector3(px, y + 1.6, o.z - 2.5), Vector3(PI / 2, 0, 0), 12)
	k.cyl(_m(Color(0.85, 0.88, 0.9)), 1.1, 1.1, 2.6, Vector3(px + 0.3, y + 1.45, o.z + 2.0), Vector3.ZERO, 20); for h in [0.6, 1.4, 2.2]: k.cyl(M.steel, 1.12, 1.12, 0.06, Vector3(px + 0.3, y + 0.15 + h, o.z + 2.0), Vector3.ZERO, 20)
	_text("ОБОРОТНАЯ ВОДА 10 м³", Vector3(px + 0.3, y + 1.6, o.z + 0.88), PI, 0.18, Color(0.1, 0.2, 0.5))
	for sx in [-1.0, 1.0]:
		k.cyl(M.orange, 0.3, 0.3, 0.15, Vector3(o.x + sx * 7.45, y + 2.0, o.z - 5.5), Vector3(0, 0, PI / 2), 14)
		k.tube(M.hose, [Vector3(o.x + sx * 7.4, y + 1.75, o.z - 5.5), Vector3(o.x + sx * 7.1, y + 0.4, o.z - 5.2), Vector3(o.x + sx * 6.6, y + 0.36, o.z - 4.2), Vector3(o.x + sx * 6.9, y + 0.9, o.z - 3.6)], 0.025, 6)
		k.cyl(M.chrome, 0.015, 0.015, 0.9, Vector3(o.x + sx * 6.9, y + 1.3, o.z - 3.5), Vector3(0.3, 0, 0), 6)
	for sz in [-7.21, 7.21]: _text("МОЙКА ТЕХНИКИ", Vector3(o.x, y + 8.5, o.z + sz), 0.0 if sz > 0 else PI, 0.55, Color.WHITE)
	_plate(Vector3(o.x - 7.5, y + 2.2, o.z - 7.3), PI, 1.6, 0.5, M.yellow, "СКОРОСТЬ 5 км/ч\nВысокое давление!", 0.15, Color.BLACK)
	_lamp(Vector3(o.x, y + 7.5, o.z), 1.8, 16.0)

# ============================== Шиномонтаж ==============================
func _tyre(o: Vector3) -> void:
	var y := _y(o.x, o.z)
	k.box(M.grey, Vector3(14, 0.3, 12), Vector3(o.x, y + 0.15, o.z))
	# мастерская-контейнер: ворота, окно, вывеска
	var cz := o.z + 4.2
	k.box(M.blue, Vector3(6.0, 2.6, 2.44), Vector3(o.x - 3.5, y + 1.6, cz)); k.box(M.dark_grey, Vector3(6.1, 0.12, 2.5), Vector3(o.x - 3.5, y + 2.96, cz))
	for r in 12: k.box(M.blue_light, Vector3(0.06, 2.4, 0.03), Vector3(o.x - 6.3 + r * 0.5, y + 1.6, cz - 1.235))
	k.box(M.dark_grey, Vector3(2.2, 2.2, 0.05), Vector3(o.x - 2.2, y + 1.4, cz - 1.24)); k.box(M.glass, Vector3(1.0, 0.7, 0.05), Vector3(o.x - 5.2, y + 1.9, cz - 1.24))
	_plate(Vector3(o.x - 3.5, y + 3.3, cz - 1.2), PI, 5.6, 0.55, M.yellow, "ШИНОМОНТАЖНЫЙ УЧАСТОК", 0.3, Color.BLACK)
	# шины КГШ 27.00R49: штабель, стеллаж-ложемент, новые в упаковке
	for i in 3: k.cyl(M.rubber, 1.35, 1.35, 0.75, Vector3(o.x + 4.4, y + 0.68 + i * 0.77, o.z + 3.6), Vector3.ZERO, 24)
	for i in 3: k.cyl(M.dark_grey, 0.62, 0.62, 0.77, Vector3(o.x + 4.4, y + 0.68 + i * 0.77, o.z + 3.6), Vector3.ZERO, 16)
	for i in 3:
		var tx := o.x + 0.6 + i * 1.0
		k.cyl(M.rubber, 1.35, 1.35, 0.75, Vector3(tx, y + 1.75, o.z + 4.6), Vector3(0, 0, PI / 2), 24); k.cyl(M.yellow, 0.6, 0.6, 0.78, Vector3(tx, y + 1.75, o.z + 4.6), Vector3(0, 0, PI / 2), 14)
	k.box(M.steel, Vector3(3.6, 0.15, 0.2), Vector3(o.x + 1.6, y + 0.4, o.z + 3.6)); k.box(M.steel, Vector3(3.6, 0.15, 0.2), Vector3(o.x + 1.6, y + 0.4, o.z + 5.6))
	# клеть безопасности для накачки, компрессор, манипулятор-захват, домкрат 100 т, ящик с инструментом
	var gx := o.x + 3.6; var gz := o.z - 2.6
	for sx in [-1.7, 1.7]:
		for sz in [-0.7, 0.7]: k.box(M.yellow, Vector3(0.1, 3.2, 0.1), Vector3(gx + sx, y + 1.9, gz + sz))
	for h in [0.6, 1.4, 2.2, 3.0, 3.5]:
		for sz in [-0.7, 0.7]: k.box(M.yellow, Vector3(3.4, 0.08, 0.08), Vector3(gx, y + h, gz + sz))
	k.cyl(M.rubber, 1.35, 1.35, 0.75, Vector3(gx, y + 1.67, gz), Vector3(PI / 2, 0, 0), 24); k.cyl(M.yellow, 0.6, 0.6, 0.78, Vector3(gx, y + 1.67, gz), Vector3(PI / 2, 0, 0), 14)
	_plate(Vector3(gx, y + 3.9, gz - 0.72), PI, 3.2, 0.45, M.red, "НАКАЧКА ШИН — ТОЛЬКО В КЛЕТИ", 0.2)
	k.cyl(M.blue, 0.4, 0.4, 1.5, Vector3(o.x - 0.5, y + 0.85, o.z - 4.6), Vector3(0, 0, PI / 2), 16); k.box(M.dark_grey, Vector3(0.6, 0.5, 0.45), Vector3(o.x - 0.5, y + 1.5, o.z - 4.6))
	k.tube(M.hose, [Vector3(o.x + 0.2, y + 1.0, o.z - 4.6), Vector3(o.x + 1.2, y + 0.36, o.z - 4.0), Vector3(o.x + 2.4, y + 0.36, o.z - 3.4), Vector3(gx - 1.0, y + 1.2, gz)], 0.02, 6)
	k.box(M.orange, Vector3(0.9, 0.5, 0.9), Vector3(o.x - 4.2, y + 0.55, o.z - 3.2)); k.cyl(M.chrome, 0.12, 0.12, 0.6, Vector3(o.x - 4.2, y + 1.1, o.z - 3.2), Vector3.ZERO, 12)
	k.box(M.red, Vector3(1.2, 0.6, 0.6), Vector3(o.x - 5.6, y + 0.6, o.z - 1.0)); k.box(M.steel, Vector3(0.9, 0.04, 0.06), Vector3(o.x - 5.6, y + 0.94, o.z - 1.0))
	k.cyl(M.steel, 0.03, 0.03, 1.8, Vector3(o.x - 5.0, y + 0.4, o.z - 4.5), Vector3(0, 0.4, PI / 2), 6)   # монтажная лопатка
	_lamp(Vector3(o.x, y + 4.5, o.z), 1.5, 14.0)

# ============================== Склад ТМЦ и ГСМ (оснащение) ==============================
func _store(o: Vector3) -> void:
	var y := _y(o.x, o.z) + 0.2
	# освещение: подвесные светильники, свет горит постоянно
	for x in [-10.0, 0.0, 10.0]:
		k.cyl(M.steel, 0.01, 0.01, 0.8, Vector3(o.x + x, y + 6.3, o.z), Vector3.ZERO, 4); k.cyl(M.dark_grey, 0.12, 0.3, 0.25, Vector3(o.x + x, y + 5.8, o.z), Vector3.ZERO, 12)
		k.cyl(_glow(Color(1, 0.97, 0.9), 1.2), 0.26, 0.26, 0.02, Vector3(o.x + x, y + 5.67, o.z), Vector3.ZERO, 12)
		_lamp(Vector3(o.x + x, y + 5.2, o.z), 2.4, 18.0, true)
	# разметка проходов между стеллажами и зоны погрузки у ворот
	for z in [3.5, -0.5]: k.box(M.yellow, Vector3(17.0, 0.02, 0.1), Vector3(o.x - 6.0, y + 0.035, o.z + z))
	k.box(M.yellow, Vector3(12.0, 0.02, 0.1), Vector3(o.x, y + 0.035, o.z - 4.2)); for sx in [-6.0, 6.0]: k.box(M.yellow, Vector3(0.1, 0.02, 3.8), Vector3(o.x + sx, y + 0.035, o.z - 6.1))
	# поддон-уловитель под бочками масел, знак «не курить»
	k.box(M.yellow, Vector3(8.0, 0.06, 9.6), Vector3(o.x + 9.25, y + 0.045, o.z + 2.2)); for sx in [-4.0, 4.0]: k.box(M.yellow, Vector3(0.1, 0.18, 9.6), Vector3(o.x + 9.25 + sx, y + 0.09, o.z + 2.2))
	for sz in [-4.8, 4.8]: k.box(M.yellow, Vector3(8.1, 0.18, 0.1), Vector3(o.x + 9.25, y + 0.09, o.z + 2.2 + sz))
	_plate(Vector3(o.x + 15.9, y + 3.2, o.z + 2.0), -PI / 2, 3.0, 0.7, M.red, "ГСМ · ОГНЕОПАСНО
Курить запрещено", 0.24)
	# пост кладовщика у ворот: стойка выдачи с окном, стол, компьютер, шкаф с документами
	var bx := o.x + 12.5; var bz := o.z - 6.2
	var pw := _m(Color(0.88, 0.9, 0.92)); var gl := _m(Color(0.75, 0.88, 0.95, 0.22), 0.05); gl.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	k.box(pw, Vector3(0.1, 1.05, 3.4), Vector3(bx - 3.3, y + 0.52, bz)); k.box(gl, Vector3(0.05, 1.3, 3.4), Vector3(bx - 3.3, y + 1.7, bz)); k.box(pw, Vector3(0.1, 0.3, 3.4), Vector3(bx - 3.3, y + 2.5, bz))
	k.box(pw, Vector3(6.7, 1.05, 0.1), Vector3(bx + 0.05, y + 0.52, bz + 1.7)); k.box(gl, Vector3(6.7, 1.3, 0.05), Vector3(bx + 0.05, y + 1.7, bz + 1.7)); k.box(pw, Vector3(6.7, 0.3, 0.1), Vector3(bx + 0.05, y + 2.5, bz + 1.7))
	k.box(_m(Color(0.7, 0.56, 0.38)), Vector3(0.5, 0.05, 1.6), Vector3(bx - 3.3, y + 1.07, bz - 0.4))                    # прилавок выдачи
	_plate(Vector3(bx - 3.37, y + 2.5, bz), -PI / 2, 3.0, 0.28, M.blue, "ВЫДАЧА ТМЦ — ПО ТРЕБОВАНИЮ", 0.15)
	k.box(_m(Color(0.72, 0.58, 0.4)), Vector3(1.6, 0.05, 0.8), Vector3(bx, y + 0.78, bz - 0.9)); for e in [-0.75, 0.75]: k.box(_m(Color(0.66, 0.52, 0.36)), Vector3(0.05, 0.76, 0.75), Vector3(bx + e, y + 0.38, bz - 0.9))
	k.box(M.black_paint, Vector3(0.55, 0.34, 0.03), Vector3(bx + 0.1, y + 1.08, bz - 1.15)); k.box(M.dark_grey, Vector3(0.42, 0.02, 0.14), Vector3(bx + 0.1, y + 0.82, bz - 0.8)); k.box(M.white, Vector3(0.3, 0.02, 0.21), Vector3(bx - 0.5, y + 0.82, bz - 0.85), Vector3(0, 0.3, 0))
	k.box(M.dark_grey, Vector3(0.5, 0.08, 0.5), Vector3(bx + 0.1, y + 0.48, bz - 0.1)); k.box(M.dark_grey, Vector3(0.5, 0.6, 0.07), Vector3(bx + 0.1, y + 0.8, bz + 0.15)); k.cyl(M.chrome, 0.03, 0.03, 0.42, Vector3(bx + 0.1, y + 0.24, bz - 0.1), Vector3.ZERO, 8)
	k.box(_m(Color(0.6, 0.62, 0.65)), Vector3(1.0, 1.9, 0.45), Vector3(bx + 2.6, y + 0.95, bz - 1.4))
	for f in 6: k.box([M.blue, M.red, M.white][f % 3], Vector3(0.07, 0.3, 0.24), Vector3(bx + 2.25 + f * 0.09, y + 1.45, bz - 1.2))   # папки с накладными
	# зона комплектации: напольные весы, поддоны с коробками, гидравлическая тележка, стремянка
	k.box(M.steel, Vector3(1.2, 0.08, 1.2), Vector3(o.x + 1.2, y + 0.04, o.z - 3.4)); k.box(M.steel, Vector3(0.06, 1.1, 0.06), Vector3(o.x + 1.8, y + 0.55, o.z - 2.85)); k.box(M.black_paint, Vector3(0.3, 0.2, 0.06), Vector3(o.x + 1.8, y + 1.15, o.z - 2.85))
	var wood := _m(Color(0.62, 0.5, 0.32)); var card := _m(Color(0.72, 0.58, 0.4))
	for pi in 3:
		var px := o.x - 4.0 + pi * 2.0; var pz := o.z - 6.4
		k.box(wood, Vector3(1.2, 0.14, 0.8), Vector3(px, y + 0.07, pz))
		for b in 4 - pi: k.box(card, Vector3(0.55, 0.4, 0.38), Vector3(px - 0.29 + (b % 2) * 0.58, y + 0.34 + (b / 2) * 0.41, pz))
	var tx := o.x - 1.0; var tz := o.z - 2.2
	for sx in [-0.22, 0.22]: k.box(M.red, Vector3(0.16, 0.06, 1.15), Vector3(tx + sx, y + 0.09, tz))
	k.box(M.red, Vector3(0.6, 0.35, 0.25), Vector3(tx, y + 0.25, tz + 0.7)); k.cyl(M.black_paint, 0.02, 0.02, 1.1, Vector3(tx, y + 0.85, tz + 0.85), Vector3(0.25, 0, 0), 6); k.box(M.black_paint, Vector3(0.4, 0.04, 0.04), Vector3(tx, y + 1.38, tz + 0.99))
	for sx in [-0.25, 0.25]:
		k.box(M.steel_light, Vector3(0.04, 2.0, 0.04), Vector3(o.x - 15.2 + sx, y + 1.0, o.z - 4.0), Vector3(0.2, 0, 0)); k.box(M.steel_light, Vector3(0.04, 2.0, 0.04), Vector3(o.x - 15.2 + sx, y + 1.0, o.z - 4.9), Vector3(-0.2, 0, 0))
	for st in 5: k.box(M.steel_light, Vector3(0.5, 0.03, 0.12), Vector3(o.x - 15.2, y + 0.3 + st * 0.35, o.z - 4.05 - st * 0.07))
	# пожарный щит у ворот, огнетушители, аптечка
	var fx := o.x - 15.85; var fz := o.z - 6.0
	k.box(M.red, Vector3(0.05, 1.2, 1.5), Vector3(fx, y + 1.6, fz)); k.cyl(M.red, 0.13, 0.1, 0.28, Vector3(fx + 0.12, y + 1.7, fz + 0.4), Vector3.ZERO, 10)
	k.box(M.steel, Vector3(0.03, 0.9, 0.05), Vector3(fx + 0.06, y + 1.6, fz - 0.3), Vector3(0.3, 0, 0)); k.box(M.steel, Vector3(0.03, 0.9, 0.05), Vector3(fx + 0.06, y + 1.6, fz), Vector3(-0.3, 0, 0))
	_ext(Vector3(fx + 0.25, y, fz - 0.9)); _ext(Vector3(fx + 0.25, y, fz - 1.15))
