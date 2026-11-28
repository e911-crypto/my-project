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

## Серия снимков машины: общий вид спереди-сбоку, сзади, крупный план, место
func shoot_vehicle(v: Node3D, name: String) -> Array:
	var out := []
	if DisplayServer.get_name() == "headless": return out   # без видеовывода снимки невозможны (серверный прогон)
	var p := v.global_position + Vector3(0, 2.0, 0)
	var b := v.global_transform.basis
	var views := [p + b.z * 14.0 + b.x * 10.0 + Vector3(0, 4, 0), p - b.z * 14.0 - b.x * 9.0 + Vector3(0, 3, 0), p + b.x * 6.0 + Vector3(0, 1.5, 0), p + Vector3(0, 40, 25)]
	for i in views.size():
		var f: String = await _snap(p, views[i], "user://photos/%s_%d.png" % [name, i + 1])
		if f != "": out.append(f)
	return out
