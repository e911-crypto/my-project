extends Node3D
## СТЕНД: Нияра (NiyaraFigure) под игровым светом — кадры с четырёх сторон в каске и без, голова крупно.
## Запуск: godot --path game res://tests/niyara_view.tscn -- --out=/tmp/niyara  [--sun=азимут,высота]

var args := {}

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("="); args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var out := String(args.get("out", "/tmp/niyara")); DirAccess.make_dir_recursive_absolute(out)
	var s := String(args.get("sun", "25,42")).split_floats(",")
	var sun := FigureView.make_stage(self, s[0], s[1])
	var fig := NiyaraFigure.new(); add_child(fig)
	var cam := Camera3D.new(); cam.fov = 30.0; add_child(cam); cam.current = true
	var az := deg_to_rad(s[0]); var el := deg_to_rad(s[1])
	var views := {"1_front": 0.0, "2_left": 90.0, "3_back": 180.0, "4_right": 270.0}
	var only: String = String(args.get("only", ""))
	for helmet in [true, false]:
		fig.set_helmet(helmet)
		for vn in views:
			if only != "" and not (vn as String).contains(only): continue
			var a := deg_to_rad(float(views[vn]))
			var dir := Vector3(sin(a), 0, cos(a))
			# свет идёт вместе с камерой: каждая сторона освещена одинаково (как на листе сравнения)
			var la := a - az if is_equal_approx(float(views[vn]), 90.0) else a + az        # сбоку свет смещён к лицу, а не к затылку
			var d := Vector3(sin(la) * cos(el), sin(el), cos(la) * cos(el)); sun.look_at_from_position(d * 20.0, Vector3.ZERO, Vector3.UP)
			cam.fov = 30.0; cam.look_at_from_position(dir * 3.7 + Vector3(0, 0.95, 0), Vector3(0, 0.87, 0), Vector3.UP)
			await _shot("%s/niyara_%s_%s.png" % [out, "helmet" if helmet else "nohelmet", vn])
			cam.fov = 14.0; cam.look_at_from_position(dir * 2.6 + Vector3(0, 1.62, 0), Vector3(0, 1.57, 0), Vector3.UP)
			await _shot("%s/niyara_%s_%s_head.png" % [out, "helmet" if helmet else "nohelmet", vn])
	print("Скриншот: серия готова")
	get_tree().quit()

func _shot(path: String) -> void:
	for i in 6: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path); print("Кадр: ", path)
