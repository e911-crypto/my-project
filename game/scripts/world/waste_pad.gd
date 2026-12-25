class_name WastePad
extends RefCounted
## Площадка временного накопления отходов у РМУ: бетонная плита с бортиком и пандусом, навес из профлиста, стальные контейнеры 1,1 м³ с крышками на колёсах — под каждый вид отхода,
## горизонтальный бак отработанного масла 5 м³ на опорах в поддоне, бочки на паллете, ящик с сорбентом, огнетушители, таблички. Наполнение видно: у контейнеров открыта половина крышки, у бака — мерное стекло.
const HX := 11.0; const HZ := 4.0; const TOP := 0.25      # половина плиты и её верх
const INK := Color(0.05, 0.05, 0.05)

static func _t(p: Node3D, text: String, pos: Vector3, rot: float, h: float, col := INK, w := 0.0, lines := false) -> Label3D:
	var l := Label3D.new(); l.text = text; l.font_size = 96; l.pixel_size = h / 96.0; l.modulate = col; l.outline_size = 0; l.position = pos; l.rotation.y = rot; l.double_sided = false; l.shaded = true; l.alpha_cut = Label3D.ALPHA_CUT_OPAQUE_PREPASS; l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if w > 0.0: l.width = w / l.pixel_size; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if lines else TextServer.AUTOWRAP_OFF
	p.add_child(l); return l

static func build(par: Node3D, o: Vector3) -> void:
	var k := Kit.new(); var P := func(n: String) -> Material: return TownProps.mat(n)
	var con: Material = P.call("concrete"); var st: Material = P.call("steel"); var zn: Material = P.call("zinc"); var y := o + Vector3(0, TOP, 0)
	# плита с фаской, бортик 12 см с трёх сторон, спереди пандус
	k.profile(con, PackedVector2Array([Vector2(-HZ, -0.35), Vector2(HZ, -0.35), Vector2(HZ, TOP), Vector2(-HZ, TOP)]), HX * 2.0, 0.0, 0.03, Transform3D(Basis(Vector3.UP, PI / 2) * Basis(Vector3.UP, -PI / 2), o))
	for sx: float in [-1.0, 1.0]: k.box(con, Vector3(0.16, 0.14, HZ * 2.0), y + Vector3(sx * (HX - 0.08), 0.07, 0))
	k.box(con, Vector3(HX * 2.0, 0.14, 0.16), y + Vector3(0, 0.07, HZ - 0.08)); for q: Array in [[-7.6, 6.4], [5.6, 10.6]]: k.box(con, Vector3(q[1], 0.14, 0.16), y + Vector3(q[0], 0.07, -HZ + 0.08))
	k.box(con, Vector3(4.6, 0.05, 2.1), o + Vector3(-1.95, 0.115, -HZ - 0.98), Vector3(-0.128, 0, 0))
	# навес: шесть стоек, прогоны, односкатная кровля
	var hf := 3.5; var hb := 2.75
	for i in 4:
		var x := -HX + 0.35 + i * (HX * 2.0 - 0.7) / 3.0
		for q: Array in [[-HZ + 0.35, hf], [HZ - 0.30, hb]]: k.box(st, Vector3(0.10, q[1], 0.10), y + Vector3(x, q[1] * 0.5, q[0])); k.box(st, Vector3(0.24, 0.014, 0.24), y + Vector3(x, 0.007, q[0])); for b: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]: k.cyl(zn, 0.011, 0.011, 0.03, y + Vector3(x + b.x * 0.085, 0.025, q[0] + b.y * 0.085), Vector3.ZERO, 6)
		var a := y + Vector3(x, hf + 0.05, -HZ - 0.25); var b2 := y + Vector3(x, hb - 0.03, HZ + 0.25); var L := a.distance_to(b2); var an := atan2(a.y - b2.y, b2.z - a.z); k.box(st, Vector3(0.08, 0.14, L), (a + b2) * 0.5, Vector3(an, 0, 0))
	for i in 6: var t := i / 5.0; k.box(st, Vector3(HX * 2.0 + 0.5, 0.06, 0.05), y + Vector3(0, lerpf(hf + 0.15, hb + 0.07, t), lerpf(-HZ - 0.2, HZ + 0.2, t)))
	var ra := y + Vector3(0, hf + 0.215, -HZ - 0.35); var rb := y + Vector3(0, hb + 0.10, HZ + 0.35); var v := rb - ra
	Cladding.sheet(par, TexLib.facade(Color(0.16, 0.26, 0.42), 1), (ra + rb) * 0.5, Vector3.RIGHT, v.normalized(), HX * 2.0 + 0.7, v.length())
	k.box(P.call("sheet_blue"), Vector3(HX * 2.0 + 0.7, 0.20, 0.02), y + Vector3(0, hf + 0.12, -HZ - 0.37))
	# водосток с кровли — сзади
	k.box(zn, Vector3(HX * 2.0 + 0.7, 0.012, 0.12), y + Vector3(0, hb - 0.02, HZ + 0.42)); for q: float in [-0.06, 0.06]: k.box(zn, Vector3(HX * 2.0 + 0.7, 0.09, 0.008), y + Vector3(0, hb + 0.02, HZ + 0.42 + q))
	k.chain(zn, [y + Vector3(HX - 0.1, hb - 0.03, HZ + 0.42), y + Vector3(HX - 0.1, 0.25, HZ + 0.30), y + Vector3(HX - 0.1, 0.12, HZ + 0.44)], [0.04, 0.04, 0.04], 12)
	# задняя стенка: стойки и лист до 1,9 м — на ней таблички
	for i in 9: k.box(st, Vector3(0.05, 1.9, 0.05), y + Vector3(-HX + 0.4 + i * (HX * 2.0 - 0.8) / 8.0, 0.95, HZ - 0.34))
	Cladding.sheet(par, TexLib.facade(Color(0.60, 0.62, 0.62), 1), y + Vector3(0, 1.05, HZ - 0.36), Vector3.RIGHT, Vector3.DOWN, HX * 2.0 - 0.7, 1.7, 0.2, 0.018)
	# щит с названием на фасаде навеса
	k.box(zn, Vector3(7.2, 0.62, 0.02), y + Vector3(-3.6, hf + 0.12, -HZ - 0.40)); k.box(P.call("white"), Vector3(7.16, 0.58, 0.006), y + Vector3(-3.6, hf + 0.12, -HZ - 0.413)); _t(par, "Площадка временного накопления отходов РМУ", y + Vector3(-3.6, hf + 0.22, -HZ - 0.418), PI, 0.22, Color(0.03, 0.10, 0.24)); _t(par, "Ответственный — механик РМУ  ·  Не курить  ·  Посторонним вход воспрещён", y + Vector3(-3.6, hf - 0.04, -HZ - 0.418), PI, 0.115, Color(0.45, 0.03, 0.02))
	# паллета с бочками, ящик с сорбентом и лопата, огнетушители
	var pl := y + Vector3(9.4, 0, 1.9); var wd: Material = P.call("wood")
	for i in 7: k.box(wd, Vector3(0.10, 0.022, 0.80), pl + Vector3(-0.55 + i * 0.183, 0.133, 0))
	for z: float in [-0.35, 0.0, 0.35]: for x: float in [-0.52, 0.0, 0.52]: k.box(wd, Vector3(0.14, 0.10, 0.09), pl + Vector3(x, 0.072, z))
	for z: float in [-0.35, 0.0, 0.35]: k.box(wd, Vector3(1.2, 0.022, 0.10), pl + Vector3(0, 0.011, z))
	for q: Array in [[-0.30, -0.02, "sheet_blue"], [0.31, 0.03, "sheet_green"]]: _drum(k, pl + Vector3(q[0], 0.145, q[1]), P.call(q[2]), P.call("dark"))
	_drum(k, y + Vector3(9.55, 0, 0.75), P.call("cast"), P.call("dark"))
	var bx := y + Vector3(9.3, 0, -1.5); k.box(P.call("red"), Vector3(1.10, 0.62, 0.70), bx + Vector3(0, 0.35, 0)); k.box(P.call("red"), Vector3(1.16, 0.035, 0.80), bx + Vector3(0, 0.70, -0.01), Vector3(0.12, 0, 0)); for x: float in [-0.45, 0.45]: k.box(st, Vector3(0.08, 0.04, 0.6), bx + Vector3(x, 0.02, 0))
	_t(par, "ПЕСОК · СОРБЕНТ", bx + Vector3(0, 0.40, -0.354), PI, 0.10, Color(0.85, 0.85, 0.83)); k.tube(wd, [bx + Vector3(0.72, 0.05, 0.1), bx + Vector3(0.66, 1.25, 0.25)], 0.017, 8); k.box(st, Vector3(0.22, 0.28, 0.012), bx + Vector3(0.725, 0.16, 0.085), Vector3(0.12, 0, 0.05))
	for i in 2: var e := y + Vector3(-HX + 0.75 + i * 0.34, 0.0, HZ - 0.62); k.cyl(P.call("red"), 0.072, 0.072, 0.44, e + Vector3(0, 0.28, 0), Vector3.ZERO, 20); k.sphere(P.call("red"), 0.072, e + Vector3(0, 0.50, 0), Vector3(1, 0.7, 1), 16); k.cyl(P.call("dark"), 0.075, 0.075, 0.05, e + Vector3(0, 0.05, 0), Vector3.ZERO, 20); k.cyl(P.call("dark"), 0.02, 0.022, 0.07, e + Vector3(0, 0.58, 0), Vector3.ZERO, 10); k.box(P.call("dark"), Vector3(0.02, 0.02, 0.13), e + Vector3(0, 0.62, -0.03)); k.tube(P.call("rubber"), [e + Vector3(0.02, 0.58, 0), e + Vector3(0.12, 0.52, -0.02), e + Vector3(0.105, 0.22, -0.02)], 0.011, 8)
	k.build(par)

static func _drum(k: Kit, p: Vector3, m: Material, d: Material) -> void:      # бочка 200 л: обручи, закатка, пробки
	k.lathe(m, PackedVector2Array([Vector2(0.0, 0.012), Vector2(0.276, 0.012), Vector2(0.292, 0.0), Vector2(0.292, 0.018), Vector2(0.286, 0.03), Vector2(0.286, 0.285), Vector2(0.298, 0.297), Vector2(0.298, 0.309), Vector2(0.286, 0.321), Vector2(0.286, 0.565), Vector2(0.298, 0.577), Vector2(0.298, 0.589), Vector2(0.286, 0.601), Vector2(0.286, 0.848), Vector2(0.293, 0.858), Vector2(0.293, 0.880), Vector2(0.280, 0.880), Vector2(0.278, 0.862), Vector2(0.0, 0.862)]), p, 40)
	k.cyl(d, 0.030, 0.030, 0.014, p + Vector3(0.19, 0.868, 0.05), Vector3.ZERO, 18); k.cyl(d, 0.018, 0.018, 0.012, p + Vector3(-0.20, 0.867, -0.04), Vector3.ZERO, 14)

## Контейнер 1,1 м³: корпус трапецией с рёбрами, двухстворчатая крышка (левая створка откинута — видно содержимое), цапфы, колёса с тормозом
static func container(par: Node3D, o: Vector3, i: int, title: String) -> Dictionary:
	var c := o + Vector3(-8.7 + i * 2.55, TOP, 1.35); var k := Kit.new(); var m := TownProps.mat(["waste_paint", "sheet_blue", "sheet_green", "frame"][i % 4]); var st := TownProps.mat("steel"); var rb := TownProps.mat("rubber"); var W := 1.36; var y0 := 0.24; var y1 := 1.16
	for s: float in [-1.0, 1.0]:      # торцы и борта с толщиной листа
		k.profile(m, PackedVector2Array([Vector2(-0.40, y0), Vector2(0.40, y0), Vector2(0.53, y1), Vector2(-0.53, y1)]), 0.03, s * W * 0.5, 0.004, Transform3D(Basis.IDENTITY, c))
		var a := atan2(0.13 * s, y1 - y0); k.box(m, Vector3(W, 0.93, 0.03), c + Vector3(0, (y0 + y1) * 0.5, 0.465 * s), Vector3(a, 0, 0))
		for x: float in [-0.42, 0.0, 0.42]: k.box(m, Vector3(0.05, 0.86, 0.025), c + Vector3(x, (y0 + y1) * 0.5, 0.488 * s), Vector3(a, 0, 0))
		k.cyl(st, 0.022, 0.022, 0.10, c + Vector3(s * (W * 0.5 + 0.05), 0.98, 0), Vector3(0, 0, PI / 2), 16); k.cyl(st, 0.036, 0.036, 0.012, c + Vector3(s * (W * 0.5 + 0.10), 0.98, 0), Vector3(0, 0, PI / 2), 16)
		k.tube(st, [c + Vector3(s * (W * 0.5 + 0.02), 0.72, -0.26), c + Vector3(s * (W * 0.5 + 0.07), 0.74, -0.24), c + Vector3(s * (W * 0.5 + 0.07), 0.74, 0.24), c + Vector3(s * (W * 0.5 + 0.02), 0.72, 0.26)], 0.010, 8)
	k.box(m, Vector3(W, 0.03, 0.80), c + Vector3(0, y0, 0)); k.box(m, Vector3(W + 0.08, 0.045, 0.045), c + Vector3(0, y1, -0.545)); k.box(m, Vector3(W + 0.08, 0.045, 0.045), c + Vector3(0, y1, 0.545)); for s: float in [-1.0, 1.0]: k.box(m, Vector3(0.045, 0.045, 1.09), c + Vector3(s * (W * 0.5 + 0.015), y1, 0))
	k.box(m, Vector3(W * 0.5, 0.012, 1.10), c + Vector3(W * 0.25, y1 + 0.045, 0), Vector3(0.05, 0, 0)); k.box(m, Vector3(W * 0.5 - 0.02, 0.035, 0.012), c + Vector3(W * 0.25, y1 + 0.055, -0.555)); k.box(m, Vector3(W * 0.5 - 0.02, 1.08, 0.012), c + Vector3(-W * 0.25, y1 + 0.52, 0.72), Vector3(0.22, 0, 0)); k.tube(st, [c + Vector3(-W * 0.5, y1 + 0.03, 0.585), c + Vector3(W * 0.5, y1 + 0.03, 0.585)], 0.012, 8); k.tube(st, [c + Vector3(0.18, y1 + 0.04, -0.57), c + Vector3(0.18, y1 + 0.02, -0.61), c + Vector3(0.48, y1 + 0.02, -0.61), c + Vector3(0.48, y1 + 0.04, -0.57)], 0.009, 8)
	for x: float in [-0.52, 0.52]: for z: float in [-0.30, 0.30]:
		var w := c + Vector3(x, 0.085, z); k.cyl(rb, 0.085, 0.085, 0.045, w, Vector3(0, 0, PI / 2), 24); k.cyl(st, 0.045, 0.045, 0.050, w, Vector3(0, 0, PI / 2), 18); for s: float in [-0.034, 0.034]: k.box(st, Vector3(0.006, 0.13, 0.05), w + Vector3(s, 0.07, 0)); k.box(st, Vector3(0.10, 0.008, 0.10), w + Vector3(0, 0.137, 0))
	k.box(TownProps.mat("white"), Vector3(0.62, 0.30, 0.004), c + Vector3(-0.32, 0.86, -0.515), Vector3(-0.14, 0, 0)); k.build(par)
	var sh := title.get_slice("—", 1).strip_edges(); _plate(par, o, c.x, title.get_slice("—", 0).strip_edges(), sh)
	var tl := _t(par, title.get_slice("—", 0).strip_edges().replace("Конт. ", ""), c + Vector3(-0.32, 0.885, -0.524), PI, 0.16); tl.rotation.x = -0.14
	var sb := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(W - 0.02, 0.86, 0.86); sb.mesh = bm; sb.position = c + Vector3(0, 0.70, 0); sb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; par.add_child(sb)      # тень сплошная, без просветов по стыкам
	var fill := _heap(par, c + Vector3(0, y0 + 0.02, 0), Vector3(W - 0.08, 1.0, 0.86), i)
	return {"fill": fill, "label": _state(par, o, c.x), "h": 0.80, "title": title, "base": fill.position}

## Содержимое: насыпь фильтров — цилиндры и коробки вперемешку
static func _heap(par: Node3D, p: Vector3, s: Vector3, kind: int) -> Node3D:
	var n := Node3D.new(); n.position = p; par.add_child(n); var b := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = s; b.mesh = bm; b.material_override = TownProps.mat("soil") if kind == 3 else TownProps.mat("dark"); n.add_child(b); return n
static func _plate(par: Node3D, o: Vector3, x: float, a: String, b: String) -> void:
	var k := Kit.new(); var c := Vector3(x, o.y + TOP + 1.62, o.z + HZ - 0.40); k.box(TownProps.mat("zinc"), Vector3(1.50, 0.62, 0.008), c); k.box(TownProps.mat("white"), Vector3(1.48, 0.60, 0.003), c + Vector3(0, 0, -0.0055)); k.box(TownProps.mat("sign_blue"), Vector3(1.48, 0.15, 0.002), c + Vector3(0, 0.225, -0.008)); k.build(par)
	_t(par, a, c + Vector3(0, 0.225, -0.0105), PI, 0.105, Color(0.9, 0.9, 0.9)); _t(par, b, c + Vector3(0, 0.03, -0.0105), PI, 0.070, INK, 1.40, true)
static func _state(par: Node3D, o: Vector3, x: float) -> Label3D: return _t(par, "", Vector3(x, o.y + TOP + 1.40, o.z + HZ - 0.4105), PI, 0.075, Color(0.35, 0.05, 0.03))

## Бак отработанного масла 5 м³: обечайка с выпуклыми днищами на двух опорах в стальном поддоне, горловина, дыхательный клапан, лесенка, мерное стекло, сливной кран с рукавом, ручной насос
static func tank(par: Node3D, o: Vector3, title: String) -> Dictionary:
	var c := o + Vector3(4.9, TOP, 1.0); var k := Kit.new(); var m := TownProps.mat("frame"); var st := TownProps.mat("steel"); var zn := TownProps.mat("zinc"); var dk := TownProps.mat("dark"); var R := 0.78; var L := 2.35; var cy := 1.16
	k.lathe(m, PackedVector2Array([Vector2(0.0, -L * 0.5 - 0.20), Vector2(0.28, -L * 0.5 - 0.185), Vector2(0.52, -L * 0.5 - 0.135), Vector2(0.69, -L * 0.5 - 0.06), Vector2(R, -L * 0.5 + 0.03), Vector2(R, -0.40), Vector2(R + 0.006, -0.395), Vector2(R + 0.006, -0.385), Vector2(R, -0.38), Vector2(R, 0.38), Vector2(R + 0.006, 0.385), Vector2(R + 0.006, 0.395), Vector2(R, 0.40), Vector2(R, L * 0.5 - 0.03), Vector2(0.69, L * 0.5 + 0.06), Vector2(0.52, L * 0.5 + 0.135), Vector2(0.28, L * 0.5 + 0.185), Vector2(0.0, L * 0.5 + 0.20)]), c + Vector3(0, cy, 0), 56, Vector3(0, 0, PI / 2))
	for x: float in [-0.80, 0.80]: k.box(st, Vector3(0.10, 0.44, 1.25), c + Vector3(x, 0.24, 0)); k.box(st, Vector3(0.16, 0.012, 1.40), c + Vector3(x, 0.045, 0)); for z: float in [-0.56, 0.56]: k.box(st, Vector3(0.10, 0.40, 0.10), c + Vector3(x, 0.58, z), Vector3(signf(z) * 0.62, 0, 0))
	k.box(st, Vector3(3.10, 0.008, 1.90), c + Vector3(0, 0.030, 0)); for s: float in [-1.0, 1.0]: k.box(st, Vector3(3.10, 0.28, 0.008), c + Vector3(0, 0.16, s * 0.95)); k.box(st, Vector3(0.008, 0.28, 1.90), c + Vector3(s * 1.55, 0.16, 0)); k.box(st, Vector3(3.14, 0.03, 0.04), c + Vector3(0, 0.30, s * 0.95)); k.box(st, Vector3(0.04, 0.03, 1.94), c + Vector3(s * 1.55, 0.30, 0))      # поддон
	k.cyl(st, 0.26, 0.26, 0.10, c + Vector3(0.45, cy + R + 0.02, 0), Vector3.ZERO, 32); k.cyl(st, 0.30, 0.30, 0.018, c + Vector3(0.45, cy + R + 0.078, 0), Vector3.ZERO, 32); for i in 12: k.cyl(zn, 0.011, 0.011, 0.03, c + Vector3(0.45 + cos(i * TAU / 12) * 0.275, cy + R + 0.095, sin(i * TAU / 12) * 0.275), Vector3.ZERO, 6)
	k.cyl(st, 0.025, 0.025, 0.55, c + Vector3(-0.55, cy + R + 0.25, 0), Vector3.ZERO, 14); k.cyl(dk, 0.055, 0.045, 0.06, c + Vector3(-0.55, cy + R + 0.55, 0), Vector3.ZERO, 16)
	for x: float in [-0.21, 0.21]: k.tube(st, [c + Vector3(-0.15 + x, 0.05, -1.02), c + Vector3(-0.15 + x, 1.95, -0.86), c + Vector3(-0.15 + x, 2.35, -0.62)], 0.017, 10)
	for i in 7: k.tube(st, [c + Vector3(-0.36, 0.32 + i * 0.27, -0.998 + i * 0.0225), c + Vector3(0.06, 0.32 + i * 0.27, -0.998 + i * 0.0225)], 0.012, 8)
	var g := c + Vector3(1.02, cy, -R - 0.05); k.cyl(TownProps.mat("glass"), 0.016, 0.016, 1.30, g, Vector3.ZERO, 14); for y2: float in [-0.66, 0.66]: k.cyl(zn, 0.026, 0.026, 0.05, g + Vector3(0, y2, 0), Vector3.ZERO, 12); k.tube(zn, [g + Vector3(0, y2, 0), g + Vector3(0, y2 * 0.92, 0.42)], 0.012, 8)
	k.cyl(st, 0.045, 0.045, 0.22, c + Vector3(1.05, 0.36, -0.20), Vector3.ZERO, 16); k.box(TownProps.mat("red"), Vector3(0.16, 0.012, 0.024), c + Vector3(1.05, 0.36, -0.27)); k.chain(TownProps.mat("rubber"), [c + Vector3(1.05, 0.26, -0.20), c + Vector3(1.12, 0.12, -0.45), c + Vector3(0.75, 0.075, -0.62), c + Vector3(0.10, 0.075, -0.55), c + Vector3(-0.25, 0.075, -0.70)], [0.030, 0.030, 0.030, 0.030, 0.030], 14)
	k.box(TownProps.mat("white"), Vector3(1.30, 0.42, 0.003), c + Vector3(0.10, cy + 0.10, -R - 0.012)); k.build(par); _t(par, "ОТРАБОТАННОЕ МАСЛО", c + Vector3(0.10, cy + 0.19, -R - 0.0145), PI, 0.105, Color(0.45, 0.03, 0.02)); _t(par, "5 м³ · огнеопасно", c + Vector3(0.10, cy + 0.03, -R - 0.0145), PI, 0.085); _plate(par, o, c.x, "Бак №5", title)
	var fill := MeshInstance3D.new(); var cm := CylinderMesh.new(); cm.top_radius = 0.0125; cm.bottom_radius = 0.0125; cm.height = 1.0; fill.mesh = cm; fill.material_override = TownProps.mat("cast"); fill.position = g + Vector3(0, -0.64, 0); par.add_child(fill)
	return {"fill": fill, "label": _state(par, o, c.x), "h": 1.28, "title": title, "base": fill.position}
