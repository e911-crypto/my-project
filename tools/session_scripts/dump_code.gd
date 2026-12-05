# ---------- отвал вскрыши ----------
## Ярусы: [подошва — расстояние от контура отвала внутрь, м; высота яруса, м; заложение откоса, м (36° — угол естественного откоса)]
const DUMP_TIERS := [[0.0, 15.0, 20.5], [42.5, 15.0, 20.5], [88.0, 12.0, 16.4]]
var _dn: Array = []

func _dump_noise() -> void:
	if not _dn.is_empty(): return
	for sd in [31, 32, 33, 34]:
		var f := FastNoiseLite.new(); f.seed = sd; f.fractal_octaves = 3; _dn.append(f)
	_dn[0].frequency = 1.0 / 160.0     # крупные языки отсыпки по контуру
	_dn[1].frequency = 1.0 / 38.0      # мелкие языки у каждого яруса (свой рисунок бровки)
	_dn[2].frequency = 1.0             # промоины и полосы породы вдоль линии падения
	_dn[3].frequency = 1.0 / 9.0       # неровности поверхности
	_dn[2].fractal_octaves = 2

## Глубина точки внутри контура отвала (скруглённый прямоугольник) и сторона откоса: 0 — север/юг, 1 — запад/восток
func _dump_depth(x: float, z: float) -> Vector2:
	var D := Layout.DUMP_BODY
	var cx: float = (D.x0 + D.x1) * 0.5; var cz: float = (D.z0 + D.z1) * 0.5
	var hx: float = (D.x1 - D.x0) * 0.5; var hz: float = (D.z1 - D.z0) * 0.5; var r: float = D.r
	var qx := absf(x - cx) - (hx - r); var qz := absf(z - cz) - (hz - r)
	var sdf := Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - r
	return Vector2(-sdf, _sm(-12.0, 12.0, qx - qz))

## Промоины на откосе: узкие борозды вдоль линии падения (ширина 4–10 м), рисунок вдоль бровки
func _dump_rill(x: float, z: float, side: float) -> float:
	var a := _dn[2].get_noise_2d(x * 0.11, z * 0.012)
	var b := _dn[2].get_noise_2d(z * 0.11 + 500.0, x * 0.012)
	return lerpf(a, b, side)

func _build_dump() -> void:
	_dump_noise()
	dump_k.resize(n * n); dump_k.fill(0)
	var DB := Layout.DUMP_BOX
	_for_box(DB.x0, DB.z0, DB.x1, DB.z1, func(k: int, x: float, z: float):
		var dd := _dump_depth(x, z)
		if dd.x < -40.0: return
		var big: float = _dn[0].get_noise_2d(x, z) * 11.0
		var H := 0.0; var kind := 0; var t_first := 0.0; var slope_m := 0.0
		for ti in DUMP_TIERS.size():
			var T: Array = DUMP_TIERS[ti]
			var dl: float = dd.x + big + _dn[1].get_noise_2d(x + ti * 977.0, z) * 4.5
			var u: float = (dl - T[0]) / T[2]
			var t := clampf(u, 0.0, 1.0)
			if ti == 0: t_first = t
			H += float(T[1]) * lerpf(t, t * t * (3.0 - 2.0 * t), 0.3)          # откос: прямой, у подошвы и бровки чуть скруглён
			if t > 0.03 and t < 0.97:
				kind = 1; slope_m = maxf(slope_m, 4.0 * t * (1.0 - t))
			elif t >= 0.97 and kind != 1:
				kind = 2
			var nxt: float = DUMP_TIERS[ti + 1][0] if ti + 1 < DUMP_TIERS.size() else 1e9
			var w: float = dl - T[0] - T[2]                                         # расстояние от бровки внутрь
			if w > 0.0 and dl < nxt - 2.0:
				var bump := 1.4 * exp(-pow((w - 3.2) / 1.5, 2.0))                 # предохранительный вал по бровке (≥ ½ колеса)
				H += bump - minf(w * 0.012, 0.25)                                   # берма с уклоном внутрь (вода не размывает откос)
				if bump > 0.45: kind = 4
			var ap: float = dl - T[0]
			if ap > -5.0 and ap < 2.5 and (kind == 0 or kind == 2): kind = 6        # подошва: скатившиеся крупные глыбы
			if ap > -6.0 and ap < 0.5: H += 0.55 * exp(-pow((ap + 2.0) / 2.0, 2.0))   # шлейф осыпи у подошвы
		if H < 0.05 and kind != 6: return
		# откосы: промоины вдоль линии падения и вздутия от отдельных разгрузок
		if slope_m > 0.0:
			var rl := _dump_rill(x, z, dd.y)
			H -= slope_m * 0.7 * pow(1.0 - absf(rl), 5.0)
			H += slope_m * 0.35 * _dn[3].get_noise_2d(x * 0.6, z * 0.6)
		elif kind == 2 or kind == 4:
			H += _dn[3].get_noise_2d(x, z) * 0.18                                   # спланированная поверхность, следы гусениц и колёс
		# верхний ярус: ряды свежих навалов самосвалов (бульдозер ещё не спланировал), западнее — уже спланировано
		if H > 41.0 and x > -560.0 and x < -330.0:
			var front := -400.0 + _dn[1].get_noise_2d(z, 37.0) * 25.0
			if x < front:
				var row := roundf((z + 700.0) / 9.5); var zc := -700.0 + row * 9.5
				var off := 4.25 if int(row) % 2 == 0 else 0.0
				var col := roundf((x - off) / 8.5); var xc := col * 8.5 + off
				var jx := _dn[3].get_noise_2d(xc * 3.1, zc * 3.1) * 1.6; var jz := _dn[3].get_noise_2d(zc * 2.7, xc * 2.7) * 1.4
				var rr := Vector2(x - xc - jx, z - zc - jz).length()
				var miss := _dn[3].get_noise_2d(xc * 7.3 + 11.0, zc * 7.3) > 0.32
				if rr < 4.6 and not miss:
					var tc := 1.0 - rr / 4.6
					H += 2.1 * tc * tc * (3.0 - 2.0 * tc) * (0.85 + 0.3 * _dn[3].get_noise_2d(xc, zc)); kind = 5
		# подошва ложится на природный рельеф: в понижениях откос продолжается до земли
		var g := h[k]
		var y := H - (1.0 - t_first) * maxf(0.0, -g)
		if y > g:
			h[k] = y
			zone[k] = 4; dump_k[k] = kind
		elif kind == 6 and dd.x > -6.0:
			dump_k[k] = 6)
	# съезды на ярусы: проезжая часть 22 м, уклон 8–9 %, вал по внешней кромке; в откос — выемка, наружу — насыпь
	for R: Array in Layout.DUMP_RAMPS:
		var a: Vector3 = R[0]; var b: Vector3 = R[1]
		var half := 11.0
		var ab := Vector2(b.x - a.x, b.z - a.z); var L2 := ab.length_squared()
		_for_box(minf(a.x, b.x) - 60.0, minf(a.z, b.z) - 60.0, maxf(a.x, b.x) + 60.0, maxf(a.z, b.z) + 60.0, func(k: int, x: float, z: float):
			var ap := Vector2(x - a.x, z - a.z)
			var tt := clampf(ap.dot(ab) / L2, 0.0, 1.0)
			var pc := Vector2(a.x, a.z) + ab * tt
			var e := Vector2(x, z).distance_to(pc) - half
			if e > 45.0: return
			var target := lerpf(a.y, b.y, tt)
			var outer := z > pc.y                                                   # внешняя сторона — к площадке отсыпки (юг)
			if e <= 0.0:
				var y := target + _dn[3].get_noise_2d(x * 1.7, z * 1.7) * 0.08
				if outer and e > -2.8 and target > 1.0: y += 1.1 * sin(PI * clampf((e + 2.8) / 2.6, 0.0, 1.0))   # вал по кромке съезда
				h[k] = y; zone[k] = 4; dump_k[k] = 3
			else:
				var hn: float = clampf(h[k], target - e * 0.73, target + e * 1.6)
				if absf(hn - h[k]) > 0.01:
					h[k] = hn; zone[k] = 4
					if dump_k[k] == 0 or dump_k[k] == 2: dump_k[k] = 1)

## Цвет отвала: вскрыша — серо-бурые породы с рыжими окисленными прослоями; откосы полосами вдоль линии падения
## (каждая разгрузка — своя порода), бермы и плато выветрены и светлее, навалы свежие и темнее, съезды укатаны.
## Альфа — снегонакопление.
func _dump_color(q: int, x: float, z: float, y: float, sl: float, nz: float) -> Color:
	var dk := dump_k[q] if dump_k.size() > q else 0
	if dk == 0: return Color(0.6 + nz * 0.07, 0.5 + nz * 0.05, 0.38, 0.5)          # площадка отсыпки
	_dump_noise()
	var dd := _dump_depth(x, z)
	var st := _dump_rill(x, z, dd.y) * 0.5 + 0.5
	var st2 := _dn[2].get_noise_2d(x * 0.035 + 90.0, z * 0.035) * 0.5 + 0.5
	var grey := Color(0.47, 0.46, 0.45); var brown := Color(0.58, 0.48, 0.38); var rust := Color(0.66, 0.46, 0.31); var dark := Color(0.38, 0.38, 0.39)
	var c := grey.lerp(brown, smoothstep(0.3, 0.7, st2))
	match dk:
		1, 6:
			c = c.lerp(rust, smoothstep(0.62, 0.85, st) * 0.8).lerp(dark, smoothstep(0.35, 0.1, st) * 0.6)
			c.a = 0.3 if sl > 0.12 else 0.55
		2, 4:
			c = c.lerp(Color(0.6, 0.56, 0.5), 0.45); c.a = 0.85
		3:
			c = Color(0.54, 0.5, 0.45); c.a = 0.35
		5:
			c = c.lerp(dark, 0.3).lerp(rust, smoothstep(0.6, 0.8, st2) * 0.5); c.a = 0.6
	var v := (nz - 0.5) * 0.06
	return Color(c.r + v, c.g + v, c.b + v * 0.8, c.a)

## Крупные глыбы у подошвы ярусов (при отсыпке под откос крупные куски скатываются вниз), редкие — на откосах
func _dump_rocks() -> void:
	if dump_k.is_empty(): return
	var meshes: Array = []
	for sd in 4: meshes.append(_rock_mesh(sd * 17 + 5))
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = PBR.tex("rock_face_03", "diff"); mat.normal_enabled = true; mat.normal_texture = PBR.tex("rock_face_03", "nor")
	mat.uv1_triplanar = true; mat.uv1_world_triplanar = true; mat.uv1_scale = Vector3(0.45, 0.45, 0.45)
	mat.roughness = 0.92; mat.vertex_color_use_as_albedo = true
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var rng := RandomNumberGenerator.new(); rng.seed = 4242
	var xf: Array = [[], [], [], []]; var cl: Array = [[], [], [], []]
	var DB := Layout.DUMP_BOX
	for s_ in 70000:
		var x := rng.randf_range(DB.x0 + 20.0, DB.x1 - 20.0); var z := rng.randf_range(DB.z0 + 20.0, -621.0)
		var i := int(round((x - Layout.WORLD_MIN) / RES)); var j := int(round((z - Layout.WORLD_MIN) / RES))
		var dk := dump_k[idx(i, j)]
		var pr: float = {6: 0.45, 1: 0.05, 2: 0.004, 5: 0.01}.get(dk, 0.0)
		if rng.randf() > pr: continue
		var y := height_at(x, z)
		var big := dk == 6 and y < 3.0
		var sz := rng.randf_range(0.7, 2.6) if big else (rng.randf_range(0.5, 1.6) if dk == 6 else rng.randf_range(0.35, 1.1))
		if rng.randf() < 0.08: sz *= 1.6                                            # отдельные негабариты
		var b := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3(1, 0, 0), rng.randf_range(-0.4, 0.4))
		b = b.scaled(Vector3(sz * rng.randf_range(0.8, 1.25), sz * rng.randf_range(0.7, 1.0), sz * rng.randf_range(0.8, 1.25)))
		var m := rng.randi() % 4
		xf[m].append(Transform3D(b, Vector3(x, y - sz * 0.18, z)))
		var tone := rng.randf_range(0.7, 1.05)
		cl[m].append(Color(tone * rng.randf_range(0.95, 1.08), tone, tone * rng.randf_range(0.88, 1.0)))
	var tot := 0
	for m in 4:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.mesh = meshes[m]
		mm.instance_count = xf[m].size()
		for q in xf[m].size(): mm.set_instance_transform(q, xf[m][q]); mm.set_instance_color(q, cl[m][q])
		var mi := MultiMeshInstance3D.new(); mi.name = "DumpRocks%d" % m; mi.multimesh = mm; mi.material_override = mat
		mi.visibility_range_end = 750.0; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		add_child(mi); tot += xf[m].size()
	print("отвал: глыб у подошвы и на откосах — ", tot)

## Глыба: сфера с крупными неровностями, приплюснутая, с гранями (сколы)
static func _rock_mesh(sd: int) -> ArrayMesh:
	var sm := SphereMesh.new(); sm.radius = 0.5; sm.height = 1.0; sm.radial_segments = 10; sm.rings = 6
	var arr := sm.get_mesh_arrays()
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var nzr := FastNoiseLite.new(); nzr.seed = sd; nzr.frequency = 1.4; nzr.fractal_octaves = 2
	for i in v.size():
		var d := v[i].normalized()
		var r := 0.5 * (1.0 + nzr.get_noise_3dv(d) * 0.5)
		v[i] = Vector3(d.x * r, d.y * r * 0.7, d.z * r)
	arr[Mesh.ARRAY_VERTEX] = v
	var st := SurfaceTool.new(); st.create_from_arrays(arr); st.deindex(); st.generate_normals()
	return st.commit()
