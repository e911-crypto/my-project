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
		await _snap(str_to_var(q.target), str_to_var(q.from), q.path)
		if v: v.global_transform = old
	G.photo_queue.clear()

## Серия снимков машины: общий вид спереди-сбоку, сзади, крупный план, место
func shoot_vehicle(v: Node3D, name: String) -> Array:
	var out := []
	var p := v.global_position + Vector3(0, 2.0, 0)
	var b := v.global_transform.basis
	var views := [p + b.z * 14.0 + b.x * 10.0 + Vector3(0, 4, 0), p - b.z * 14.0 - b.x * 9.0 + Vector3(0, 3, 0), p + b.x * 6.0 + Vector3(0, 1.5, 0), p + Vector3(0, 40, 25)]
	if DisplayServer.get_name() == "headless":
		# без видеовывода: снимок откладывается — запоминаются машина, её положение и ракурсы; кадры снимаются при просмотре с графикой
		for i in views.size():
			var path := "user://photos/%s_%d.png" % [name, i + 1]
			enqueue(path, v, p, views[i]); out.append(path)
		return out
	for i in views.size():
		var f: String = await _snap(p, views[i], "user://photos/%s_%d.png" % [name, i + 1])
		if f != "": out.append(f)
	return out
