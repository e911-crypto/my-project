class_name StampView
extends SubViewport
## Печать ТОО «Горно-рудные технологии» для путевых листов (игровая): круглая, синяя, двойное внешнее кольцо,
## круговая надпись, в центре «ГРТ» со скрещёнными горными молотками, «ПРОЕКТ «ЁШЛИК-1»», «ДЛЯ ПУТЕВЫХ ЛИСТОВ».
## Оттиск слегка повёрнут и неравномерно прокрашен. Текстура — get_texture() (ViewportTexture).

const S := 260

class Drawer extends Node2D:
	var ink := Color(0.14, 0.24, 0.72, 0.85)
	func _draw() -> void:
		var f: Font = ThemeDB.fallback_font
		var c := Vector2(S * 0.5, S * 0.5)
		draw_set_transform(c, deg_to_rad(-9.0), Vector2.ONE)   # оттиск чуть повёрнут
		draw_arc(Vector2.ZERO, 124.0, 0.0, TAU, 96, ink, 3.2, true)
		draw_arc(Vector2.ZERO, 117.0, 0.0, TAU, 96, ink, 1.4, true)
		draw_arc(Vector2.ZERO, 74.0, 0.0, TAU, 72, ink, 2.0, true)
		# круговая надпись между кольцами
		var txt := "ТОО «ГОРНО-РУДНЫЕ ТЕХНОЛОГИИ» • РЕСПУБЛИКА КАЗАХСТАН • "
		var n := txt.length()
		for i in n:
			var a := -PI / 2.0 + TAU * float(i) / n
			var p := Vector2(cos(a), sin(a)) * 96.0
			var xf := Transform2D(a + PI / 2.0, p).rotated_local(0.0)
			draw_set_transform_matrix(Transform2D(deg_to_rad(-9.0), c) * xf)
			draw_char(f, Vector2(-5, 6), txt[i], 15, ink)
		draw_set_transform(c, deg_to_rad(-9.0), Vector2.ONE)
		# скрещённые горные молотки
		for sx in [-1.0, 1.0]:
			var a0 := Vector2(sx * -16.0, -30.0); var a1 := Vector2(sx * 16.0, -56.0)
			draw_line(a0, a1, ink, 2.6, true)
			var dir := (a1 - a0).normalized(); var nrm := Vector2(-dir.y, dir.x)
			draw_line(a1 - nrm * 7.0, a1 + nrm * 7.0, ink, 4.0, true)
		_text(f, "ПРОЕКТ «ЁШЛИК-1»", Vector2(0, -20), 12)
		_text(f, "ГРТ", Vector2(0, 18), 44)
		_text(f, "ДЛЯ ПУТЕВЫХ", Vector2(0, 38), 12)
		_text(f, "ЛИСТОВ", Vector2(0, 52), 12)
		# неравномерная прокраска: светлые «проплешины»
		var rng := RandomNumberGenerator.new(); rng.seed = 7
		for i in 70:
			var p := Vector2(rng.randf_range(-125, 125), rng.randf_range(-125, 125))
			draw_circle(p, rng.randf_range(1.0, 3.5), Color(1, 1, 1, 0.55))
	func _text(f: Font, s: String, pos: Vector2, size: int) -> void:
		var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
		draw_string(f, pos - Vector2(w * 0.5, 0), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, ink)

func _ready() -> void:
	size = Vector2i(S, S); transparent_bg = true; disable_3d = true
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(Drawer.new())
