class_name CrusherPlant
extends Node3D
## Дробильный комплекс у рудного склада: приёмный бункер под погрузчик ЗЛ-50, наклонная галерея с ленточным конвейером, корпус крупного дробления,
## циклоны аспирации, отводящий конвейер и конус дроблёной руды. Всё — геометрией: гофр профлиста, фермы, косынки, ступени, ролики.
## Стоит восточнее дороги на отвал (полотно до x ≈ 137) и севернее площадки склада. Размеры — ОЦЕНКА: угол ленты 12–15° (предел для кусковой руды около 18°),
## кромка бункера 3,0 м — по высоте разгрузки ковша ЗЛ-50.
const X0 := 186.0
const X1 := 208.0
const Z0 := -266.0
const Z1 := -250.0
const EAVE := 16.0
const HOP := Vector3(202.0, 0.0, -203.0)      # ось бункера и галереи
const OUT_HEAD := Vector3(157.0, 9.2, -262.0)     # головной барабан отводящего конвейера
var k := Kit.new(); var F := Transform3D.IDENTITY; var M := {}; var T: Terrain; var g0 := 0.0; var _bm := BoxMesh.new()

static func build(p: Node3D, t: Terrain) -> CrusherPlant:
	var c := CrusherPlant.new(); c.name = "CrusherPlant"; p.add_child(c); c.T = t; var t0 := Time.get_ticks_msec(); c._mats(); c.g0 = t.height_at((X0 + X1) * 0.5, (Z0 + Z1) * 0.5)
	c._house(); c._stairs(); c._cyclones(); c._gallery(); c._hopper(); c._outgoing(); c._lamps()
	var mi := c.k.build(c); mi.name = "plant"; print("дробильный комплекс: граней ", c._tris(mi.mesh), ", ", Time.get_ticks_msec() - t0, " мс"); return c
func _tris(m: Mesh) -> int:
	var n := 0
	for i in m.get_surface_count(): n += (m as ArrayMesh).surface_get_array_index_len(i) / 3
	return n

func _paint(c: Color, kind: int, geo := 0.0) -> Material:
	var m: ShaderMaterial = TexLib.facade(c, kind, false, g0).duplicate(); m.set_shader_parameter("geo", geo); if G.world != null and G.world.terrain != null: G.world.terrain.maps.bind(m)
	return m
func _mats() -> void:
	var K := Kit.mats(); var w := StandardMaterial3D.new(); w.albedo_color = Color.WHITE
	M = {"wall": _paint(Color(0.70, 0.71, 0.71), 1, 1.0), "blue": _paint(Color(0.10, 0.25, 0.62), 1, 1.0), "trim": _paint(Color(0.12, 0.30, 0.55), 2), "steel": _paint(Color(0.30, 0.32, 0.34), 2), "yellow": _paint(Color(0.74, 0.50, 0.05), 2),
		"grey": _paint(Color(0.55, 0.56, 0.56), 2), "white": _paint(Color(0.80, 0.80, 0.79), 2), "conc": TexLib.ext_mat(w, "concrete"), "galv": K.steel_light, "belt": K.rubber, "dark": K.grille, "glass": TexLib.glass("glass_dark"), "ore": RockMat.stone("ore")}

# ---------- простые детали в местных осях F ----------
func bx(m: String, s: Vector3, p: Vector3, r := Vector3.ZERO) -> void:
	_bm.size = s; k._append(M[m], _bm.get_mesh_arrays(), F * Kit.xform(p, r))
## Брус от точки к точке: w — поперёк, h — по высоте
func bar(m: String, a: Vector3, b: Vector3, w: float, h: float) -> void:
	var d := b - a; var L := d.length(); if L < 0.01: return
	var z := d / L; var up := Vector3.UP if absf(z.y) < 0.95 else Vector3.RIGHT; var x := up.cross(z).normalized(); _bm.size = Vector3(w, h, L); k._append(M[m], _bm.get_mesh_arrays(), F * Transform3D(Basis(x, z.cross(x), z), (a + b) * 0.5))
## Двутавр от точки к точке
func ib(m: String, a: Vector3, b: Vector3, h: float, w: float) -> void:
	var d := b - a; var L := d.length(); if L < 0.01: return
	var z := d / L; var up := Vector3.UP if absf(z.y) < 0.95 else Vector3.RIGHT; var x := up.cross(z).normalized(); var y := z.cross(x); var X := F * Transform3D(Basis(x, y, z), (a + b) * 0.5)
	for q: Array in [[Vector3(w, 0.05 * h + 0.004, L), h * 0.475], [Vector3(w, 0.05 * h + 0.004, L), -h * 0.475], [Vector3(0.045 * h + 0.004, h * 0.9, L), 0.0]]: _bm.size = q[0]; k._append(M[m], _bm.get_mesh_arrays(), X * Transform3D(Basis.IDENTITY, Vector3(0, q[1], 0)))
func tb(m: String, pts: Array, r: float, seg := 8) -> void:
	var q := []; for p: Vector3 in pts: q.append(F * p)
	k.tube(M[m], q, r, seg)
func cy(m: String, r1: float, r0: float, h: float, p: Vector3, seg := 28) -> void:
	var c := CylinderMesh.new(); c.top_radius = r1; c.bottom_radius = r0; c.height = h; c.radial_segments = seg; c.rings = 1; k._append(M[m], c.get_mesh_arrays(), F * Transform3D(Basis.IDENTITY, p))
## Скруглённая ломаная для воздуховодов
static func bend(P: Array, R: float) -> Array:
	var o := [P[0]]
	for i in range(1, P.size() - 1):
		var a: Vector3 = (P[i - 1] - P[i]).normalized(); var b: Vector3 = (P[i + 1] - P[i]).normalized()
		for t in 9: var u := t / 8.0; o.append((P[i] + a * R) * (1.0 - u) * (1.0 - u) + P[i] * 2.0 * u * (1.0 - u) + (P[i] + b * R) * u * u)
	o.append(P[-1]); return o
## Перила: стойки, поручень, средняя тяга, отбортовка
func rail(a: Vector3, b: Vector3, step := 1.2) -> void:
	var L := a.distance_to(b); var n := maxi(1, ceili(L / step)); var U := Vector3(0, 1.1, 0)
	tb("yellow", [a + U, b + U], 0.021); tb("yellow", [a + U * 0.52, b + U * 0.52], 0.015, 6); bar("yellow", a + Vector3(0, 0.075, 0), b + Vector3(0, 0.075, 0), 0.006, 0.14)
	for i in n + 1: var p := a.lerp(b, float(i) / n); tb("yellow", [p, p + U], 0.020, 6)

## Профлист с настоящим трапециевидным гофром: o — угол, u — поперёк рёбер, v — вдоль рёбер, наружу смотрит u×v. holes — проёмы в местных метрах.
func clad(m: String, o: Vector3, u: Vector3, v: Vector3, W: float, H: float, holes: Array = [], gable := 0.0, p := 0.25, d := 0.045) -> void:
	var n := u.cross(v).normalized(); var P := [[0.0, 0.0], [0.18, 0.0], [0.30, 1.0], [0.62, 1.0], [0.74, 0.0], [1.0, 0.0]]; var V := PackedVector3Array(); var N := PackedVector3Array(); var I := PackedInt32Array(); var U := PackedVector2Array()
	for i in ceili(W / p):
		for s in 5:
			var xa := minf((i + float(P[s][0])) * p, W); var xb := minf((i + float(P[s + 1][0])) * p, W); if xb - xa < 0.001: continue
			var A := o + u * xa + n * d * float(P[s][1]); var B := o + u * xb + n * d * float(P[s + 1][1]); var nr := (B - A).cross(v).normalized(); var xm := (xa + xb) * 0.5
			var iv := [Vector2(0.0, H)]
			for h: Rect2 in holes:
				if xm < h.position.x or xm > h.end.x: continue
				var nx := []
				for q: Vector2 in iv:
					if h.position.y > q.x: nx.append(Vector2(q.x, minf(q.y, h.position.y)))
					if h.end.y < q.y: nx.append(Vector2(maxf(q.x, h.end.y), q.y))
				iv = nx
			for q: Vector2 in iv:
				if q.y - q.x < 0.005: continue
				var ta := q.y; var tc := q.y
				if gable > 0.0 and q.y >= H - 0.001: ta = H + gable * (1.0 - absf(2.0 * xa / W - 1.0)); tc = H + gable * (1.0 - absf(2.0 * xb / W - 1.0))
				var b := V.size(); V.append_array([A + v * q.x, B + v * q.x, B + v * tc, A + v * ta]); for e in 4: N.append(nr); U.append(Vector2.ZERO)
				I.append_array([b, b + 3, b + 2, b, b + 2, b + 1])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; k._append(M[m], arr, F)
## Окно в проёме r стены (o, u, v): коробка, импосты, стекло, отлив, тёмная глубина помещения
func win(o: Vector3, u: Vector3, v: Vector3, r: Rect2, panes: int) -> void:
	var n := u.cross(v); var B := Basis(u, v, n); var c := o + u * r.get_center().x + v * r.get_center().y; var w := r.size.x; var h := r.size.y; var X := F * Transform3D(B, c)
	var q := func(m: String, s: Vector3, p: Vector3) -> void: _bm.size = s; k._append(M[m], _bm.get_mesh_arrays(), X * Transform3D(Basis.IDENTITY, p))
	for sd: float in [-1.0, 1.0]: q.call("white", Vector3(w + 0.12, 0.08, 0.16), Vector3(0, sd * h * 0.5, 0.01)); q.call("white", Vector3(0.08, h, 0.16), Vector3(sd * w * 0.5, 0, 0.01))
	for i in range(1, panes): q.call("white", Vector3(0.06, h, 0.09), Vector3(-w * 0.5 + w * i / panes, 0, 0.0))
	q.call("trim", Vector3(w + 0.2, 0.02, 0.20), Vector3(0, -h * 0.5 - 0.05, 0.10)); q.call("glass", Vector3(w, h, 0.008), Vector3(0, 0, -0.02)); q.call("dark", Vector3(w + 1.0, h + 1.0, 0.02), Vector3(0, 0, -1.6))

# ---------- корпус ----------
func _house() -> void:
	var y := g0; var W := X1 - X0; var D := Z1 - Z0; var B := 1.0; var bh := 1.8; var hb := EAVE - B - bh; var rise := D * 0.5 * tan(deg_to_rad(10.0)); var X := Vector3.RIGHT; var Y := Vector3.UP; var Z := Vector3.BACK
	bx("conc", Vector3(W + 0.36, B + 1.5, D + 0.36), Vector3((X0 + X1) * 0.5, y + (B - 1.5) * 0.5, (Z0 + Z1) * 0.5)); bx("conc", Vector3(W + 2.4, 0.16, D + 2.4), Vector3((X0 + X1) * 0.5, y + 0.02, (Z0 + Z1) * 0.5))      # цоколь и отмостка
	var gate := Rect2(2.6, -0.95, 5.8, 5.9); var sw := Vector3(X0, y + B, Z1); var S_ := [gate, Rect2(9.7, -0.95, 1.05, 2.15), Rect2(2.0, 7.4, 10.0, 1.5), Rect2(14.2, 9.6, 3.6, 3.2)]
	var W_ := [Rect2(1.2, 7.15, 1.05, 2.15), Rect2(5.0, 7.4, 9.0, 1.5), Rect2(2.9, 0.4, 2.0, 2.2)]; var E_ := [Rect2(2.0, 7.4, 12.0, 1.5), Rect2(2.0, 2.6, 8.0, 1.5)]; var N_ := [Rect2(2.0, 7.4, 18.0, 1.5), Rect2(2.0, 2.6, 18.0, 1.5)]
	for q: Array in [[sw, X, W, S_, 0.0], [Vector3(X1, y + B, Z1), -Z, D, E_, rise], [Vector3(X1, y + B, Z0), -X, W, N_, 0.0], [Vector3(X0, y + B, Z0), Z, D, W_, rise]]:
		var o: Vector3 = q[0]; var u: Vector3 = q[1]; clad("wall", o, u, Y, q[2], hb, q[3]); clad("blue", o + Y * hb, u, Y, q[2], bh, [], q[4]); var n := u.cross(Y); var c := o + u * float(q[2]) * 0.5
		bar("trim", o + Y * hb + n * 0.05, o + u * float(q[2]) + Y * hb + n * 0.05, 0.03, 0.14); bar("trim", o + n * 0.06, o + u * float(q[2]) + n * 0.06, 0.10, 0.12)      # нащельник и цокольный отлив
		bar("trim", o + n * 0.02 - u * 0.02, o + n * 0.02 - u * 0.02 + Y * (EAVE - B), 0.26, 0.26)      # угловой нащельник
		for r: Rect2 in q[3]: if r.size.y == 1.5: win(o, u, Y, r, roundi(r.size.x / 2.0))
	# кровля: два ската, конёк, ветровые планки, желоба и водостоки
	var a := deg_to_rad(10.0); var sl := (D * 0.5 + 0.55) / cos(a); var ov := 0.5; var ye := y + EAVE + 0.10 - 0.55 * tan(a); var zc := (Z0 + Z1) * 0.5
	clad("blue", Vector3(X0 - ov, ye, Z1 + 0.55), X, Vector3(0, sin(a), -cos(a)), W + ov * 2.0, sl); clad("blue", Vector3(X1 + ov, ye, Z0 - 0.55), -X, Vector3(0, sin(a), cos(a)), W + ov * 2.0, sl)
	var yr := ye + sl * sin(a); for sd: float in [-1.0, 1.0]: bx("trim", Vector3(W + ov * 2.0, 0.025, 0.42), Vector3((X0 + X1) * 0.5, yr + 0.03, zc + sd * 0.19), Vector3(sd * a, 0, 0))
	for x: float in [X0 - ov, X1 + ov]: for sd: float in [-1.0, 1.0]: bar("trim", Vector3(x, ye - 0.05, zc + sd * (D * 0.5 + 0.55)), Vector3(x, yr - 0.05, zc), 0.04, 0.26)
	for sd: float in [-1.0, 1.0]:
		var z := zc + sd * (D * 0.5 + 0.63); bar("trim", Vector3(X0 - ov, ye - 0.06, z), Vector3(X1 + ov, ye - 0.06, z), 0.17, 0.13); bx("wall", Vector3(W, 0.02, 0.6), Vector3((X0 + X1) * 0.5, ye - 0.10, zc + sd * (D * 0.5 + 0.28)))
		for x: float in [X0 + 0.5, X1 - 0.5]:
			tb("trim", bend([Vector3(x, ye - 0.1, z), Vector3(x, ye - 0.75, z), Vector3(x, ye - 1.2, z - sd * 0.46), Vector3(x, y + 0.45, z - sd * 0.46), Vector3(x, y + 0.25, z - sd * 0.20)], 0.12), 0.055, 10); RainFx.outlet(Vector3(x, y + 0.24, z - sd * 0.18), Vector3(0, -1, sd * 0.7), W * D * 0.25)
			for i in 6: bx("trim", Vector3(0.15, 0.03, 0.15), Vector3(x, y + 1.6 + i * 2.3, z - sd * 0.46))
	# светоаэрационный фонарь на коньке
	var yl := yr - 0.15; for sd: float in [-1.0, 1.0]:
		for i in 6: bx("grey", Vector3(11.0, 0.02, 0.24), Vector3(196.0, yl + 0.38 + i * 0.17, zc + sd * 0.92), Vector3(sd * 0.75, 0, 0))
		bx("trim", Vector3(11.2, 0.35, 0.05), Vector3(196.0, yl + 0.16, zc + sd * 0.95)); bx("trim", Vector3(11.6, 0.03, 1.25), Vector3(196.0, yl + 1.52, zc + sd * 0.58), Vector3(sd * 0.17, 0, 0))
	for x: float in [190.4, 201.6]: bx("trim", Vector3(0.05, 1.4, 1.9), Vector3(x, yl + 0.75, zc))
	# ворота: секции, остеклённый ряд, направляющие, козырёк, отбойники
	var gx := X0 + gate.get_center().x; for i in 11: bx("grey", Vector3(gate.size.x - 0.06, 0.51, 0.05), Vector3(gx, y + 0.32 + i * 0.535, Z1 - 0.10)); bx("grey", Vector3(gate.size.x - 0.10, 0.10, 0.075), Vector3(gx, y + 0.32 + i * 0.535, Z1 - 0.10))
	for i in 5: bx("glass", Vector3(0.72, 0.30, 0.012), Vector3(gx - 2.2 + i * 1.1, y + 2.46, Z1 - 0.055)); for e: Array in [[0.80, 0.04, 0.17], [0.80, 0.04, -0.17]]: bx("dark", Vector3(e[0], e[1], 0.03), Vector3(gx - 2.2 + i * 1.1, y + 2.46 + e[2], Z1 - 0.055))
	for sd: float in [-1.0, 1.0]: bx("trim", Vector3(0.22, gate.size.y + 0.1, 0.24), Vector3(gx + sd * (gate.size.x * 0.5 + 0.04), y + gate.size.y * 0.5 + 0.05, Z1 + 0.02)); cy("yellow", 0.09, 0.09, 1.15, Vector3(gx + sd * 3.45, y + 0.6, Z1 + 1.1), 20); cy("dark", 0.093, 0.093, 0.18, Vector3(gx + sd * 3.45, y + 0.55, Z1 + 1.1), 20); cy("dark", 0.093, 0.093, 0.18, Vector3(gx + sd * 3.45, y + 0.95, Z1 + 1.1), 20)
	bx("trim", Vector3(gate.size.x + 0.4, 0.26, 0.24), Vector3(gx, y + gate.size.y + 0.17, Z1 + 0.02)); bx("trim", Vector3(gate.size.x + 1.0, 0.06, 1.3), Vector3(gx, y + gate.size.y + 0.62, Z1 + 0.65), Vector3(0.12, 0, 0)); for i in 4: bar("steel", Vector3(gx - 3.2 + i * 2.13, y + gate.size.y + 0.56, Z1 + 1.2), Vector3(gx - 3.2 + i * 2.13, y + gate.size.y + 1.25, Z1 + 0.03), 0.05, 0.05)
	bx("conc", Vector3(7.6, 0.22, 4.2), Vector3(gx, y + 0.02, Z1 + 2.1))      # пандус
	# калитка: полотно, ручка, козырёк, крыльцо
	var dx := X0 + 10.22; bx("trim", Vector3(1.0, 2.1, 0.05), Vector3(dx, y + 1.12, Z1 - 0.03)); for sd: float in [-1.0, 1.0]: bx("white", Vector3(0.07, 2.2, 0.16), Vector3(dx + sd * 0.53, y + 1.15, Z1 + 0.01))
	bx("white", Vector3(1.13, 0.07, 0.16), Vector3(dx, y + 2.22, Z1 + 0.01)); bx("galv", Vector3(0.14, 0.03, 0.05), Vector3(dx + 0.38, y + 1.08, Z1 + 0.03)); bx("trim", Vector3(1.6, 0.05, 1.0), Vector3(dx, y + 2.55, Z1 + 0.5), Vector3(0.14, 0, 0)); bx("conc", Vector3(1.7, 0.18, 1.3), Vector3(dx, y + 0.05, Z1 + 0.65))
	# вывеска: стальной щит на стойках над окнами, буквы внутри поля
	var sg := Vector3(X0 + 7.0, y + 12.7, Z1 + 0.16); bx("trim", Vector3(11.0, 1.1, 0.05), sg); for sd: float in [-1.0, 1.0]: bx("white", Vector3(11.0, 0.05, 0.07), sg + Vector3(0, sd * 0.55, 0))
	var L := Label3D.new(); L.text = "КОРПУС КРУПНОГО ДРОБЛЕНИЯ"; L.font_size = 96; L.outline_size = 0; L.modulate = Color(0.82, 0.82, 0.81); L.double_sided = false; L.shaded = true; add_child(L); L.position = sg + Vector3(0, 0, 0.032); L.pixel_size = 0.0058
	var tw: float = OverlandConveyor.text_px(L) * L.pixel_size; if tw > 10.2: L.pixel_size *= 10.2 / tw

# ---------- наружная лестница на площадку привода ----------
func _stairs() -> void:
	var y := g0; var xa := X0 - 0.25; var za := Z1 - 0.6; var st := 4.07; var run := 2.6; var wd := 0.92; var L1 := xa - wd * 0.5; var L2 := xa - wd * 1.5 - 0.06; var z1 := za - 1.15; var z2 := z1 - run; var ze := z2 - 1.15
	for x: float in [xa, xa - wd * 2.0 - 0.06]: for z: float in [za, z1, z2, ze]: ib("steel", Vector3(x, y - 0.1, z), Vector3(x, y + st * 2.0 + (1.1 if x < xa - 0.1 or z < z1 else 0.0), z), 0.14, 0.14); bx("conc", Vector3(0.45, 0.5, 0.45), Vector3(x, y - 0.1, z))
	for s in 2:
		var y0 := y + st * s; var ym := y0 + st * 0.5; var y1 := y0 + st
		for q: Array in [[L1, z1, z2, y0, ym], [L2, z2, z1, ym, y1]]:
			var a := Vector3(q[0], q[3], q[1]); var b := Vector3(q[0], q[4], q[2]); var n := 10
			for sd: float in [-1.0, 1.0]: var o := Vector3(sd * wd * 0.48, 0, 0); bar("steel", a + o, b + o, 0.05, 0.24); rail(a + o, b + o)
			for i in n: var p := a.lerp(b, (i + 0.5) / n); p.y = lerpf(a.y, b.y, float(i + 1) / n); bx("galv", Vector3(wd * 0.92, 0.03, 0.27), p); bx("yellow", Vector3(wd * 0.92, 0.032, 0.03), p + Vector3(0, 0.001, signf(q[1] - q[2]) * 0.12))
		var xm := xa - wd - 0.03; for q: Array in [[z2 - 0.575, ym], [za - 0.575, y1]]:
			bx("galv", Vector3(wd * 2.0 + 0.06, 0.04, 1.13), Vector3(xm, q[1], q[0])); for sd: float in [-1.0, 1.0]: bar("steel", Vector3(xa, q[1] - 0.12, q[0] + sd * 0.56), Vector3(xa - wd * 2.0 - 0.06, q[1] - 0.12, q[0] + sd * 0.56), 0.10, 0.18)
			var far: float = q[0] + (-0.56 if q[0] < z2 else 0.56); rail(Vector3(xa, q[1], far), Vector3(xa - wd * 2.0 - 0.06, q[1], far)); rail(Vector3(xa - wd * 2.0 - 0.06, q[1], q[0] - 0.56), Vector3(xa - wd * 2.0 - 0.06, q[1], q[0] + 0.56))
		for x: float in [xa - wd * 2.0 - 0.06]: bar("steel", Vector3(x, y0 + 0.1, z1), Vector3(x, y1 - 0.2, z2), 0.05, 0.05); bar("steel", Vector3(x, y0 + 0.1, z2), Vector3(x, y1 - 0.2, z1), 0.05, 0.05)
	var dz := Z0 + 1.72; var o2 := Vector3(X0, y + 1.0, Z0)      # дверь на отметке площадки — у верхнего марша
	bx("trim", Vector3(0.05, 2.1, 1.0), o2 + Vector3(0.03, 8.22, 1.72)); bx("white", Vector3(0.16, 2.2, 0.07), o2 + Vector3(-0.01, 8.25, 1.2)); bx("white", Vector3(0.16, 2.2, 0.07), o2 + Vector3(-0.01, 8.25, 2.25)); bx("white", Vector3(0.16, 0.07, 1.12), o2 + Vector3(-0.01, 9.33, 1.72))
	# переход вдоль стены от лестницы к двери
	var yp := y + st * 2.0; var zf := za - 1.13; bx("galv", Vector3(1.0, 0.04, zf - dz + 0.8), Vector3(X0 - 0.55, yp, (zf + dz - 0.8) * 0.5)); rail(Vector3(X0 - 1.05, yp, zf - 0.02), Vector3(X0 - 1.05, yp, dz - 0.8)); rail(Vector3(X0 - 1.05, yp, dz - 0.8), Vector3(X0 - 0.08, yp, dz - 0.8))
	var i := 0; var z := zf - 0.4; while z > dz - 0.8: bar("steel", Vector3(X0 - 1.05, yp - 0.08, z), Vector3(X0, yp - 0.08, z), 0.08, 0.12); bar("steel", Vector3(X0 - 1.0, yp - 0.12, z), Vector3(X0 + 0.02, yp - 1.1, z), 0.06, 0.06); z -= 1.6; i += 1

# ---------- аспирация: два циклона, вентилятор, труба ----------
func _cyclones() -> void:
	var y := g0; var c := Vector3(X1 + 4.2, y, Z0 + 4.4)
	for sz: float in [-1.35, 1.35]:
		var p := c + Vector3(0, 0, sz); cy("grey", 1.12, 1.12, 3.1, p + Vector3(0, 8.6, 0), 40); cy("grey", 1.12, 0.24, 2.6, p + Vector3(0, 5.75, 0), 40); cy("grey", 0.50, 1.12, 0.35, p + Vector3(0, 10.32, 0), 40); cy("steel", 0.26, 0.26, 0.5, p + Vector3(0, 4.25, 0), 20)
		for h: float in [7.08, 8.6, 10.12]: cy("grey", 1.17, 1.17, 0.07, p + Vector3(0, h, 0), 40)
		tb("grey", bend([p + Vector3(0, 10.4, 0), p + Vector3(0, 11.7, 0), Vector3(c.x + 1.9, y + 11.7, c.z), Vector3(c.x + 3.2, y + 11.7, c.z), Vector3(c.x + 3.2, y + 1.6, c.z)], 0.7), 0.42, 22)
	tb("grey", bend([Vector3(X1 - 0.4, y + 9.4, c.z), Vector3(X1 + 1.6, y + 9.4, c.z), Vector3(X1 + 2.9, y + 9.4, c.z)], 0.4), 0.55, 24); bx("grey", Vector3(0.9, 1.0, 2.4), c + Vector3(-1.05, 9.4, 0))
	cy("white", 0.62, 0.62, 1.0, c + Vector3(0, 3.45, -1.35), 24); cy("white", 0.62, 0.62, 1.0, c + Vector3(0, 3.45, 1.35), 24)      # мешки с пылью под разгрузкой
	bx("galv", Vector3(3.4, 0.05, 5.4), c + Vector3(0, 2.92, 0)); for e: Array in [[Vector3(-1.7, 2.95, -2.7), Vector3(1.7, 2.95, -2.7)], [Vector3(1.7, 2.95, -2.7), Vector3(1.7, 2.95, 2.7)], [Vector3(1.7, 2.95, 2.7), Vector3(-1.7, 2.95, 2.7)]]: rail(c + e[0], c + e[1])
	for sx: float in [-1.5, 1.5]:
		for sz: float in [-2.55, 0.0, 2.55]: ib("steel", c + Vector3(sx, -0.1, sz), c + Vector3(sx, 7.3, sz), 0.20, 0.20); bx("conc", Vector3(0.7, 0.6, 0.7), c + Vector3(sx, 0.0, sz)); bx("steel", Vector3(0.4, 0.03, 0.4), c + Vector3(sx, 0.32, sz))
		for h: float in [2.8, 7.2]: ib("steel", c + Vector3(sx, h, -2.6), c + Vector3(sx, h, 2.6), 0.20, 0.14)
		for q: Array in [[-2.55, 0.0], [2.55, 0.0]]: bar("steel", c + Vector3(sx, 0.4, q[0]), c + Vector3(sx, 2.7, q[1]), 0.07, 0.07); bar("steel", c + Vector3(sx, 3.0, q[1]), c + Vector3(sx, 7.1, q[0]), 0.07, 0.07)
	for sz: float in [-2.55, 0.0, 2.55]: for h: float in [2.8, 7.2]: ib("steel", c + Vector3(-1.5, h, sz), c + Vector3(1.5, h, sz), 0.20, 0.14)
	# вентилятор-улитка с двигателем и вытяжная труба с растяжками к стене
	var v := Vector3(c.x + 3.2, y, c.z); bx("conc", Vector3(2.2, 0.5, 4.2), v + Vector3(0, 0.1, 1.0)); var hub := F * Transform3D(Basis(Vector3.RIGHT, PI / 2.0), v + Vector3(0, 1.45, 0.3)); var cm := CylinderMesh.new(); cm.top_radius = 1.0; cm.bottom_radius = 1.0; cm.height = 0.8; cm.radial_segments = 40; k._append(M.grey, cm.get_mesh_arrays(), hub)
	cm = CylinderMesh.new(); cm.top_radius = 0.30; cm.bottom_radius = 0.30; cm.height = 0.95; cm.radial_segments = 28; k._append(M.trim, cm.get_mesh_arrays(), F * Transform3D(Basis(Vector3.RIGHT, PI / 2.0), v + Vector3(0, 1.45, 1.75))); bx("steel", Vector3(0.7, 0.8, 1.2), v + Vector3(0, 0.75, 1.75)); for i in 9: bx("trim", Vector3(0.66, 0.015, 0.8), v + Vector3(0, 1.45, 1.75), Vector3(0, 0, i * PI / 9.0))
	var s := v + Vector3(0, 0, -1.6); tb("grey", bend([v + Vector3(0, 1.0, 0.0), v + Vector3(0, 1.0, -1.6), s + Vector3(0, 21.0, 0)], 0.6), 0.48, 26); for h: float in [6.0, 11.0, 16.0, 20.6]: cy("grey", 0.53, 0.53, 0.09, s + Vector3(0, h, 0), 26)
	for h: float in [6.0, 11.0]: bar("steel", s + Vector3(-0.5, h, 0), Vector3(X1, y + h, s.z), 0.08, 0.08); bar("steel", s + Vector3(-0.4, h - 0.2, 0), Vector3(X1, y + h, s.z + 2.0), 0.06, 0.06)

# ---------- галерея ----------
func _frame(a: Vector3, b: Vector3) -> Transform3D: var z := (b - a).normalized(); var x := Vector3.UP.cross(z).normalized(); return Transform3D(Basis(x, z.cross(x), z), a)
## Лента: жёлоб из трёх полос, ролики, рама; ore — руда на ленте
func _belt(s0: float, s1: float, w: float, y: float, ore: bool) -> void:
	bx("belt", Vector3(w * 0.40, 0.016, s1 - s0), Vector3(0, y, (s0 + s1) * 0.5)); bx("belt", Vector3(w * 0.75, 0.014, s1 - s0), Vector3(0, y - 0.42, (s0 + s1) * 0.5))
	for sd: float in [-1.0, 1.0]: bx("belt", Vector3(w * 0.34, 0.016, s1 - s0), Vector3(sd * w * 0.345, y + w * 0.085, (s0 + s1) * 0.5), Vector3(0, 0, sd * 0.52)); bx("steel", Vector3(0.08, 0.20, s1 - s0), Vector3(sd * w * 0.62, y - 0.20, (s0 + s1) * 0.5))
	var s := s0 + 0.5; while s < s1:
		tb("galv", [Vector3(-w * 0.2, y - 0.07, s), Vector3(w * 0.2, y - 0.07, s)], 0.055, 10); for sd: float in [-1.0, 1.0]: tb("galv", [Vector3(sd * w * 0.21, y - 0.065, s), Vector3(sd * w * 0.52, y + w * 0.115, s)], 0.055, 10); bar("steel", Vector3(sd * w * 0.62, y - 0.16, s), Vector3(sd * w * 0.56, y + w * 0.17, s), 0.05, 0.05)
		s += 1.2
	if not ore: return
	var r := RandomNumberGenerator.new(); r.seed = 77; s = s0 + 0.3
	while s < s1 - 0.2:
		var sz := 0.10 + 0.26 * pow(r.randf(), 1.7); var X := Transform3D(Basis.from_euler(Vector3(r.randf() * TAU, r.randf() * TAU, 0)).scaled(Vector3.ONE * sz), Vector3(r.randf_range(-0.22, 0.22) * w, y + sz * 0.38, s)); var m := RockShapes.hull(r.randi() % 8); if m != null: k._append(M.ore, m.surface_get_arrays(0), F * X)
		s += sz * r.randf_range(0.28, 0.7)
func _gallery() -> void:
	var a := Vector3(HOP.x, g0 + 0.55, HOP.z + 2.6); var b := Vector3(HOP.x, g0 + 11.2, Z1 - 0.3); F = _frame(a, b); var L := a.distance_to(b); var s0 := 9.4; var wd := 3.0; var h := 2.55; var X := Vector3.RIGHT; var Y := Vector3.UP; var Z := Vector3.BACK
	_belt(0.0, L, 1.2, 0.55, true); tb("steel", [Vector3(-0.72, 0.40, 0.15), Vector3(0.72, 0.40, 0.15)], 0.26, 24)      # хвостовой барабан
	for sd: float in [-1.0, 1.0]:
		ib("steel", Vector3(sd * wd * 0.5, -0.28, 5.0), Vector3(sd * wd * 0.5, -0.28, L), 0.30, 0.18); ib("steel", Vector3(sd * wd * 0.5, h, s0), Vector3(sd * wd * 0.5, h, L), 0.20, 0.16)
		var s := s0; var i := 0; while s < L - 0.5: bar("steel", Vector3(sd * 1.57, -0.2, s), Vector3(sd * 1.57, h, s), 0.09, 0.09); s += 2.6; i += 1
		for q in int(s0 / 1.8): bar("steel", Vector3(sd * 0.75, 0.25, 0.4 + q * 1.8), Vector3(sd * 0.75, -0.75 if q < 3 else -0.30, 0.4 + q * 1.8), 0.10, 0.10)
	var H := []; var q := 1.6; while q < L - s0 - 2.0: H.append(Rect2(q, 1.15, 1.3, 0.75)); q += 3.9
	var LL := L - s0; var HR := H.map(func(r: Rect2) -> Rect2: return Rect2(LL - r.end.x, r.position.y, r.size.x, r.size.y))
	clad("wall", Vector3(1.62, -0.05, L), -Z, Y, LL, h + 0.05, HR, 0.0, 0.20, 0.035); clad("wall", Vector3(-1.62, -0.05, s0), Z, Y, LL, h + 0.05, H, 0.0, 0.20, 0.035)
	for r: Rect2 in HR: win(Vector3(1.62, -0.05, L), -Z, Y, r, 1)
	for r: Rect2 in H: win(Vector3(-1.62, -0.05, s0), Z, Y, r, 1)
	var t := deg_to_rad(14.0); var c := Vector3(-cos(t), sin(t), 0); var sl := 1.85 / cos(t); clad("blue", Vector3(1.85, h - 0.02, L), -Z, c, LL + 0.3, sl, [], 0.0, 0.20, 0.03); clad("blue", Vector3(-1.85, h - 0.02, s0 - 0.3), Z, Vector3(cos(t), sin(t), 0), LL + 0.3, sl, [], 0.0, 0.20, 0.03)
	bx("trim", Vector3(0.5, 0.03, LL + 0.3), Vector3(0, h + 1.85 * tan(t) + 0.02, (s0 + L) * 0.5 - 0.15)); bx("galv", Vector3(wd, 0.05, LL), Vector3(0, -0.08, (s0 + L) * 0.5)); bx("wall", Vector3(wd + 0.2, 0.03, LL), Vector3(0, -0.13, (s0 + L) * 0.5))
	for sd: float in [-1.0, 1.0]: bx("wall", Vector3(0.62, h, 0.05), Vector3(sd * 1.28, h * 0.5, s0)); bx("trim", Vector3(0.05, h, 0.10), Vector3(sd * 0.96, h * 0.5, s0))      # торец с проёмом под ленту и проход
	bx("wall", Vector3(3.2, 0.55, 0.05), Vector3(0, h - 0.10, s0)); for sd: float in [-1.0, 1.0]: bar("trim", Vector3(sd * 1.66, -0.10, s0), Vector3(sd * 1.66, -0.10, L), 0.05, 0.20)
	# опоры: наклонные стойки, распорки, крестовые связи, фундаменты
	var G_ := F; F = Transform3D.IDENTITY
	for s: float in [12.0, 22.5, 33.0, 43.5]:
		var P := []; for sd: float in [-1.0, 1.0]: var tp := G_ * Vector3(sd * 1.5, -0.44, s); var gy := T.height_at(tp.x, tp.z); var ft := Vector3(tp.x + (tp.x - HOP.x) * 0.10 * (tp.y - gy) / 1.5, gy + 0.25, tp.z); P.append([tp, ft]); ib("steel", ft, tp, 0.26, 0.24); bx("conc", Vector3(1.0, 0.9, 1.0), ft - Vector3(0, 0.45, 0)); bx("steel", Vector3(0.5, 0.03, 0.5), ft + Vector3(0, 0.015, 0))
		var ht: float = P[0][0].y - P[0][1].y; var n := maxi(1, roundi(ht / 3.2))
		for i in n:
			var u0 := float(i) / n; var u1 := float(i + 1) / n; var l0: Vector3 = P[0][1].lerp(P[0][0], u0); var l1: Vector3 = P[0][1].lerp(P[0][0], u1); var r0: Vector3 = P[1][1].lerp(P[1][0], u0); var r1: Vector3 = P[1][1].lerp(P[1][0], u1)
			bar("steel", l1, r1, 0.12, 0.14); bar("steel", l0, r1, 0.07, 0.07); bar("steel", r0, l1, 0.07, 0.07)
			for e: Vector3 in [l1, r1]: bx("steel", Vector3(0.42, 0.42, 0.018), e)

# ---------- бункер под погрузчик ----------
func _hopper() -> void:
	var c := Vector3(HOP.x, g0, HOP.z); var top := Vector2(3.1, 2.6); var bot := Vector2(0.75, 1.5); var yt := 3.0; var yb := 1.45
	for q: Array in [[Vector3(1, 0, 0), top.x, bot.x, top.y, bot.y], [Vector3(-1, 0, 0), top.x, bot.x, top.y, bot.y], [Vector3(0, 0, 1), top.y, bot.y, top.x, bot.x], [Vector3(0, 0, -1), top.y, bot.y, top.x, bot.x]]:
		var n: Vector3 = q[0]; var s := Vector3.UP.cross(n); var a := c + n * float(q[1]) + Vector3(0, yt, 0); var b := c + n * float(q[2]) + Vector3(0, yb, 0); var V := PackedVector3Array([a - s * float(q[3]), a + s * float(q[3]), b + s * float(q[4]), b - s * float(q[4])]); var nr := (V[1] - V[0]).cross(V[3] - V[0]).normalized()
		for sd in 2:      # лист 16 мм: изнанка и лицо
			var N := PackedVector3Array(); for i in 4: N.append(nr if sd == 0 else -nr)
			var W := PackedVector3Array(); for p in V: W.append(p + nr * (0.008 if sd == 0 else -0.008))
			var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = W; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]); arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 2, 1, 0, 3, 2] if sd == 0 else [0, 1, 2, 0, 2, 3]); k._append(M.yellow if (nr.dot(n) > 0.0) == (sd == 0) else M.galv, arr, Transform3D.IDENTITY)
		for i in 7: var t := (i - 3) / 3.2; bar("yellow", a + s * float(q[3]) * t + n * 0.05, b + s * float(q[4]) * t + n * 0.05, 0.02, 0.12)      # рёбра жёсткости
		bar("yellow", a - s * float(q[3]), a + s * float(q[3]), 0.16, 0.16)
		if n.x < 0.5:      # три борта выше: погрузчик подходит с востока, от штабеля
			bx("yellow", Vector3(0.02 if absf(n.x) > 0.5 else top.x * 2.0, 1.1, 0.02 if absf(n.z) > 0.5 else top.y * 2.0), c + n * float(q[1]) + Vector3(0, yt + 0.6, 0)); for i in 5: var e := s * float(q[3]) * (i - 2) / 2.05; bar("yellow", a + e + n * 0.06, a + e + n * 0.06 + Vector3(0, 1.1, 0), 0.10, 0.02)
			bar("yellow", a - s * float(q[3]) + Vector3(0, 1.15, 0), a + s * float(q[3]) + Vector3(0, 1.15, 0), 0.10, 0.10)
	for i in 9: ib("galv", c + Vector3(-top.x, yt + 0.02, -2.2 + i * 0.55), c + Vector3(top.x, yt + 0.02, -2.2 + i * 0.55), 0.20, 0.09)      # колосники
	for sx: float in [-1.0, 1.0]: for sz: float in [-1.0, 1.0]:
		var p := c + Vector3(sx * 2.95, 0, sz * 2.45); ib("steel", p, p + Vector3(0, yt - 0.1, 0), 0.24, 0.24); bx("conc", Vector3(0.9, 0.7, 0.9), p - Vector3(0, 0.1, 0))
	for sz: float in [-1.0, 1.0]: bar("steel", c + Vector3(-2.95, 0.4, sz * 2.45), c + Vector3(-1.2, 2.2, sz * 2.45), 0.08, 0.08); bar("steel", c + Vector3(2.95, 0.4, sz * 2.45), c + Vector3(1.2, 2.2, sz * 2.45), 0.08, 0.08)
	bx("steel", Vector3(1.6, 0.35, 3.2), c + Vector3(0, yb - 0.10, 0.0)); bx("trim", Vector3(0.7, 0.5, 0.9), c + Vector3(-1.35, yb - 0.15, 0.6)); tb("trim", [c + Vector3(-1.75, yb - 0.15, 0.6), c + Vector3(-2.6, yb - 0.15, 0.6)], 0.24, 22)      # питатель, редуктор, двигатель
	# подпорная стенка из блоков ФБС со стороны погрузчика и колесоотбой
	var r := RandomNumberGenerator.new(); r.seed = 5
	for i in 4: for j in 2:
		bx("conc", Vector3(0.6, 0.58, 2.36), c + Vector3(4.2 + r.randf_range(-0.02, 0.02), 0.29 + j * 0.6 - 0.12, -3.6 + i * 2.4 + (0.0 if j == 0 else 0.6)), Vector3(0, r.randf_range(-0.012, 0.012), 0))
	var L := Label3D.new(); L.text = "ПРИЁМНЫЙ БУНКЕР\nГАБАРИТ КУСКА ДО 550 мм"; L.font_size = 64; L.outline_size = 0; L.pixel_size = 0.0036; L.modulate = Color(0.06, 0.06, 0.06); L.shaded = true; L.double_sided = false; add_child(L); L.position = c + Vector3(0, yt + 0.62, top.y + 0.03)

# ---------- отводящий конвейер и дроблёная руда ----------
func _outgoing() -> void:
	var a := Vector3(X0 + 0.8, g0 + 1.75, OUT_HEAD.z); var b := Vector3(OUT_HEAD.x, g0 + OUT_HEAD.y, OUT_HEAD.z); F = _frame(a, b); var L := a.distance_to(b); _belt(0.0, L, 0.9, 0.55, true)
	for sd: float in [-1.0, 1.0]:
		bar("steel", Vector3(sd * 0.75, -0.55, 0), Vector3(sd * 0.75, -0.55, L), 0.10, 0.10); bar("steel", Vector3(sd * 0.75, 0.30, 0), Vector3(sd * 0.75, 0.30, L), 0.10, 0.10)
		var s := 0.0; var up := true; while s < L - 0.6: bar("steel", Vector3(sd * 0.75, -0.55, s), Vector3(sd * 0.75, 0.30, s), 0.06, 0.06); bar("steel", Vector3(sd * 0.75, -0.55 if up else 0.30, s), Vector3(sd * 0.75, 0.30 if up else -0.55, minf(s + 1.4, L)), 0.05, 0.05); up = not up; s += 1.4
	var q := 3.0; while q < L - 1.6:      # полукруглые укрытия из гнутого листа, через секцию — открыто
		for i in 10: _arc(PI * i / 10.0, PI * (i + 1) / 10.0, q, q + 2.2)
		q += 2.8
	bx("galv", Vector3(0.75, 0.04, L), Vector3(1.25, 0.0, L * 0.5)); rail(Vector3(1.62, 0.02, 0.6), Vector3(1.62, 0.02, L), 1.6); s_brk(L)
	tb("steel", [Vector3(-0.55, 0.40, L - 0.1), Vector3(0.55, 0.40, L - 0.1)], 0.32, 26); bx("trim", Vector3(0.55, 0.5, 0.8), Vector3(-1.05, 0.40, L - 0.4)); bx("grey", Vector3(1.5, 1.2, 0.05), Vector3(0, 0.55, L + 0.75)); for sd: float in [-1.0, 1.0]: bx("grey", Vector3(0.05, 1.2, 1.1), Vector3(sd * 0.73, 0.55, L + 0.2))
	var G_ := F; F = Transform3D.IDENTITY
	for s: float in [8.5, 17.0]:
		var P := []; for sd: float in [-1.0, 1.0]: var tp := G_ * Vector3(sd * 0.75, -0.62, s); var gy := T.height_at(tp.x, tp.z); var ft := Vector3(tp.x, gy + 0.2, tp.z + (tp.z - OUT_HEAD.z) * 0.12 * (tp.y - gy)); P.append([tp, ft]); ib("steel", ft, tp, 0.20, 0.18); bx("conc", Vector3(0.8, 0.8, 0.8), ft - Vector3(0, 0.4, 0))
		bar("steel", P[0][1].lerp(P[0][0], 0.5), P[1][1].lerp(P[1][0], 0.5), 0.09, 0.09); bar("steel", P[0][1], P[1][1].lerp(P[1][0], 0.5), 0.06, 0.06); bar("steel", P[1][1].lerp(P[1][0], 0.5), P[0][0], 0.06, 0.06)
func s_brk(L: float) -> void: var s := 0.6; while s < L: bar("steel", Vector3(0.75, -0.05, s), Vector3(1.62, -0.05, s), 0.05, 0.08); bar("steel", Vector3(0.75, -0.50, s), Vector3(1.55, -0.08, s), 0.04, 0.04); s += 1.6
func _arc(t0: float, t1: float, z0: float, z1: float) -> void:
	var V := PackedVector3Array(); var N := PackedVector3Array(); var I := PackedInt32Array(); var U := PackedVector2Array()
	for sd in 2:
		var b := V.size(); var r := 0.70 if sd == 0 else 0.688
		for e: Array in [[t0, z0], [t1, z0], [t1, z1], [t0, z1]]: V.append(Vector3(cos(e[0]) * r, 0.62 + sin(e[0]) * r * 0.9, e[1])); N.append(Vector3(cos(e[0]), sin(e[0]), 0) * (1.0 if sd == 0 else -1.0)); U.append(Vector2.ZERO)
		I.append_array([b, b + 1, b + 2, b, b + 2, b + 3] if sd == 1 else [b, b + 2, b + 1, b, b + 3, b + 2])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; k._append(M.grey, arr, F)

# ---------- прожекторы: над воротами, у бункера, на отводящем конвейере; включает то же фотореле, что и фонари ----------
var lamps: Array[SpotLight3D] = []; var _dark := false; var _t := 0.0; var _lens: StandardMaterial3D
func _lamps() -> void:
	_lens = StandardMaterial3D.new(); _lens.albedo_color = Color(0.75, 0.76, 0.78); _lens.roughness = 0.2; _lens.emission_enabled = true; _lens.emission = Color(1.0, 0.95, 0.86); _lens.emission_energy_multiplier = 0.0; M["lens"] = _lens
	for q: Array in [[Vector3(X0 + 5.5, g0 + 8.0, Z1 + 0.5), Vector3(0, -1.0, 0.75)], [Vector3(X0 + 13.0, g0 + 8.0, Z1 + 0.5), Vector3(0.1, -1.0, 0.75)], [Vector3(HOP.x - 1.7, g0 + 5.6, HOP.z - 8.0), Vector3(0.25, -0.62, 0.8)], [Vector3(OUT_HEAD.x + 1.2, g0 + 10.2, OUT_HEAD.z + 0.9), Vector3(-0.35, -1.0, 0.5)]]:
		var d: Vector3 = (q[1] as Vector3).normalized(); var x := Vector3.UP.cross(d).normalized(); F = Transform3D(Basis(x, d.cross(x), d), q[0]); bx("dark", Vector3(0.36, 0.28, 0.07), Vector3.ZERO); bx("lens", Vector3(0.31, 0.23, 0.01), Vector3(0, 0, 0.037)); F = Transform3D.IDENTITY; bar("steel", q[0], q[0] - Vector3(0, 0.1, 0.5 if q[0].z > -251.0 else 0.0) , 0.04, 0.04)
		var s := SpotLight3D.new(); s.light_energy = 14.0; s.spot_angle = 62.0; s.spot_range = 34.0; s.spot_angle_attenuation = 0.6; s.light_color = Color(1.0, 0.95, 0.86); s.visible = false; add_child(s); s.look_at_from_position(q[0] + d * 0.06, q[0] + d * 2.0, Vector3.UP); lamps.append(s)
func _process(dt: float) -> void:
	_t -= dt; if _t > 0.0 or TownProps.me == null: return
	_t = 1.0; if TownProps.me._dark == _dark: return
	_dark = TownProps.me._dark; _lens.emission_energy_multiplier = 9.0 if _dark else 0.0
	for s in lamps: s.visible = _dark
