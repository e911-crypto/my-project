class_name Guide
extends PanelContainer
## «Помощник новичка»: короткие задания, которые знакомят с управлением и вкладками.
## Каждый шаг засчитывается сам, когда игрок его выполнил; пройденные шаги запоминаются (user://guide.cfg).
## Свернуть — кнопка «—», вернуть — клавиша H. После всех шагов помощник показывает советы по работе предприятия.

const SAVE := "user://guide.cfg"
var hud: Hud
var title: Label
var body: RichTextLabel
var done := {}
var _t := 0.0
var _cam0 := Vector3.INF
var _dist0 := -1.0
var _tip_i := 0
var _tip_t := 0.0

## [ключ, задание, подсказка как выполнить]
const STEPS := [
	["look", "Осмотрите карьер", "Колесо мыши — приближение, правая кнопка — вращение, левая — сдвиг, WASD — перемещение."],
	["select", "Выберите самосвал", "Двойной щелчок левой кнопкой по самосвалу — откроется его карточка: рейс, груз, топливо, экипаж."],
	["follow", "Следуйте за машиной", "В карточке машины нажмите «🎥 Следовать» — камера поедет за ней."],
	["disp", "Откройте диспетчерскую", "Вкладка «🚛 Диспетчерская» внизу — где каждая машина и что делает."],
	["speed", "Ускорьте время", "Кнопка «10×» вверху — смена пройдёт быстрее. «⏸» — пауза."],
	["docs", "Посмотрите документы", "Вкладка «📄 Документы» — путевые листы, наряды, акты; документ открывается щелчком."],
	["fp", "Пройдитесь пешком", "Клавиша F — вид от первого лица: можно зайти в любое здание, в столовую, в РМУ. F или Esc — назад."],
	["down", "Разберите простои", "Вкладка «⚠ Простои» — что и почему стоит; от простоев зависят тонны и деньги."],
]
const TIPS := [
	"Совет: самосвал без топлива встанет посреди рейса — следите за заправкой во вкладке «Диспетчерская».",
	"Совет: в четверг идёт обход ТБ — замечания влияют на премию бригады.",
	"Совет: в туман и метель скорость в карьере ограничена, массовый взрыв переносится.",
	"Совет: ТО по графику дешевле аварийного ремонта — вкладка «📅 График ТО».",
	"Совет: в 08:00 и 20:00 пересменка — автобусы везут смену, техника стоит 20–30 минут.",
	"Совет: двойной щелчок по экскаватору покажет, сколько он ждал самосвалов за смену.",
	"Совет: деньги на развитие — вкладка «📈 Развитие»: новые самосвалы, жилые модули, посты РМУ.",
	"Совет: H — показать или скрыть помощника.",
]

func _ready() -> void:
	add_theme_stylebox_override("panel", hud._sb(Color(0.06, 0.09, 0.07, 0.9)))
	anchor_left = 1.0; anchor_right = 1.0; anchor_top = 1.0; anchor_bottom = 1.0; offset_left = -380; offset_right = -10
	offset_bottom = -56; offset_top = -56; grow_vertical = Control.GROW_DIRECTION_BEGIN   # справа внизу — не мешает карточке машины
	custom_minimum_size = Vector2(370, 0); mouse_filter = Control.MOUSE_FILTER_STOP
	var vb := VBoxContainer.new(); add_child(vb)
	var hb := HBoxContainer.new(); vb.add_child(hb)
	title = Label.new(); title.add_theme_color_override("font_color", Color(0.55, 0.95, 0.6)); title.size_flags_horizontal = Control.SIZE_EXPAND_FILL; hb.add_child(title)
	var bh := Button.new(); bh.text = "—"; bh.focus_mode = Control.FOCUS_NONE; bh.tooltip_text = "Скрыть (H)"; bh.pressed.connect(func(): visible = false); hb.add_child(bh)
	body = RichTextLabel.new(); body.bbcode_enabled = true; body.fit_content = true; body.custom_minimum_size = Vector2(350, 0); body.scroll_active = false; vb.add_child(body)
	var cf := ConfigFile.new()
	if cf.load(SAVE) == OK: done = cf.get_value("guide", "done", {})
	_render()

func _save() -> void:
	var cf := ConfigFile.new(); cf.set_value("guide", "done", done); cf.save(SAVE)

func _current() -> int:
	for i in STEPS.size():
		if not done.has(STEPS[i][0]): return i
	return -1

func _check(key: String) -> bool:
	var w = G.world
	if w == null: return false
	match key:
		"look":
			if _cam0 == Vector3.INF: _cam0 = w.rig.target; _dist0 = w.rig.dist; return false
			return w.rig.target.distance_to(_cam0) > 40.0 or absf(w.rig.dist - _dist0) > _dist0 * 0.3 or w.rig.follow != null
		"select": return hud.selected != null
		"follow": return w.rig.follow != null
		"disp": return hud.tab == "disp"
		"speed": return G.speed >= 10 and not G.paused
		"docs": return hud.tab == "docs"
		"fp": return w.fp != null
		"down": return hud.tab == "down"
	return false

func _process(dt: float) -> void:
	_t -= dt / maxf(1.0, Engine.time_scale)       # проверка раз в полсекунды реального времени при любом ускорении
	if _t > 0.0: return
	_t = 0.5
	var i := _current()
	if i >= 0:
		if _check(STEPS[i][0]):
			done[STEPS[i][0]] = true; _save()
			G.add_log("Помощник", "Готово: %s." % STEPS[i][1], "good")
			_render()
	else:
		_tip_t -= 0.5
		if _tip_t <= 0.0: _tip_t = 45.0; _tip_i = (_tip_i + 1) % TIPS.size(); _render()

func _render() -> void:
	var i := _current()
	var n := STEPS.size(); var k := n if i < 0 else i
	if i < 0:
		title.text = "Помощник · обучение пройдено"
		body.text = "[color=#cfe8d2]%s[/color]" % TIPS[_tip_i]
		return
	title.text = "Помощник · шаг %d из %d" % [k + 1, n]
	var s := "[b]%s[/b]\n[color=#cfe8d2]%s[/color]\n" % [STEPS[i][1], STEPS[i][2]]
	s += "[color=#7f9a85]"
	for j in n: s += ("✔ " if done.has(STEPS[j][0]) else ("▶ " if j == i else "· "))
	s += "[/color]"
	body.text = s

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed and not ev.echo and ev.keycode == KEY_H:
		visible = not visible
