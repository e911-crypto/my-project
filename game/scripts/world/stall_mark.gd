class_name StallMark
extends RefCounted
## Место самосвала на линии готовности: указатель с бортовым номером и отбойный брус. Размеры — ОЦЕНКА по обычным изделиям:
## стойки — оцинкованная труба Ø60 в бетонных стаканах, щиток — лист 2 мм с отбортовкой на двух направляющих и хомутах, брус — железобетонный 4,5 × 0,5 × 0,42 м с фасками и монтажными петлями.

static func sign_(p: SiteProps, x: float, z: float, rot: float, num: String) -> void:
	var k: Kit = p.k
	var b: Basis = Basis(Vector3.UP, rot)
	var y: float = p._y(x, z)
	var zn: Material = TownProps.mat("zinc")
	var cn: Material = TownProps.mat("concrete")
	var w: float = 0.96
	var h: float = 0.56
	var c: Vector3 = Vector3(x, y + 1.92, z)
	for s: float in [-1.0, 1.0]:
		var q: Vector3 = Vector3(x, y, z) + b * Vector3(s * 0.33, 0.0, -0.062)
		k.cyl(zn, 0.030, 0.030, 2.24, q + Vector3(0, 1.08, 0), Vector3.ZERO, 20)
		k.cyl(TownProps.mat("dark"), 0.032, 0.033, 0.022, q + Vector3(0, 2.206, 0), Vector3.ZERO, 20)      # заглушка трубы
		k.cyl(cn, 0.150, 0.175, 0.16, q + Vector3(0, 0.02, 0), Vector3.ZERO, 22)
		for t: float in [-0.17, 0.17]:      # хомут: лента вокруг трубы, два болта к направляющей
			k.cyl(zn, 0.0335, 0.0335, 0.030, Vector3(q.x, c.y + t, q.z), Vector3.ZERO, 20)
			for e: float in [-1.0, 1.0]:
				k.box(zn, Vector3(0.022, 0.030, 0.006), Vector3(q.x, c.y + t, q.z) + b * Vector3(e * 0.043, 0, 0.026), Vector3(0, rot, 0))
				k.cyl(TownProps.mat("steel"), 0.0075, 0.0075, 0.012, Vector3(q.x, c.y + t, q.z) + b * Vector3(e * 0.043, 0, 0.018), Vector3(PI / 2.0, rot, 0), 6)
	for t: float in [-0.17, 0.17]:
		k.box(zn, Vector3(0.86, 0.034, 0.024), c + b * Vector3(0, t, -0.020), Vector3(0, rot, 0))
	k.box(zn, Vector3(w, h, 0.003), c + b * Vector3(0, 0, -0.0065), Vector3(0, rot, 0))
	k.box(TownProps.mat("white"), Vector3(w - 0.004, h - 0.004, 0.002), c + b * Vector3(0, 0, -0.0040), Vector3(0, rot, 0))
	p._rim(c + b * Vector3(0, 0, -0.004), b, w, h)
	for s: float in [-1.0, 1.0]:      # чёрная рамка плёнкой
		k.box(TownProps.mat("dark"), Vector3(w - 0.07, 0.016, 0.0008), c + b * Vector3(0, s * (h * 0.5 - 0.043), -0.0026), Vector3(0, rot, 0))
		k.box(TownProps.mat("dark"), Vector3(0.016, h - 0.07, 0.0008), c + b * Vector3(s * (w * 0.5 - 0.043), 0, -0.0026), Vector3(0, rot, 0))
	p._text(num, c + b * Vector3(0, 0.035, 0.0), rot, 0.30, Color(0.03, 0.03, 0.03))
	p._text("HD785-7", c + b * Vector3(0, -0.175, 0.0), rot, 0.072, Color(0.03, 0.03, 0.03))

static func beam(p: SiteProps, x: float, z: float) -> void:
	var k: Kit = p.k
	var cn: Material = TownProps.mat("concrete")
	var y: float = p._y(x, z)
	var g: float = 0.045
	var pts: PackedVector2Array = PackedVector2Array([Vector2(-0.25, -0.10), Vector2(0.25, -0.10), Vector2(0.25, 0.30), Vector2(0.25 - g, 0.30 + g), Vector2(-0.25 + g, 0.30 + g), Vector2(-0.25, 0.30)])
	k.profile(cn, pts, 4.5, 0.0, 0.03, Transform3D(Basis(Vector3.UP, PI / 2.0 * 0.0), Vector3(x, y, z)))
	for s: float in [-1.0, 1.0]:      # монтажные петли: пруток Ø14
		var o: Vector3 = Vector3(x + s * 1.35, y + 0.335, z)
		k.tube(TownProps.mat("cast"), [o + Vector3(-0.055, 0, 0), o + Vector3(-0.052, 0.050, 0), o + Vector3(-0.026, 0.082, 0), o + Vector3(0.026, 0.082, 0), o + Vector3(0.052, 0.050, 0), o + Vector3(0.055, 0, 0)], 0.007, 8)
	for i: int in 9:      # сигнальные полосы краской на грани к машине, часть стёрта колёсами
		if (i * 7 + int(x)) % 5 != 0:
			k.box(TownProps.mat("yellow"), Vector3(0.24, 0.30, 0.0012), Vector3(x - 2.0 + i * 0.5, y + 0.14, z - 0.2504))
