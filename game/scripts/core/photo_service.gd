class_name PhotoService
extends Node
## Фотофиксация для документов: настоящие снимки игрового мира (общий вид, крупный план, место),
## с привязкой к машине, дате и времени. Файлы — user://photos/<имя>_<n>.png.

var vp: SubViewport
var cam: Camera3D

func _ready() -> void:
	vp = SubViewport.new(); vp.size = Vector2i(960, 600); vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	vp.world_3d = get_viewport().world_3d
	add_child(vp)
	cam = Camera3D.new(); cam.fov = 55.0; cam.far = 2500.0; vp.add_child(cam)
	DirAccess.make_dir_recursive_absolute("user://photos")

func _snap(target: Vector3, from: Vector3, path: String) -> String:
	if G.no_render():   # кадры не рисуются — снимок откладывается (иначе ожидание отрисовки не закончится)
		G.photo_queue.append({"path": path, "unit": "", "xform": "", "target": var_to_str(target), "from": var_to_str(from)}); return path
	cam.global_position = from; cam.look_at(target, Vector3.UP)
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var tex := vp.get_texture()
	if tex == null: return ""
	var img := tex.get_image()
	if img == null or img.is_empty(): return ""
	# штамп даты и времени в углу (как у фотоаппарата)
	img.save_png(path)
	return path

# ---------- крупный план неисправной детали и шильдик (для акта выхода из строя) ----------
static func spot_key(f: Dictionary) -> String:
	var t := (str(f.get("sys", "")) + " " + str(f.get("name", ""))).to_lower()
	for pair in [["конечн", "final_drive"], ["подвеск", "suspension"], ["турбо", "turbo"], ["рул", "steering"], ["подъём", "hoist"], ["гидротрансф", "transmission"], ["трансмисс", "transmission"],
			["кпп", "transmission"], ["охлажд", "radiator"], ["помп", "radiator"], ["генератор", "electric"], ["стартер", "electric"], ["электро", "electric"], ["гидро", "hoist"], ["двигат", "engine"]]:
		if t.contains(pair[0]): return pair[1]
	return "engine"

static func defect_kind(f: Dictionary, symptom: String) -> String:
	var t := (str(f.get("name", "")) + " " + symptom).to_lower()
	if t.contains("трещ") or t.contains("рам"): return "crack"
	if t.contains(" ож") or t.contains("охлажд") or t.contains("помп") or t.contains("перегрев"): return "coolant"
	if t.contains("генератор") or t.contains("стартер") or t.contains("заряд") or t.contains("провод"): return "burn"
	if t.contains("течь") or t.contains("утечк") or t.contains("масл") or t.contains("давлен") or t.contains("насос") or t.contains("цилиндр"): return "oil"
	return "wear"

static func serial_for(v: Node3D, cat: String) -> String:
	return "KMT%07d" % (absi(hash(str(v.get("number")) + cat)) % 10000000)

## Два кадра: дефект крупным планом и шильдик детали (каталожный и серийный номер)
func shoot_part(v: Node3D, f: Dictionary, symptom: String, name: String) -> Array:
	var sp: Array = ConditionMonitor.SPOT.get(spot_key(f), [Vector3(0, 2, 0), 1.0])
	var part: Dictionary = (f.get("parts", []) as Array)[0] if not (f.get("parts", []) as Array).is_empty() else {"catNo": "требует уточнения", "name": f.get("name", "")}
	var plate := {"brand": "KOMATSU", "name": str(part.get("name", "")).split(" (")[0], "cat": str(part.get("catNo", "требует уточнения")), "serial": serial_for(v, str(part.get("catNo", ""))),
		"hours": "%.0f h" % float(v.get("engine_hours")), "mfg": "2025-%02d" % (1 + absi(hash(str(part.get("catNo", "")))) % 12)}
	var item_base := {"unit": v.get("number"), "xform": var_to_str(v.global_transform), "local": var_to_str(sp[0] as Vector3), "side": float(sp[1]), "defect": defect_kind(f, symptom), "plate": plate}
	var paths := ["user://photos/%s_дефект.png" % name, "user://photos/%s_шильдик.png" % name]
	for i in 2:
		var q := item_base.duplicate(); q.path = paths[i]; q.kind = "defect" if i == 0 else "plate"
		if G.no_render(): G.photo_queue.append(q)
		else: await _shoot_special(q, v)
	return paths

func _shoot_special(q: Dictionary, v: Node3D) -> void:
	var lp: Vector3 = str_to_var(q.local); var side: float = q.side
	var b: Basis = v.global_transform.basis
	var out: Vector3 = (b.x * signf(side if side != 0.0 else 1.0)) if side != 0.0 else b.z
	var wp: Vector3 = v.global_transform * lp
	var node := Node3D.new(); get_tree().root.add_child(node); node.global_position = wp + out * 0.25
	node.global_transform = Transform3D(Basis.looking_at(-out, Vector3.UP), node.global_position)
	if q.kind == "defect":
		_defect_visual(node, q.defect, wp, v)
		await _snap(wp, wp + out * 2.6 + Vector3(0, 0.6, 0) + b.z * 0.8, q.path)
	else:
		_plate_visual(node, q.plate)
		await _snap(node.global_position, node.global_position + out * 0.55, q.path)
	node.queue_free()

func _defect_visual(n: Node3D, kind: String, wp: Vector3, v: Node3D) -> void:
	var k := Kit.new()
	var m := StandardMaterial3D.new(); m.roughness = 0.08; m.metallic = 0.3
	match kind:
		"oil", "coolant":
			m.albedo_color = Color(0.12, 0.08, 0.03) if kind == "oil" else Color(0.15, 0.55, 0.25)
			for i in 9: k.sphere(m, randf_range(0.04, 0.09), Vector3(randf_range(-0.25, 0.25), randf_range(-0.5, 0.2), 0.02), Vector3(1, 1.8, 0.25), 8)   # потёки
			for i in 4: k.box(m, Vector3(0.03, randf_range(0.3, 0.7), 0.01), Vector3(randf_range(-0.2, 0.2), -0.45, 0.03))
			var gy: float = G.world.terrain.height_at(wp.x, wp.z) - n.global_position.y + 0.02
			k.cyl(m, 0.9, 0.9, 0.01, Vector3(0, gy, 0.6), Vector3.ZERO, 20)   # лужа под узлом
		"crack":
			m.albedo_color = Color(0.03, 0.03, 0.03); m.metallic = 0.0
			var pts := [Vector3(-0.3, 0.1, 0.03)]
			for i in 7: pts.append(pts.back() + Vector3(0.09, randf_range(-0.07, 0.07), 0))
			k.tube(m, pts, 0.008, 4)
			var rust := StandardMaterial3D.new(); rust.albedo_color = Color(0.45, 0.22, 0.08); k.box(rust, Vector3(0.7, 0.04, 0.005), Vector3(0.0, 0.08, 0.025))
		"burn":
			m.albedo_color = Color(0.05, 0.04, 0.04); m.metallic = 0.0; m.roughness = 0.9
			for i in 6: k.sphere(m, randf_range(0.04, 0.1), Vector3(randf_range(-0.2, 0.2), randf_range(-0.15, 0.15), 0.02), Vector3(1, 1, 0.2), 8)
		_:
			m.albedo_color = Color(0.75, 0.75, 0.78); m.metallic = 0.9
			for i in 8: k.box(m, Vector3(randf_range(0.15, 0.4), 0.006, 0.005), Vector3(randf_range(-0.2, 0.2), randf_range(-0.2, 0.2), 0.025), Vector3(0, 0, randf_range(-0.4, 0.4)))
	k.build(n)
	var mark := Label3D.new(); mark.text = "◯"; mark.font_size = 160; mark.pixel_size = 0.004; mark.modulate = Color(1, 0.15, 0.1); mark.position = Vector3(0, -0.1, 0.06); n.add_child(mark)   # обвод маркером

func _plate_visual(n: Node3D, pl: Dictionary) -> void:
	var k := Kit.new()
	var steel := StandardMaterial3D.new(); steel.albedo_color = Color(0.78, 0.79, 0.8); steel.metallic = 0.85; steel.roughness = 0.35
	var dark := StandardMaterial3D.new(); dark.albedo_color = Color(0.1, 0.1, 0.12)
	k.box(steel, Vector3(0.34, 0.22, 0.006), Vector3.ZERO); k.box(dark, Vector3(0.34, 0.03, 0.007), Vector3(0, 0.095, 0))
	for c in [Vector2(-0.15, -0.09), Vector2(0.15, -0.09), Vector2(-0.15, 0.09), Vector2(0.15, 0.09)]: k.cyl(steel, 0.008, 0.008, 0.01, Vector3(c.x, c.y, 0.004), Vector3(PI / 2, 0, 0), 8)   # заклёпки
	k.build(n)
	var lines := [[pl.brand, 34, Color(1, 0.85, 0.1), 0.095], [pl.name, 14, Color(0.05, 0.05, 0.06), 0.055], ["PART No.  " + pl.cat, 17, Color(0.05, 0.05, 0.06), 0.02],
		["SERIAL No.  " + pl.serial, 17, Color(0.05, 0.05, 0.06), -0.02], ["MFG  " + pl.mfg + "     " + pl.hours, 12, Color(0.15, 0.15, 0.16), -0.06], ["MADE IN JAPAN", 10, Color(0.15, 0.15, 0.16), -0.088]]
	for L in lines:
		var l := Label3D.new(); l.text = L[0]; l.font_size = L[1] * 4; l.pixel_size = 0.00042; l.modulate = L[2]; l.outline_size = 0
		l.position = Vector3(0, L[3], 0.005); l.shaded = false; n.add_child(l)

## Отложенный снимок (прогон без графики)
static func enqueue(path: String, v: Node3D, target: Vector3, from: Vector3) -> void:
	G.photo_queue.append({"path": path, "unit": v.get("number"), "xform": var_to_str(v.global_transform), "target": var_to_str(target), "from": var_to_str(from)})

## Досъёмка отложенных кадров: машина на мгновение ставится в положение на момент события
func flush_queue() -> void:
	for q in G.photo_queue:
		if FileAccess.file_exists(q.path): continue
		var v: Node3D = null
		for x in G.world.vehicles: if is_instance_valid(x) and x.get("number") == q.unit: v = x
		var old := Transform3D()
		if v:
			old = v.global_transform
			if v is RigidBody3D: v.freeze = true
			if str(q.xform) != "": v.global_transform = str_to_var(q.xform)
			for i in 3: await get_tree().process_frame
		if q.get("kind", "") in ["defect", "plate"] and v: await _shoot_special(q, v)
		else: await _snap(str_to_var(q.target), str_to_var(q.from), q.path)
		if v: v.global_transform = old
	G.photo_queue.clear()

## Серия снимков машины: общий вид спереди-сбоку, сзади, крупный план, место
func shoot_vehicle(v: Node3D, name: String) -> Array:
	var out := []
	var p := v.global_position + Vector3(0, 2.0, 0)
	var b := v.global_transform.basis
	var views := [p + b.z * 14.0 + b.x * 10.0 + Vector3(0, 4, 0), p - b.z * 14.0 - b.x * 9.0 + Vector3(0, 3, 0), p + b.x * 6.0 + Vector3(0, 1.5, 0), p + Vector3(0, 40, 25)]
	if G.no_render():
		# без видеовывода: снимок откладывается — запоминаются машина, её положение и ракурсы; кадры снимаются при просмотре с графикой
		for i in views.size():
			var path := "user://photos/%s_%d.png" % [name, i + 1]
			enqueue(path, v, p, views[i]); out.append(path)
		return out
	for i in views.size():
		var f: String = await _snap(p, views[i], "user://photos/%s_%d.png" % [name, i + 1])
		if f != "": out.append(f)
	return out
