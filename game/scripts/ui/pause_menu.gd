class_name PauseMenu
extends ColorRect
## Меню паузы по Esc: настройки во время игры, сохранение и выход (раньше настройки были только на стартовом экране).
## Пока меню открыто, игра стоит; при закрытии возвращается прежняя скорость.

var hud: Hud
var _was_paused := false

const HELP := "W A S D или стрелки — камера · Q / E — поворот · колесо — приближение\nправая кнопка — вращение · левая или средняя — сдвиг · двойной щелчок — выбрать технику\nF — вид от первого лица (Shift — бег, Ctrl — присесть) · H — помощник · Esc — это меню"

func setup(h: Hud) -> void:
	hud = h
	name = "PauseMenu"
	color = Color(0.02, 0.03, 0.05, 0.72)
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_was_paused = G.paused
	if not G.paused:
		hud._set_speed(0)
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(cc)
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", hud._sb(Color(0.08, 0.1, 0.13, 0.97)))
	pc.custom_minimum_size = Vector2(620, 0)
	cc.add_child(pc)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	pc.add_child(vb)
	var title := Label.new()
	title.text = "Пауза"
	title.add_theme_font_size_override("font_size", 26)
	title.add_theme_color_override("font_color", Color(0.96, 0.71, 0.0))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(title)
	hud._load_settings()
	hud._settings_row(vb)
	var help := Label.new()
	help.text = HELP
	help.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	help.add_theme_color_override("font_color", Color(0.85, 0.87, 0.9))
	vb.add_child(help)
	var note := Label.new()
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.add_theme_color_override("font_color", Color(0.37, 0.83, 0.55))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	vb.add_child(row)
	_button(row, "  Продолжить  ", close)
	_button(row, "  Сохранить  ", func() -> void:
		G.save_game()
		note.text = "Игра сохранена")
	_button(row, "  Сохранить и выйти  ", func() -> void:
		G.save_game()
		get_tree().quit())
	_button(row, "  Выйти без сохранения  ", func() -> void: get_tree().quit())
	vb.add_child(note)

func _button(row: HBoxContainer, text: String, on_press: Callable) -> void:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(on_press)
	row.add_child(b)

func close() -> void:
	if not _was_paused:
		hud._set_speed(int(G.speed))
	queue_free()
