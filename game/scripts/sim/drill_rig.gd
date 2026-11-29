class_name DrillRig
extends AuxVehicle
## Буровой станок Epiroc DML HP (обслуживание и бурение — подрядчик ТОО «Ken Group»)
## (вращательно-ударное бурение взрывных скважин Ø 150–270 мм, глубина до 53 м,
## дизель CAT C27 597 кВт, компрессор высокого давления — исполнение HP). Габариты и масса в игре — оценка.
## Гусеничный ход, кабина спереди слева, машинное отделение с компрессором сзади, пылеуловитель, кассета штанг,
## 3 выносные гидроопоры, мачта: лёжа на раме при переезде, вертикально при бурении.

var mast: Node3D
var head: Node3D
var rod: Node3D
var jacks: Array = []
var holes_done := 0
var drilling := false

static func make(no: String) -> DrillRig:
	var d := DrillRig.new()
	d.number = no; d.model_name = "Epiroc DML HP"; d.kind = "drill"; d.kind_name = "Буровой станок"
	d.fuel_cap = 1500.0; d.fuel = 1200.0; d.dims = Vector3(5.0, 4.5, 11.0); d.wheelbase = 6.0; d.priority = 3
	d._build()
	return d

func _m(c: Color, r := 0.6, met := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = r; m.metallic = met; return m

func _build() -> void:
	var k := Kit.new()
	var yel := _m(Color(0.98, 0.76, 0.05), 0.5); var dark := _m(Color(0.13, 0.13, 0.14), 0.7, 0.3); var steel := _m(Color(0.45, 0.46, 0.48), 0.4, 0.7)
	var glass := _m(Color(0.25, 0.35, 0.42), 0.1, 0.3); var grey := _m(Color(0.55, 0.56, 0.58), 0.6, 0.4); var red := _m(Color(0.75, 0.1, 0.06), 0.5)
	# гусеничный ход: рамы, башмаки, звёздочки, ленивцы, катки
	for sx in [-1.95, 1.95]:
		k.box(dark, Vector3(0.9, 1.0, 7.2), Vector3(sx, 0.55, 0))
		for i in 30: k.box(dark, Vector3(0.95, 0.08, 0.2), Vector3(sx, 1.07, -3.6 + i * 0.245))
		for z in [-3.4, 3.4]: k.cyl(steel, 0.52, 0.52, 0.7, Vector3(sx, 0.55, z), Vector3(0, 0, PI / 2), 14)
		for i in 6: k.cyl(steel, 0.22, 0.22, 0.6, Vector3(sx, 0.25, -2.5 + i * 1.0), Vector3(0, 0, PI / 2), 10)
	# рама-платформа и площадки с перилами
	k.box(yel, Vector3(4.6, 0.5, 9.6), Vector3(0, 1.35, 0.4))
	for sx in [-2.3, 2.3]: k.box(steel, Vector3(0.05, 1.0, 9.4), Vector3(sx, 2.1, 0.4))
	# машинное отделение (двигатель CAT C27, компрессор HP), жалюзи, выхлоп
	k.box(yel, Vector3(4.2, 2.6, 4.6), Vector3(0, 2.9, -2.4))
	for sx in [-1.0, 1.0]:
		for i in 7: k.box(dark, Vector3(0.03, 0.06, 1.8), Vector3(sx * 2.11, 2.2 + i * 0.22, -3.2))
		k.box(_m(Color(0.95, 0.72, 0.04), 0.5), Vector3(0.03, 1.8, 1.2), Vector3(sx * 2.11, 2.9, -1.2))
	k.box(dark, Vector3(3.6, 1.6, 0.06), Vector3(0, 2.9, -4.73))                                   # радиатор
	k.cyl(dark, 0.14, 0.14, 1.4, Vector3(0.9, 4.9, -1.6)); k.cyl(dark, 0.14, 0.14, 1.4, Vector3(1.3, 4.9, -1.6))
	# пылеуловитель и топливный бак
	k.box(grey, Vector3(1.2, 1.8, 1.4), Vector3(1.55, 2.5, 1.6)); k.cyl(grey, 0.3, 0.3, 0.8, Vector3(1.55, 3.6, 1.6))
	k.box(yel, Vector3(1.0, 1.0, 2.0), Vector3(-1.7, 2.1, 0.2))
	# кабина спереди слева: стёкла, козырёк, лестница
	k.box(yel, Vector3(2.0, 2.3, 2.1), Vector3(-1.2, 2.75, 3.6))
	k.box(glass, Vector3(1.9, 1.3, 0.06), Vector3(-1.2, 3.1, 4.67)); k.box(glass, Vector3(0.06, 1.3, 1.8), Vector3(-2.21, 3.1, 3.6)); k.box(glass, Vector3(0.06, 1.3, 1.8), Vector3(-0.19, 3.1, 3.6))
	k.box(yel, Vector3(2.3, 0.1, 2.4), Vector3(-1.2, 3.97, 3.65))
	for i in 5: k.box(steel, Vector3(0.6, 0.04, 0.2), Vector3(-2.6, 0.4 + i * 0.32, 2.4))
	k.box(red, Vector3(0.25, 0.25, 0.06), Vector3(-0.7, 3.3, 4.7))   # проблесковый маячок/знак
	k.build(self)
	# выносные гидроопоры (2 сзади, 1 спереди)
	for p in [Vector3(-2.0, 1.2, -4.4), Vector3(2.0, 1.2, -4.4), Vector3(0.0, 1.2, 5.0)]:
		var j := Node3D.new(); j.position = p; add_child(j); jacks.append(j)
		var kj := Kit.new(); kj.cyl(yel, 0.18, 0.18, 1.2, Vector3(0, 0.2, 0)); kj.cyl(steel, 0.12, 0.12, 1.0, Vector3(0, -0.6, 0)); kj.box(dark, Vector3(0.7, 0.1, 0.7), Vector3(0, -1.1, 0)); kj.build(j)
	# мачта (решётчатая) — шарнир спереди; при переезде лежит назад над рамой
	mast = Node3D.new(); mast.position = Vector3(0.6, 1.8, 4.3); add_child(mast)
	var km := Kit.new()
	for sx in [-0.45, 0.45]:
		for sz in [-0.35, 0.35]: km.box(yel, Vector3(0.16, 15.0, 0.16), Vector3(sx, 7.5, sz))
	for i in 15:
		km.box(yel, Vector3(0.9, 0.08, 0.08), Vector3(0, 0.6 + i * 1.0, -0.35)); km.box(yel, Vector3(0.9, 0.08, 0.08), Vector3(0, 0.6 + i * 1.0, 0.35))
		km.box(yel, Vector3(0.08, 0.08, 0.7), Vector3(-0.45, 0.6 + i * 1.0, 0)); km.box(yel, Vector3(0.08, 0.08, 0.7), Vector3(0.45, 0.6 + i * 1.0, 0))
	km.box(yel, Vector3(1.1, 0.5, 1.0), Vector3(0, 15.1, 0))                                         # кронблок
	km.cyl(steel, 0.35, 0.35, 2.4, Vector3(-0.85, 6.0, 0), Vector3.ZERO, 10)                          # кассета штанг
	km.build(mast)
	head = Node3D.new(); head.position = Vector3(0, 13.5, 0); mast.add_child(head)
	var kh := Kit.new(); kh.box(dark, Vector3(0.8, 1.0, 0.8), Vector3(0, 0, 0)); kh.cyl(red, 0.25, 0.25, 0.4, Vector3(0, 0.7, 0)); kh.build(head)
	rod = Node3D.new(); head.add_child(rod)
	var kr := Kit.new(); kr.cyl(steel, 0.11, 0.11, 13.0, Vector3(0, -7.0, 0), Vector3.ZERO, 8); kr.build(rod)
	mast.rotation.x = -PI / 2.0     # транспортное положение
	for side in [1.0, -1.0]:
		var lab := Label3D.new(); lab.text = "Epiroc DML HP   " + number; lab.font_size = 72; lab.pixel_size = 0.004; lab.modulate = Color(0.1, 0.1, 0.1)
		lab.position = Vector3(side * 2.13, 3.9, -2.4); lab.rotation.y = side * PI / 2.0; add_child(lab)
	# логотип подрядчика ТОО «Ken Group» на бортах машинного отделения
	var tex: Texture2D = load("res://assets/logo_ken.jpg") if ResourceLoader.exists("res://assets/logo_ken.jpg") else null
	if tex:
		for side in [1.0, -1.0]:
			var sp := Sprite3D.new(); sp.texture = tex; sp.pixel_size = 0.0055; sp.position = Vector3(side * 2.12, 2.9, -3.0); sp.rotation.y = side * PI / 2.0
			sp.shaded = true; add_child(sp)
	_col(Vector3(4.6, 4.0, 10.0), Vector3(0, 2.0, 0.4))

func _process(_dt: float) -> void:
	if drilling: rod.rotate_y(_dt * 6.0)

## Установка на скважину: опоры вниз, мачта вверх
func set_up() -> void:
	for j in jacks: create_tween().tween_property(j, "position:y", 0.2, 6.0)
	var tw := create_tween(); tw.tween_property(mast, "rotation:x", 0.0, 40.0).set_trans(Tween.TRANS_SINE)
	await tw.finished

## Перевод в транспортное положение
func stow() -> void:
	var tw := create_tween(); tw.tween_property(mast, "rotation:x", -PI / 2.0, 40.0).set_trans(Tween.TRANS_SINE)
	await tw.finished
	for j in jacks: create_tween().tween_property(j, "position:y", 1.2, 6.0)
	await get_tree().create_timer(6.0, false).timeout

## Бурение одной скважины: вращатель идёт вниз по мачте, пыль у устья, подъём; остаётся конус буровой мелочи
func drill_hole(depth := 13.5) -> void:
	drilling = true; status_text = "Бурение скважины №%d (Ø 250 мм, %.1f м)" % [holes_done + 1, depth]
	var dur := depth / 2.3 * 60.0
	var tw := create_tween(); tw.tween_property(head, "position:y", 1.2, dur)
	var t := 0.0
	var collar := global_transform * Vector3(0.6, 0.0, 4.3)
	while t < dur:
		G.world.fx.dust(collar + Vector3(0, 0.6, 0), 4, 1.2)
		await get_tree().create_timer(3.0, false).timeout; t += 3.0
	var tw2 := create_tween(); tw2.tween_property(head, "position:y", 13.5, 90.0)
	await tw2.finished
	drilling = false; holes_done += 1
	var kc := Kit.new(); kc.cyl(Kit.mats().rock, 0.08, 0.7, 0.35, Vector3(collar.x, G.world.terrain.height_at(collar.x, collar.z) + 0.17, collar.z), Vector3.ZERO, 10)
	kc.build(get_parent())
