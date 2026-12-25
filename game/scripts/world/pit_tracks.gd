class_name PitTracks
extends RefCounted
## Накатанные проезды на дне карьера: самосвалы заходят от петли разворота к забою №1 и обратно, погрузчик и бульдозер ходят вдоль навалов.
## Пишутся в общую карту следов (Terrain.track_line) при создании мира; дальше машины добавляют свои. Число и разброс проездов — ОЦЕНКА.
## Кучи просыпанной руды: бульдозер сгребает её от пути самосвалов. [x, z, радиус, высота] — вне проездов и рабочей площадки. Размеры — ОЦЕНКА.
## Высота — по углу откоса рыхлой руды около 35°: крутизна холма 1,5·h/r = 0,7
const HEAPS := [Vector4(-501.0, -217.0, 7.5, 3.5), Vector4(-488.0, -209.0, 7.0, 3.2), Vector4(-469.0, -211.0, 7.5, 3.5), Vector4(-402.0, -205.0, 9.0, 4.2), Vector4(-411.0, -198.0, 6.5, 3.0), Vector4(-394.0, -213.0, 7.0, 3.3), Vector4(-418.0, -207.0, 5.5, 2.5), Vector4(-481.0, -219.0, 6.0, 2.8)]
static func heaps(o: Node3D, T: Terrain, D: Dictionary, r: RandomNumberGenerator) -> void:
	for q: Vector4 in HEAPS:
		if T.zone_at(q.x, q.y) != 1 or absf(T.height_at(q.x, q.y) + Layout.depth()) > 2.5: print("дно карьера: место кучи занято ", q); continue
		T.add_mound(q.x, q.y, q.z, q.w)
		for i in int(26.0 * q.z):
			var a := r.randf() * TAU; var d := q.z * 1.25 * pow(r.randf(), 0.62); var x := q.x + cos(a) * d; var z := q.y + sin(a) * d; var sz := 0.10 + 0.75 * pow(r.randf(), 2.4)
			RoadSide.stone(o, D, r, Vector3(x, T.height_at(x, z) - sz * 0.12, z), sz, Color(0.42, 0.42, 0.44))
	T.material.set_shader_parameter("ore_heap", PackedVector4Array(HEAPS))
static func lay(T: Terrain) -> void:
	var r := RandomNumberGenerator.new(); r.seed = 5171; var F: Dictionary = Layout.faces().EX1; var y := -Layout.depth()
	var q := Vector3(F.Q.x, y, F.Q.z); var a := Vector3(-425, y, -165); var c := Vector3(Layout.PIT.cx, y, Layout.PIT.cz); var n := 0
	var ways := [[a, a.lerp(q, 0.5), q], [Vector3(-395, y, -176), Vector3(-430, y, -190), Vector3(-460, y, -180), q], [Vector3(-362, y, -130), Vector3(-392, y, -136), Vector3(-432, y, -140), q],
		[Vector3(-345, y, -168), Vector3(-350, y, -200), Vector3(-385, y, -228), Vector3(-430, y, -234), Vector3(-455, y, -222), Vector3(-459, y, -198), Vector3(-458, y, -178)], [Vector3(-335, y, -178), Vector3(-343, y, -205), Vector3(-368, y, -218), Vector3(-392, y, -232), Vector3(-425, y, -243)]]
	for id: String in ["EX1", "EX2"]:      # рабочая площадка забоя укатана: подъезд, петля, установка под погрузку, выезд
		var W: Dictionary = Layout.faces()[id]; var g := func(x: float, z: float) -> Vector3: var e := Layout.face_local(W, x, z, W.S); e.y = float(W.level); return e
		var q0 := Vector3(W.Q.x, float(W.level), W.Q.z); ways.append_array([[q0, g.call(-22, 8), g.call(-10, 21), g.call(3, 20), g.call(6, 11), g.call(0, 3)], [g.call(-4, 0), g.call(-17, 0), q0], [g.call(4, 0), g.call(-4, 11), g.call(-4, 0)], [g.call(-14, -16), g.call(-2, -14), g.call(3, -4)]])
	for w: Array in ways:
		var cu := Curve3D.new()
		for i in w.size():
			var d: Vector3 = ((w[mini(i + 1, w.size() - 1)] as Vector3) - (w[maxi(i - 1, 0)] as Vector3)) * 0.18; cu.add_point(w[i], -d, d)
		var L := cu.get_baked_length()
		for pass_ in 4:      # несколько проездов со своим отклонением от оси
			var off := r.randf_range(-2.6, 2.6); var ph := r.randf() * TAU; var k := r.randf_range(0.25, 0.6); var pl: Variant = null; var pr: Variant = null; var pc := cu.sample_baked(0.0); var s := 0.0
			while s <= L:
				var p := cu.sample_baked(s); var e := cu.sample_baked(minf(s + 1.0, L)) - cu.sample_baked(maxf(s - 1.0, 0.0)); var sd := Vector3(-e.z, 0, e.x).normalized(); var o := off + sin(s * 0.045 + ph) * 1.3
				var l := p + sd * (o - 2.1); var rr := p + sd * (o + 2.1)      # колея HD785-7 — около 4,2 м по серединам колёс
				if pl != null and T.zone_at(p.x, p.z) == 1 and absf(T.height_at(p.x, p.z) - w[0].y) < 2.5: T.track_line(pl, l, 1.6, k * 4.0); T.track_line(pr, rr, 1.6, k * 4.0); n += 1
				if pl != null and pass_ == 0 and T.zone_at(p.x, p.z) == 1 and absf(T.height_at(p.x, p.z) - w[0].y) < 2.5:
					for w_: float in [18.0, 14.5, 11.0, 7.5, 4.5]: T.track_line(pc, p, w_, 0.013)      # между колеями пыль тоже светлее целика; к краям полоса сходит на нет
				pl = l; pr = rr; pc = p; s += 4.0
	print("дно карьера: отрезков накатанной колеи — ", n, ", центр ", c)
