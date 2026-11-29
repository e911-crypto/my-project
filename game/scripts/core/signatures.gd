class_name Signatures
## База из 100 индивидуальных росписей. Каждому сотруднику закреплена своя (по порядковому номеру в штате);
## на всех его документах она одинаковая. 8 типов почерка × параметры (наклон, размах, нажим, росчерк, цвет чернил).

const N := 100
const INKS := [Color(0.08, 0.14, 0.55), Color(0.1, 0.2, 0.7), Color(0.25, 0.1, 0.5), Color(0.05, 0.05, 0.08), Color(0.05, 0.25, 0.6), Color(0.15, 0.12, 0.45)]
static var _cache := {}

## Номер росписи в базе для сотрудника
static func index_of(name: String) -> int:
	if G and G.staff:
		for p in G.staff.people:
			if p.name == name: return (int(p.id) - 1) % N
	return absi(hash(name)) % N

static func tex(name: String) -> ImageTexture:
	var idx := index_of(name)
	if _cache.has(idx): return _cache[idx]
	var t := make(idx)
	_cache[idx] = t
	return t

## Роспись №idx из базы
static func make(idx: int) -> ImageTexture:
	var W := 300; var H := 90
	var img := Image.create(W, H, false, Image.FORMAT_RGBA8); img.fill(Color(1, 1, 1, 0))
	var r := RandomNumberGenerator.new(); r.seed = 7919 * (idx + 1)
	var kind := idx % 8
	var ink: Color = INKS[(idx / 8) % INKS.size()]
	var pen := 1.1 + (idx % 5) * 0.25
	var slant := r.randf_range(-0.15, 0.55)
	var base := r.randf_range(52.0, 64.0)
	var pts: Array = []
	var x := r.randf_range(8.0, 24.0)
	match kind:
		0:   # петлистая пропись
			pts += _loop(Vector2(x, base), r.randf_range(30, 44), 9.0, slant); x += 22.0
			for i in r.randi_range(6, 10):
				var amp := r.randf_range(6, 15)
				for j in 9:
					var tt := j / 8.0
					pts.append(Vector2(x + tt * 12.0 + amp * slant * sin(tt * PI) - sin(tt * TAU) * 3.0, base - amp * sin(tt * PI) - (1.0 - cos(tt * TAU)) * 2.5))
				x += 12.0 + r.randf() * 3.0
		1:   # угловатая (острые пики)
			pts.append(Vector2(x, base))
			for i in r.randi_range(8, 13):
				var h := r.randf_range(10, 34)
				pts.append(Vector2(x + 5.0 + h * slant, base - h)); x += r.randf_range(9, 15); pts.append(Vector2(x, base))
		2:   # крупная заглавная с росчерком и двойным подчёркиванием
			pts += _loop(Vector2(x, base), r.randf_range(44, 58), 14.0, slant); x += 30.0
			for i in 5: pts.append(Vector2(x + i * 9.0, base - r.randf_range(4, 12)))
			_stroke(img, pts, ink, pen); pts = []
			for k in 2: _stroke(img, [Vector2(12, base + 8 + k * 6), Vector2(170 + r.randf() * 60, base + 6 + k * 7)], ink, pen * 0.8)
		3:   # две части: инициал + фамилия волной
			pts += _loop(Vector2(x, base), 30.0, 8.0, slant); _stroke(img, pts, ink, pen); pts = []
			x += 40.0
			for i in r.randi_range(7, 11):
				for j in 7:
					var tt := j / 6.0
					pts.append(Vector2(x + tt * 11.0, base - r.randf_range(8, 13) * sin(tt * PI)))
				x += 11.0
		4:   # высокие штрихи и кружок на конце
			for i in r.randi_range(6, 10):
				var h := r.randf_range(22, 44)
				pts.append(Vector2(x, base)); pts.append(Vector2(x + h * slant * 0.5, base - h)); pts.append(Vector2(x + 4, base)); x += r.randf_range(10, 16)
			_stroke(img, pts, ink, pen); pts = []
			for j in 17:
				var a := j / 16.0 * TAU
				pts.append(Vector2(x + 8 + cos(a) * 8, base - 10 + sin(a) * 8))
		5:   # спираль и длинная черта с засечкой
			for j in 26:
				var a := j / 25.0 * TAU * 1.6
				var rr := 3.0 + j * 0.6
				pts.append(Vector2(x + 16 + cos(a) * rr, base - 18 + sin(a) * rr))
			pts.append(Vector2(x + 30, base - 6)); pts.append(Vector2(W - r.randf_range(30, 70), base - 12 - slant * 10)); pts.append(Vector2(W - 40, base - 2))
		6:   # компактный завиток
			var cx := x + 60.0
			for j in 60:
				var a := j / 59.0 * TAU * 3.0
				pts.append(Vector2(cx + cos(a) * (18 + j * 0.5) + j * 1.2, base - 18 + sin(a) * (10 + r.randf() * 3)))
		7:   # волна с перечёркиванием
			for j in 70:
				var tt := j / 69.0
				pts.append(Vector2(x + tt * 210.0, base - 14 - sin(tt * TAU * r.randf_range(3.0, 5.0)) * r.randf_range(8, 14)))
			_stroke(img, pts, ink, pen); pts = []
			pts = [Vector2(x + 20, base + 4), Vector2(x + 200, base - 34)]
	if not pts.is_empty(): _stroke(img, pts, ink, pen)
	# росчерк (у части базы)
	if (idx / 3) % 2 == 0:
		var fl := []
		var ex := minf(x, W - 20.0)
		for i in 14:
			var tt := i / 13.0
			fl.append(Vector2(lerpf(ex, r.randf_range(15, 60), tt), base + 6 + sin(tt * PI) * r.randf_range(6, 12)))
		_stroke(img, fl, ink, pen * 0.85)
	return ImageTexture.create_from_image(img)

static func _loop(o: Vector2, h: float, w: float, slant: float) -> Array:
	var out := []
	for i in 22:
		var a := i / 21.0 * TAU * 1.05
		out.append(Vector2(o.x + sin(a) * w + a * 2.2 + h * slant * (1.0 - cos(a)) * 0.25, o.y - (1.0 - cos(a)) * 0.5 * h))
	return out

static func _stroke(img: Image, pts: Array, c: Color, r: float) -> void:
	for i in range(1, pts.size()):
		var a: Vector2 = pts[i - 1]; var b: Vector2 = pts[i]
		var n := int(ceil(a.distance_to(b) * 1.5)) + 1
		for k in n:
			var p := a.lerp(b, float(k) / n)
			var rr := r * (0.75 + 0.5 * absf(sin(float(i) * 0.7)))   # нажим пера
			for dy in range(-3, 4):
				for dx in range(-3, 4):
					var q := Vector2i(int(p.x) + dx, int(p.y) + dy)
					if q.x < 0 or q.y < 0 or q.x >= img.get_width() or q.y >= img.get_height(): continue
					var al := clampf(rr - (Vector2(q) - p).length() + 0.5, 0.0, 1.0)
					if al <= 0.0: continue
					var old := img.get_pixelv(q)
					img.set_pixelv(q, Color(c.r, c.g, c.b, maxf(old.a, al)))
