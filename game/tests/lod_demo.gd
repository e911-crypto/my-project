extends Node3D
## СТЕНД LOD HD785-7 — ролик для заказчика (21.12.2026: «покажи на видеоролике, как действует система»).
## Самосвал из моделей уровней make_lod.py, выбор уровня — LodSwitch (game/scripts/models/lod_switch.gd), камера игры 50°.
## Запуск (ролик 30 к/с, 1600 × 900):
##   godot --path game --resolution 1600x900 --write-movie <out>.avi --fixed-fps 30 res://tests/lod_demo.tscn -- --lod=<папка GLB>
##   [--parts=1234] — какие части снимать; [--shot=<png>] — один кадр для проверки
## Части ролика:
##   1) подлёт с 320 м до самосвала — обычный вид, как в игре;
##   2) тот же подлёт, поверх деталей — цвет уровня (зелёный LOD0, голубой LOD1, сиреневый LOD2, красный LOD3);
##   3) резкое приближение: камера мгновенно переносится с 300 м к машине, затем быстрый подлёт за 0,7 с;
##   4) сравнение кадров на каждой границе: тот же кадр уровнем «до» и «после» и их разница, усиленная в 8 раз.

const LS := preload("res://scripts/models/lod_switch.gd")   # LodSwitch (preload: стенд работает и без пересканирования классов)
const FPS := 30
const TINT := [Color(0.10, 0.85, 0.25), Color(0.15, 0.62, 1.0), Color(0.85, 0.25, 0.95), Color(1.0, 0.22, 0.12)]
const NAMES := ["LOD0 — эксплуатационная модель без изменений", "LOD1 — отклонение формы ≤ 5 мм, убраны детали < 1 см",
		"LOD2 — отклонение ≤ 20 мм, детали < 4 см убраны, сетки слиты", "LOD3 — отклонение ≤ 65 мм, детали < 13 см убраны, сетки слиты"]

var lod_dir := ""
var parts := "1234"
var shot := ""
var levels_n := 4                          # --levels=1: только LOD0 (проверка модели и времени кадра)
var cam: Camera3D
var sw: LS
var hud: Label
var cap: Label
var bar: Control
var cover: ColorRect
var cmp_box: Control
var stats := {}
var tinted := false
var tint_mats: Array = []
var geoms: Array = []                      # GeometryInstance3D каждого уровня (для подсветки)
var target := Vector3.ZERO
var frame_no := 0
var prev_level := -1
var switch_note := ""


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--lod="): lod_dir = a.trim_prefix("--lod=")
		if a.begins_with("--parts="): parts = a.trim_prefix("--parts=")
		if a.begins_with("--shot="): shot = a.trim_prefix("--shot=")
		if a.begins_with("--levels="): levels_n = int(a.trim_prefix("--levels="))
	_stage()
	_ui()
	_render_opts()
	var t0 := Time.get_ticks_msec()
	var lv: Array = []
	for i in 4:
		lv.append(_load_level(i) if i < levels_n else Node3D.new())
	sw = LS.new(); sw.name = "HD785_LOD"; add_child(sw); sw.setup(lv)
	target = sw.box.get_center() + Vector3(0, -0.4, 0)
	if FileAccess.file_exists(lod_dir + "/lod_stats.json"):
		stats = JSON.parse_string(FileAccess.get_file_as_string(lod_dir + "/lod_stats.json"))
	for i in 4:
		geoms.append(sw.levels[i].find_children("*", "GeometryInstance3D", true, false))
	for c in TINT:
		var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color = Color(c, 0.55); tint_mats.append(m)
	print("загрузка уровней %.1f с, рамка %s, деталей по уровням %s" % [(Time.get_ticks_msec() - t0) / 1000.0, sw.box, geoms.map(func(g): return g.size())])
	for i in 4:
		print("LOD%d: дальность включения %.1f м (50°, 1440 строк)" % [i, sw.range_for(i, 50.0, 900.0)])
	if shot != "":
		await _shot()
	else:
		await _run()
	get_tree().quit()


# ---------------------------------------------------------------- сцена
## настройки отрисовки для программного Vulkan (llvmpipe): --rq=<набор> — проверка, что стоит дорого
func _render_opts() -> void:
	var rq := "m"                 # по умолчанию без MSAA: на llvmpipe оно удваивает время кадра (28 → 12,7 с), края сглаживает FXAA
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--rq="): rq = a.trim_prefix("--rq=")
	if "m" in rq: get_viewport().msaa_3d = Viewport.MSAA_DISABLED
	if "f" in rq: get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	if "q" in rq: RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
	if "a" in rq: RenderingServer.directional_shadow_atlas_set_size(4096, true)
	if "o" in rq: (find_children("*", "WorldEnvironment", true, false)[0] as WorldEnvironment).environment.ssao_enabled = false
	if "s" in rq:
		for l in find_children("*", "DirectionalLight3D", true, false): (l as DirectionalLight3D).shadow_enabled = false
	if "2" in rq:
		for l in find_children("*", "DirectionalLight3D", true, false): (l as DirectionalLight3D).directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	print("настройки отрисовки: ", rq)


func _load_level(i: int) -> Node3D:
	var root := Node3D.new(); root.name = "LOD%d" % i
	for g in ["chassis", "body", "wheels"]:
		var p := "%s/hd785_%s_lod%d.glb" % [lod_dir, g, i]
		var doc := GLTFDocument.new(); var st := GLTFState.new()
		var err := doc.append_from_file(p, st)
		if err != OK:
			push_error("нет модели уровня: " + p); continue
		var sc := doc.generate_scene(st)
		root.add_child(sc)
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	return root


func _stage() -> void:
	var env := Environment.new()
	var sky := Sky.new(); var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = Color(0.32, 0.5, 0.78); sm.sky_horizon_color = Color(0.72, 0.78, 0.86)
	sm.ground_horizon_color = Color(0.55, 0.5, 0.45); sm.ground_bottom_color = Color(0.4, 0.36, 0.32)
	sky.sky_material = sm; env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.tonemap_exposure = 1.05
	env.ssao_enabled = true; env.ssao_radius = 1.5; env.ssao_intensity = 1.6
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	var sun := DirectionalLight3D.new(); sun.shadow_enabled = true; sun.light_energy = 1.6; sun.rotation_degrees = Vector3(-40, 150, 0)
	# тени на всю дальность ролика: иначе на 80 м появлялась бы тень самосвала — это не смена уровня, а граница теней
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; sun.directional_shadow_max_distance = 450; sun.shadow_blur = 1.0
	add_child(sun)
	var fill := DirectionalLight3D.new(); fill.light_energy = 0.5; fill.rotation_degrees = Vector3(-25, -40, 0); add_child(fill)
	var mi := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(3000, 3000); mi.mesh = pm
	var gm := StandardMaterial3D.new(); gm.roughness = 0.95
	var nz := FastNoiseLite.new(); nz.frequency = 0.05; nz.fractal_octaves = 4
	var nt := NoiseTexture2D.new(); nt.noise = nz; nt.seamless = true; nt.width = 512; nt.height = 512
	var gr := Gradient.new(); gr.set_color(0, Color(0.33, 0.30, 0.26)); gr.set_color(1, Color(0.47, 0.43, 0.37)); nt.color_ramp = gr
	gm.albedo_texture = nt; gm.uv1_triplanar = true; gm.uv1_world_triplanar = true; gm.uv1_scale = Vector3(0.08, 0.08, 0.08)
	mi.material_override = gm; add_child(mi)
	cam = Camera3D.new(); cam.fov = 50.0; cam.near = 0.3; cam.far = 4000.0; add_child(cam); cam.current = true


func _ui() -> void:
	var cl := CanvasLayer.new(); add_child(cl)
	hud = Label.new(); hud.position = Vector2(24, 18); hud.add_theme_font_size_override("font_size", 21)
	hud.add_theme_color_override("font_color", Color(1, 1, 1)); hud.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	hud.add_theme_constant_override("outline_size", 6); cl.add_child(hud)
	cap = Label.new(); cap.position = Vector2(24, 900 - 128); cap.size = Vector2(1552, 40); cap.add_theme_font_size_override("font_size", 25)
	cap.add_theme_color_override("font_color", Color(1, 0.93, 0.55)); cap.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	cap.add_theme_constant_override("outline_size", 7); cl.add_child(cap)
	bar = Control.new(); bar.position = Vector2(24, 900 - 78); bar.size = Vector2(1552, 58); bar.draw.connect(_draw_bar); cl.add_child(bar)
	cover = ColorRect.new(); cover.color = Color(0.93, 0.94, 0.95); cover.size = Vector2(1600, 900); cover.visible = false; cl.add_child(cover)
	cmp_box = Control.new(); cmp_box.size = Vector2(1600, 900); cmp_box.visible = false; cl.add_child(cmp_box)


# шкала дальности (логарифмическая, 3…400 м): полосы уровней и метка камеры
func _draw_bar() -> void:
	var w := bar.size.x; var h := 22.0
	var lo := log(3.0); var hi := log(400.0)
	var xf := func(d: float) -> float: return clampf((log(maxf(d, 3.0)) - lo) / (hi - lo), 0.0, 1.0) * w
	var font := ThemeDB.fallback_font
	for i in 4:
		var a: float = sw.range_for(i, cam.fov, 900.0) if i > 0 else 3.0
		var b: float = sw.range_for(i + 1, cam.fov, 900.0) if i < 3 else 400.0
		bar.draw_rect(Rect2(xf.call(a), 0, xf.call(b) - xf.call(a), h), Color(TINT[i], 0.85))
		bar.draw_string(font, Vector2(xf.call(a) + 6, 17), "LOD%d" % i, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0, 0, 0))
	for d in [5, 10, 15, 20, 50, 62, 100, 200, 300]:
		var x: float = xf.call(float(d))
		bar.draw_line(Vector2(x, h), Vector2(x, h + 6), Color(1, 1, 1), 2.0)
		bar.draw_string(font, Vector2(x - 12, h + 24), "%d м" % d, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1))
	var xc: float = xf.call(sw.last_d)
	bar.draw_colored_polygon(PackedVector2Array([Vector2(xc - 9, -12), Vector2(xc + 9, -12), Vector2(xc, 2)]), Color(1, 1, 1))
	bar.draw_line(Vector2(xc, -2), Vector2(xc, h + 2), Color(0, 0, 0), 3.0)


## число с десятичной запятой
func _n(x: float, d: int = 1) -> String:
	return (("%." + str(d) + "f") % x).replace(".", ",")


func _hud() -> void:
	var lvl: int = sw.level
	var st: Dictionary = stats.get(str(lvl), {})
	var st0: Dictionary = stats.get("0", {})
	var tri := _n(float(st.get("tris_drawn", 0)) / 1e6, 2) + " млн" if st.has("tris_drawn") else "—"
	var tri0 := _n(float(st0.get("tris_drawn", 0)) / 1e6, 2) + " млн" if st0.has("tris_drawn") else "—"
	var prim := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	var calls := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	var err_px: float = LS.ERR_M[lvl] / maxf(sw.last_px, 1e-6)
	hud.text = "Дальность до самосвала (до ближайшей точки): %s м\n" % _n(sw.last_d) \
		+ "Пиксель на этой дальности: %s мм (камера %.0f°, расчёт на 1440 строк)\n" % [_n(sw.last_px * 1000.0, 0), cam.fov] \
		+ "Уровень: %s\n" % NAMES[lvl] \
		+ ("Отличие формы от LOD0: не больше %s пикселя\n" % _n(err_px, 2) if lvl > 0 else "Отличие формы от LOD0: 0\n") \
		+ "Треугольников в модели уровня: %s (LOD0: %s)\n" % [tri, tri0] \
		+ "Отрисовано за кадр (с тенями): %s млн треуг., %d вызовов\n" % [_n(prim / 1e6, 2), calls] \
		+ "Кадр № %d%s" % [frame_no, switch_note]
	bar.queue_redraw()


# ---------------------------------------------------------------- камера
func _cam_at(dist_c: float, az_deg: float) -> void:
	var a := deg_to_rad(az_deg)
	var h := 1.2 + 0.11 * dist_c
	var horiz := sqrt(maxf(dist_c * dist_c - h * h, 1.0))
	cam.global_position = target + Vector3(sin(a) * horiz, h, cos(a) * horiz)
	cam.look_at(target, Vector3.UP)


func _tick() -> void:
	sw.update_level()
	if sw.level != prev_level:
		if prev_level >= 0:
			switch_note = "   |   смена LOD%d → LOD%d в кадре %d на %s м" % [prev_level, sw.level, frame_no, _n(sw.last_d)]
		prev_level = sw.level
	_set_tint()
	_hud()
	await get_tree().process_frame
	frame_no += 1


func _set_tint() -> void:
	for i in 4:
		var m: Material = tint_mats[i] if tinted else null
		for gi in geoms[i]:
			if (gi as GeometryInstance3D).material_overlay != m:
				(gi as GeometryInstance3D).material_overlay = m


func _hold(secs: float) -> void:
	for k in int(secs * FPS):
		await _tick()


func _approach(d0: float, d1: float, secs: float, az0: float, az1: float) -> void:
	var n := int(secs * FPS)
	for k in n + 1:
		var u := float(k) / n
		var s := u * u * (3.0 - 2.0 * u)
		_cam_at(d0 * pow(d1 / d0, s), lerpf(az0, az1, s))
		await _tick()


func _title(text: String, secs: float) -> void:
	cover.visible = true; cover.color = Color(0.93, 0.94, 0.95)
	var lb := Label.new(); lb.text = text; lb.position = Vector2(120, 300); lb.size = Vector2(1360, 300)
	lb.add_theme_font_size_override("font_size", 34); lb.add_theme_color_override("font_color", Color(0.1, 0.12, 0.15))
	lb.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; cover.add_child(lb)
	await _hold(secs)
	lb.queue_free(); cover.visible = false


# ---------------------------------------------------------------- ролик
func _run() -> void:
	if "1" in parts:
		await _title("Уровни детализации самосвала HD785-7 в игре\n\nСтенд движка игры (Godot 4.4), камера игры — угол 50°. Уровень выбирается сам по размеру пикселя: "
			+ "берётся самый лёгкий, у которого отличие от полной эксплуатационной модели меньше половины пикселя.\n\n1. Подлёт к самосвалу — обычный вид, как в игре.", 5.0)
		tinted = false; switch_note = ""
		cap.text = "1. Обычный вид: камера подлетает с 320 м — смены уровней не видно"
		_cam_at(320.0, 30.0); await _hold(1.0)
		await _approach(320.0, 11.0, 18.0, 30.0, 62.0)
		await _hold(1.5)
	if "2" in parts:
		await _title("2. Тот же подлёт с подсветкой уровня\n\nПоверх деталей — цвет уровня, который сейчас рисуется: зелёный LOD0, голубой LOD1, сиреневый LOD2, красный LOD3. "
			+ "Шкала внизу — дальность и полосы уровней; треугольник — камера.", 4.5)
		tinted = true; switch_note = ""
		cap.text = "2. Подсветка уровня: LOD3 → LOD2 → LOD1 → LOD0 по мере подлёта"
		_cam_at(320.0, 30.0); await _hold(1.0)
		await _approach(320.0, 11.0, 18.0, 30.0, 62.0)
		await _hold(1.5)
	if "3" in parts:
		await _title("3. Резкое приближение камеры\n\nВсе уровни уже в памяти, уровень пересчитывается каждый кадр после движения камеры: "
			+ "в первом же кадре рядом с машиной рисуется полная модель LOD0 — без подгрузки и без «проявления».", 4.5)
		tinted = true; switch_note = ""
		cap.text = "3а. Камера мгновенно переносится с 300 м к самосвалу (подсветка уровня)"
		_cam_at(300.0, 45.0); await _hold(1.5)
		_cam_at(12.0, 45.0); await _hold(3.0)
		cap.text = "3б. Быстрый подлёт с 300 м за 0,7 с (подсветка уровня)"
		_cam_at(300.0, 45.0); switch_note = ""; await _hold(1.2)
		await _approach(300.0, 12.0, 0.7, 45.0, 45.0)
		await _hold(2.0)
		tinted = false
		cap.text = "3в. То же без подсветки — как видит игрок"
		_cam_at(300.0, 45.0); switch_note = ""; await _hold(1.2)
		_cam_at(12.0, 45.0); await _hold(2.0)
		_cam_at(300.0, 45.0); await _hold(1.0)
		await _approach(300.0, 12.0, 0.7, 45.0, 45.0)
		await _hold(1.5)
	if "4" in parts:
		await _title("4. Проверка кадров на каждой границе\n\nКамера ставится точно на дальность переключения. Один и тот же кадр снимается уровнем «до» и «после», "
			+ "справа — разница между ними, усиленная в 8 раз (чёрное — совпадает).", 4.5)
		tinted = false
		for i in [1, 2, 3]:
			await _compare(i)


## Сравнение кадров на границе LOD(i−1) → LOD(i): камера на дальности переключения, два кадра, разница ×8.
func _compare(i: int) -> void:
	var dn: float = sw.range_for(i, 50.0, 900.0)
	# центр камеры подбирается так, чтобы до ближайшей точки рамки было ровно dn
	var lo := 1.0; var hi := 2000.0
	for it in 40:
		var mid := 0.5 * (lo + hi); _cam_at(mid, 40.0)
		var p: Vector3 = sw.global_transform.affine_inverse() * cam.global_position
		if p.distance_to(p.clamp(sw.box.position, sw.box.end)) < dn: lo = mid
		else: hi = mid
	_cam_at(hi, 40.0)
	var sv := SubViewport.new(); sv.size = Vector2i(1600, 900); sv.msaa_3d = Viewport.MSAA_2X
	sv.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA; sv.render_target_update_mode = SubViewport.UPDATE_DISABLED; add_child(sv)
	var c2 := Camera3D.new(); c2.fov = cam.fov; c2.near = cam.near; c2.far = cam.far; sv.add_child(c2); c2.global_transform = cam.global_transform; c2.current = true
	cover.visible = true
	var lb := Label.new(); lb.text = "Съёмка кадров на границе LOD%d → LOD%d (%s м)…" % [i - 1, i, _n(dn)]; lb.position = Vector2(120, 400)
	lb.add_theme_font_size_override("font_size", 30); lb.add_theme_color_override("font_color", Color(0.1, 0.12, 0.15)); cover.add_child(lb)
	var imgs: Array = []
	for f in [i - 1, i]:
		sw.force = f; sw.update_level()
		sv.render_target_update_mode = SubViewport.UPDATE_ONCE
		await _tick(); await _tick(); await _tick()
		var im := sv.get_texture().get_image(); im.convert(Image.FORMAT_RGBA8); imgs.append(im)
	sw.force = -1
	lb.queue_free()
	# область самосвала на кадре: проекция углов рамки + поля
	var r := Rect2i()
	var first := true
	for k in 8:
		var c: Vector3 = sw.global_transform * sw.box.get_endpoint(k)
		var sp := c2.unproject_position(c)
		var pp := Vector2i(int(sp.x), int(sp.y))
		if first: r = Rect2i(pp, Vector2i.ONE); first = false
		else: r = r.expand(pp)
	r = r.grow(10).intersection(Rect2i(0, 0, 1600, 900))
	var a: Image = imgs[0].get_region(r); var b: Image = imgs[1].get_region(r)
	var da := a.get_data(); var db := b.get_data()
	var dd := PackedByteArray(); dd.resize(da.size())
	var n3 := 0; var n8 := 0; var mx := 0
	for q in range(0, da.size(), 4):
		var m := maxi(absi(da[q] - db[q]), maxi(absi(da[q + 1] - db[q + 1]), absi(da[q + 2] - db[q + 2])))
		if m > 8: n3 += 1
		if m > 20: n8 += 1
		mx = maxi(mx, m)
		var v := mini(255, m * 8)
		dd[q] = v; dd[q + 1] = v; dd[q + 2] = v; dd[q + 3] = 255
	var dimg := Image.create_from_data(r.size.x, r.size.y, false, Image.FORMAT_RGBA8, dd)
	var npx := r.size.x * r.size.y
	print("СРАВНЕНИЕ LOD%d→LOD%d на %.1f м: область %dx%d, отличаются > 3 %%: %d (%.3f %%), > 8 %%: %d, наибольшая разница %d/255" % [i - 1, i, dn, r.size.x, r.size.y, n3, 100.0 * n3 / npx, n8, mx])
	# показ: три панели, мелкие кадры увеличены без сглаживания (видны пиксели)
	var pw := 500.0; var ph := 560.0
	var sc := minf(pw / r.size.x, ph / r.size.y)
	var tw := int(r.size.x * sc); var th := int(r.size.y * sc)
	for c in cmp_box.get_children(): c.queue_free()
	var heads := ["LOD%d (до переключения)" % (i - 1), "LOD%d (после)" % i, "разница × 8"]
	var ims := [a, b, dimg]
	for k in 3:
		var im2: Image = ims[k].duplicate(); im2.resize(tw, th, Image.INTERPOLATE_NEAREST)
		var tr := TextureRect.new(); tr.texture = ImageTexture.create_from_image(im2); tr.position = Vector2(40 + k * 520 + (pw - tw) * 0.5, 120 + (ph - th) * 0.5)
		cmp_box.add_child(tr)
		var hl := Label.new(); hl.text = heads[k]; hl.position = Vector2(40 + k * 520, 78); hl.add_theme_font_size_override("font_size", 24)
		hl.add_theme_color_override("font_color", Color(0.1, 0.12, 0.15)); cmp_box.add_child(hl)
	var t := Label.new(); t.position = Vector2(40, 18); t.add_theme_font_size_override("font_size", 28); t.add_theme_color_override("font_color", Color(0.1, 0.12, 0.15))
	t.text = "Граница LOD%d → LOD%d: камера в %s м от самосвала, пиксель %s мм, отличие формы ≤ %s мм" % [i - 1, i, _n(dn), _n(2.0 * dn * tan(deg_to_rad(25.0)) / 1440.0 * 1000.0, 0), _n(LS.ERR_M[i] * 1000.0, 0)]
	cmp_box.add_child(t)
	var s2 := Label.new(); s2.position = Vector2(40, 700); s2.size = Vector2(1520, 120); s2.add_theme_font_size_override("font_size", 23)
	s2.add_theme_color_override("font_color", Color(0.1, 0.12, 0.15)); s2.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	s2.text = "Область %d × %d пикселей вокруг самосвала (на экране увеличена в %s раза). Отличаются больше чем на 3 %% яркости: %d пикселей (%s %% области), больше чем на 8 %%: %d; наибольшая разница — %.0f %%." % [r.size.x, r.size.y, _n(sc), n3, _n(100.0 * n3 / npx, 2), n8, mx / 2.55]
	cmp_box.add_child(s2)
	cmp_box.visible = true
	await _hold(6.0)
	cmp_box.visible = false; cover.visible = false
	sv.queue_free()


## Один кадр для проверки: --shot=<png> [--d=<м до центра>] [--az=<град>] [--tint]
func _shot() -> void:
	var d := 40.0; var az := 40.0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--d="): d = float(a.trim_prefix("--d="))
		if a.begins_with("--az="): az = float(a.trim_prefix("--az="))
		if a == "--tint": tinted = true
	_cam_at(d, az)
	var t0 := Time.get_ticks_msec()
	for k in 2:
		await _tick()
	t0 = Time.get_ticks_msec()
	for k in 4:
		await _tick()
	print("время кадра %.2f с (4 кадра)" % ((Time.get_ticks_msec() - t0) / 4000.0))
	get_viewport().get_texture().get_image().save_png(shot)
	print("кадр ", shot, " уровень ", sw.level, " дальность ", sw.last_d)
