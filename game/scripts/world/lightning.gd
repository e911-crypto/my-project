class_name Lightning
extends RefCounted
## Молния: где ударила, форма канала, повторные разряды. Канал растёт сверху ломаными шагами, ветви уходят вниз и в стороны (угол 20–45°), к концам тускнеют.
## Около трёх четвертей вспышек остаются внутри облака — канала не видно, светится само облако ([Lightning](https://en.wikipedia.org/wiki/Lightning)); разряд повторяется 3–4 раза через 40–60 мс. Размеры ветвей и яркость — ОЦЕНКА.
static var tex: ImageTexture; static var a := Vector4.ZERO; static var b := Vector4(0, 0, 0, 0.0012); static var dist := 3000.0; static var kind := "cloud"
static var _strokes: Array = []; static var _seg: Array = []

## kind: ground — удар в землю, crawl — ползёт под облаками, cloud — внутри облака. az — азимут, rad (0 — на восток, +z — юг); r — расстояние, м; top — высота облаков, м
static func strike(kind_: String, az: float, r: float, top: float, seed_ := 0) -> void:
	kind = kind_; dist = r; _seg = []; var R := RandomNumberGenerator.new(); R.seed = seed_ if seed_ else randi(); _strokes = []; var t := 0.0
	for i in R.randi_range(2, 5): _strokes.append([t, R.randf_range(0.55, 1.0) if i else 1.0]); t += R.randf_range(0.040, 0.085)
	if kind == "cloud": a = Vector4(cos(az), sin(az), 0, 0); return
	var h := top * R.randf_range(0.95, 1.25)
	if kind == "ground": _grow(R, Vector2(R.randf_range(-0.12, 0.12) * h, h), Vector2(0, -8), 1.0, 0, h)
	else: _grow(R, Vector2(-1.2 * h, h * 0.96), Vector2(1.3 * h, h * R.randf_range(0.80, 1.0)), 0.85, 0, h * 1.6)
	_seg.sort_custom(func(x, y): return x[2] > y[2]); if _seg.size() > 250: _seg.resize(250)      # лишними бывают только самые тонкие ветви, ствол целый до земли
	var im := Image.create(256, 2, false, Image.FORMAT_RGBAF); var mx := 0.0; var y0 := 1e9; var y1 := -1e9
	for i in _seg.size():
		var s: Array = _seg[i]; var p: Vector2 = s[0] / r; var q: Vector2 = s[1] / r; im.set_pixel(i, 0, Color(p.x, p.y, q.x, q.y)); im.set_pixel(i, 1, Color(s[2], 0, 0, 0)); mx = maxf(mx, maxf(absf(p.x), absf(q.x))); y0 = minf(y0, minf(p.y, q.y)); y1 = maxf(y1, maxf(p.y, q.y))
	if tex == null: tex = ImageTexture.create_from_image(im)
	else: tex.update(im)
	a = Vector4(cos(az), sin(az), 0, _seg.size()); b = Vector4(mx, y0, y1, clampf(2.6 / r, 0.00035, 0.003)); RenderingServer.global_shader_parameter_set("bolt_tex", tex); RenderingServer.global_shader_parameter_set("bolt_b", b)
## Ломаная от p к q: смещения середин, каждые несколько звеньев — ветвь
static func _grow(R: RandomNumberGenerator, p: Vector2, q: Vector2, k: float, lev: int, h: float) -> void:
	var P: Array = [p, q]; var amp := p.distance_to(q) * (0.11 if lev == 0 else 0.15); var it := 6 if lev == 0 else (4 if lev == 1 else 3)
	for i in it:
		var N: Array = [P[0]]
		for j in P.size() - 1: var u: Vector2 = P[j]; var v: Vector2 = P[j + 1]; var n := (v - u).normalized().orthogonal(); N.append(u.lerp(v, R.randf_range(0.38, 0.62)) + n * R.randfn(0.0, amp * 0.55)); N.append(v)
		P = N; amp *= 0.54
	var m := P.size() - 1
	for j in m:
		var f := float(j) / m; var kk := k * (1.0 if lev == 0 else 1.0 - 0.85 * f); _seg.append([P[j], P[j + 1], kk])
		if lev < 2 and j > 1 and f < 0.85 and R.randf() < (0.17 if lev == 0 else 0.13):
			var d: Vector2 = (P[j + 1] - P[j]).normalized().rotated(R.randf_range(0.35, 0.85) * (1.0 if R.randf() < 0.5 else -1.0)); var L := h * R.randf_range(0.10, 0.38) * (1.0 - 0.6 * f) * (1.0 if lev == 0 else 0.45); _grow(R, P[j], P[j] + d * L, kk * R.randf_range(0.22, 0.5), lev + 1, h)
## Яркость t секунд спустя: каждый повторный разряд вспыхивает и гаснет за сотые доли секунды, после последнего канал тускло дотлевает
static func light(t: float) -> float:
	var x := 0.0; for s: Array in _strokes: if t >= s[0]: x = maxf(x, s[1] * (exp(-(t - s[0]) / 0.028) + 0.10 * exp(-(t - s[0]) / 0.16)))
	return x
static func put(k: float) -> void: a.z = k; RenderingServer.global_shader_parameter_set("bolt_a", a)
