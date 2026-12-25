class_name Photo2K extends RefCounted
## Фоторежим: один кадр 2560×1440 наивысшего качества отдельным видом, не трогая игровую картинку (docs/TZ_PHOTO_RENDER_2K.md).
## Сглаживание — MSAA 4× и расчёт в увеличенном размере (до 2×2) с усреднением; размер НИКОГДА не меньше 2560×1440 — картинка не растягивается.
## Масштаб выбирается по замеру на этой видеокарте: два мелких пробных кадра дают постоянную часть и цену точки, берётся наибольший масштаб, который укладывается в срок.
const SIZE := Vector2i(2560, 1440)
const SCALES: Array[float] = [2.0, 1.5, 1.25, 1.0]
static var busy := false
static var last := {}      # время по стадиям последнего снимка, мс

## opts: budget — срок, с (10); scale — масштаб без подбора; msaa — Viewport.MSAA_*; hide_game — не рисовать игровой вид, пока идёт снимок (да)
static func RenderScreenshot2K(cam: Camera3D, path := "", opts := {}) -> Dictionary:
	if busy or cam == null or not cam.is_inside_tree(): return {"ok": false, "why": "занято" if busy else "нет камеры"}
	busy = true; var t0 := Time.get_ticks_usec(); var tm := {}; var tree := cam.get_tree(); var game: Viewport = cam.get_viewport()
	if path == "":
		DirAccess.make_dir_recursive_absolute("user://photo"); path = "user://photo/%s.png" % Time.get_datetime_string_from_system().replace(":", "-")
	var vp := SubViewport.new(); vp.size = SIZE; vp.world_3d = cam.get_world_3d(); vp.own_world_3d = false; vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	vp.msaa_3d = opts.get("msaa", Viewport.MSAA_4X); vp.use_debanding = true; vp.anisotropic_filtering_level = Viewport.ANISOTROPY_16X; vp.mesh_lod_threshold = minf(game.mesh_lod_threshold, 1.0); vp.use_occlusion_culling = game.use_occlusion_culling
	vp.positional_shadow_atlas_size = maxi(game.positional_shadow_atlas_size, 4096); vp.positional_shadow_atlas_16_bits = false; vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	for q in 4: vp.set_positional_shadow_atlas_quadrant_subdiv(q, game.get_positional_shadow_atlas_quadrant_subdiv(q))
	var c := Camera3D.new(); vp.add_child(c); tree.root.add_child(vp); _copy(cam, c); c.current = true
	var hid: bool = opts.get("hide_game", true) and not game.disable_3d
	if hid: game.disable_3d = true      # всё время видеокарты — снимку
	tm["подготовка"] = _ms(t0); var t1 := Time.get_ticks_usec(); var budget: float = float(opts.get("budget", 10.0)) * 1000.0; var sc: float = opts.get("scale", 0.0)
	# первый мелкий кадр собирает недостающие шейдеры и тени; в расчёт времени он не идёт
	await _shot(vp, 0.25); tm["шейдеры и тени"] = _ms(t1); t1 = Time.get_ticks_usec()
	if sc <= 0.0:
		var a := await _shot(vp, 0.25); var b := await _shot(vp, 0.5); var k := maxf(b - a, 0.0) / (0.25 - 0.0625); var c0 := maxf(a - k * 0.0625, 0.0); var left := budget * 0.8 - _ms(t0); sc = SCALES[-1]
		for s in SCALES:
			if c0 + k * s * s <= left: sc = s; break
		tm["ожидалось"] = c0 + k * sc * sc
	sc = maxf(sc, 1.0); tm["подбор"] = _ms(t1); t1 = Time.get_ticks_usec(); vp.scaling_3d_scale = sc; vp.render_target_update_mode = SubViewport.UPDATE_ONCE; await RenderingServer.frame_post_draw
	var im := vp.get_texture().get_image(); tm["рендер и чтение"] = _ms(t1); t1 = Time.get_ticks_usec()      # чтение ждёт видеокарту, отдельно их не разделить
	if hid: game.disable_3d = false
	vp.queue_free(); var r := [FAILED]; var id := WorkerThreadPool.add_task(func() -> void: r[0] = im.save_png(path), true, "снимок 2К")
	while not WorkerThreadPool.is_task_completed(id): await tree.process_frame      # игра в это время идёт
	WorkerThreadPool.wait_for_task_completion(id); tm["запись PNG"] = _ms(t1); tm["всего"] = _ms(t0); busy = false
	last = {"ok": r[0] == OK and im.get_size() == SIZE, "path": ProjectSettings.globalize_path(path), "size": im.get_size(), "scale": sc, "msaa": vp.msaa_3d if is_instance_valid(vp) else -1, "ms": tm}
	var f := FileAccess.open("user://photo2k.log", FileAccess.READ_WRITE if FileAccess.file_exists("user://photo2k.log") else FileAccess.WRITE)
	if f != null: f.seek_end(); f.store_line("%s %s" % [Time.get_datetime_string_from_system(), JSON.stringify(last)]); f.close()
	print("СНИМОК 2К ", last); return last

static func _ms(t: int) -> float: return snappedf((Time.get_ticks_usec() - t) / 1000.0, 0.1)
static func _shot(vp: SubViewport, s: float) -> float:
	var t := Time.get_ticks_usec(); vp.scaling_3d_scale = s; vp.render_target_update_mode = SubViewport.UPDATE_ONCE; await RenderingServer.frame_post_draw
	vp.get_texture().get_image(); return _ms(t)
static func _copy(a: Camera3D, b: Camera3D) -> void:
	b.projection = a.projection; b.fov = a.fov; b.size = a.size; b.near = a.near; b.far = a.far; b.frustum_offset = a.frustum_offset; b.keep_aspect = a.keep_aspect; b.h_offset = a.h_offset; b.v_offset = a.v_offset
	b.cull_mask = a.cull_mask; b.environment = a.environment; b.attributes = a.attributes; b.compositor = a.compositor; b.global_transform = a.global_transform
