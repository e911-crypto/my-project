class_name Signatures
## Игровые росписи: у каждого сотрудника своя роспись (синие чернила), однозначно зависящая от ФИО —
## одинаковая на всех его документах. Рисуется процедурно: заглавная петля, связная «пропись», росчерк.

static var _cache := {}

static func tex(name: String) -> ImageTexture:
	if _cache.has(name): return _cache[name]
	var W := 300; var H := 90
	var img := Image.create(W, H, false, Image.FORMAT_RGBA8)
	img.fill(Color(1, 1, 1, 0))
	var rng := RandomNumberGenerator.new(); rng.seed = hash(name)
	var ink := Color(0.08, 0.14, 0.55, 1.0)
	var pts: Array = []
	# заглавная буква: высокая петля
	var x := 14.0 + rng.randf() * 10.0; var base := 58.0 + rng.randf() * 6.0
	var hcap := 34.0 + rng.randf() * 14.0
	for i in 22:
		var a := float(i) / 21.0 * TAU * 1.05
		pts.append(Vector2(x + sin(a) * (8.0 + rng.randf() * 1.5) + a * 2.2, base - (1.0 - cos(a)) * 0.5 * hcap))
	x += 18.0
	# связная пропись: волны и маленькие петли (по буквам фамилии)
	var letters: int = clampi(name.split(" ")[0].length(), 5, 11)
	var slant := 0.25 + rng.randf() * 0.25
	for li in letters:
		var amp := 7.0 + rng.randf() * 9.0
		var loop := rng.randf() < 0.35
		for j in 9:
			var t := float(j) / 8.0
			var yy := base - amp * sin(t * PI)
			var xx := x + t * 13.0 + (amp * slant * sin(t * PI))
			if loop: xx -= sin(t * TAU) * 4.0; yy -= (1.0 - cos(t * TAU)) * 3.0
			pts.append(Vector2(xx, yy))
		x += 13.0 + rng.randf() * 4.0
		if x > W - 50: break
	# росчерк: возврат под подписью и завиток
	var ex := x; var ey := base + 4.0
	for i in 16:
		var t := float(i) / 15.0
		pts.append(Vector2(lerpf(ex, 20.0 + rng.randf() * 20.0, t), ey + sin(t * PI) * (8.0 + rng.randf() * 6.0) + t * 6.0))
	_stroke(img, pts, ink, 1.5)
	var tx := ImageTexture.create_from_image(img)
	_cache[name] = tx
	return tx

static func _stroke(img: Image, pts: Array, c: Color, r: float) -> void:
	for i in range(1, pts.size()):
		var a: Vector2 = pts[i - 1]; var b: Vector2 = pts[i]
		var n := int(ceil(a.distance_to(b) * 1.5)) + 1
		for k in n:
			var p := a.lerp(b, float(k) / n)
			var rr := r * (0.75 + 0.5 * absf(sin(float(i) * 0.7)))   # нажим пера
			for dy in range(-2, 3):
				for dx in range(-2, 3):
					var q := Vector2i(int(p.x) + dx, int(p.y) + dy)
					if q.x < 0 or q.y < 0 or q.x >= img.get_width() or q.y >= img.get_height(): continue
					var d := Vector2(q) - p
					var al := clampf(rr - d.length() + 0.5, 0.0, 1.0)
					if al <= 0.0: continue
					var old := img.get_pixelv(q)
					img.set_pixelv(q, Color(c.r, c.g, c.b, maxf(old.a, al)))
