class_name Hud
extends CanvasLayer
## Интерфейс управления предприятием: время, погода, счёт (₸), скорость игры, вкладки,
## карточка выбранной техники, уведомления.

var top: HBoxContainer
var l_time: Label
var l_weather: Label
var l_money: Label
var l_prod: Label
var speed_btns := {}
var panel: PanelContainer
var panel_text: RichTextLabel
var stamp: StampView
var tab := ""
var sel_panel: PanelContainer
var sel_text: RichTextLabel
var selected = null
var toasts: VBoxContainer
var _t := 0.0

func _ready() -> void:
	var theme := Theme.new()
	theme.default_font_size = 15
	var root := Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.theme = theme; add_child(root)
	# верхняя панель
	var tp := PanelContainer.new(); tp.set_anchors_preset(Control.PRESET_TOP_WIDE); tp.add_theme_stylebox_override("panel", _sb(Color(0.05, 0.06, 0.08, 0.82))); root.add_child(tp)
	top = HBoxContainer.new(); top.add_theme_constant_override("separation", 14); tp.add_child(top)
	l_time = _lbl(top, Color(0.96, 0.71, 0.0))
	for s in [0, 1, 2, 5, 10, 20, 50]:
		var b := Button.new(); b.text = "⏸" if s == 0 else "%d×" % s; b.toggle_mode = true; b.focus_mode = Control.FOCUS_NONE
		b.pressed.connect(_set_speed.bind(s)); top.add_child(b); speed_btns[s] = b
	l_money = _lbl(top, Color(0.37, 0.83, 0.55)); l_weather = _lbl(top, Color.WHITE); l_prod = _lbl(top, Color(0.85, 0.85, 0.85))
	# вкладки внизу
	var bar := HBoxContainer.new(); bar.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); bar.position = Vector2(10, -48); bar.anchor_top = 1.0; bar.anchor_bottom = 1.0; bar.offset_top = -48; root.add_child(bar)
	for t in [["disp", "🚛 Диспетчерская"], ["prod", "⛏ Производство"], ["complex", "📡 Комплекс"], ["fin", "₸ Финансы"], ["shifts", "👷 Смены"], ["comp", "🔩 Агрегаты"], ["tires", "🛞 Шины"], ["dev", "📈 Развитие"], ["tb", "🦺 ТБ"], ["sched", "📅 График ТО"], ["store", "📦 Склад и ТО"], ["down", "⚠ Простои"], ["docs", "📄 Документы"], ["log", "📋 Журнал"]]:
		var b := Button.new(); b.text = t[1]; b.focus_mode = Control.FOCUS_NONE; b.pressed.connect(_open.bind(t[0])); bar.add_child(b)
	panel = PanelContainer.new(); panel.add_theme_stylebox_override("panel", _sb(Color(0.07, 0.09, 0.12, 0.93)))
	panel.anchor_top = 1.0; panel.anchor_bottom = 1.0; panel.offset_top = -470; panel.offset_bottom = -56; panel.offset_left = 10; panel.offset_right = 760; panel.visible = false; root.add_child(panel)
	panel_text = RichTextLabel.new(); panel_text.bbcode_enabled = true; panel_text.scroll_active = true; panel_text.meta_clicked.connect(_on_meta); panel.add_child(panel_text)
	sel_panel = PanelContainer.new(); sel_panel.add_theme_stylebox_override("panel", _sb(Color(0.07, 0.09, 0.12, 0.93)))
	sel_panel.anchor_left = 1.0; sel_panel.anchor_right = 1.0; sel_panel.offset_left = -360; sel_panel.offset_right = -10; sel_panel.offset_top = 60; sel_panel.offset_bottom = 480; sel_panel.visible = false; root.add_child(sel_panel)
	var vb := VBoxContainer.new(); sel_panel.add_child(vb)
	sel_text = RichTextLabel.new(); sel_text.bbcode_enabled = true; sel_text.fit_content = true; sel_text.custom_minimum_size = Vector2(330, 340); vb.add_child(sel_text)
	var hb := HBoxContainer.new(); vb.add_child(hb)
	var bf := Button.new(); bf.text = "🎥 Следовать"; bf.pressed.connect(func(): if selected: G.world.rig.follow = selected); hb.add_child(bf)
	var bc := Button.new(); bc.text = "✕"; bc.pressed.connect(func(): select(null)); hb.add_child(bc)
	toasts = VBoxContainer.new(); toasts.position = Vector2(12, 56); toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(toasts)
	G.log_added.connect(_toast)
	var quiet := false        # снимки и прогоны без окна — без помощника
	for a2 in OS.get_cmdline_user_args(): if str(a2).begins_with("--shot=") and str(a2) != "--shot=none" and not OS.get_cmdline_user_args().has("--guide"): quiet = true
	if not quiet:
		var gd := Guide.new(); gd.hud = self; gd.name = "Guide"; root.add_child(gd)
	_set_speed(1)
	_start_panel(root)

## Стартовый экран беты: продолжить сохранённую игру или начать новую, подсказка по управлению
const VERSION := "Бета 0.7"
var start_box: Control
func _start_panel(root: Control) -> void:
	if DisplayServer.get_name() == "headless": return
	for a in OS.get_cmdline_user_args():
		if str(a).begins_with("--shot") or str(a).begins_with("--docshots"): return
	var has_save := FileAccess.file_exists(G.SAVE_PATH)
	_set_speed(0)   # пауза до выбора
	start_box = ColorRect.new(); (start_box as ColorRect).color = Color(0.02, 0.03, 0.05, 0.72); start_box.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(start_box)
	var cc := CenterContainer.new(); cc.set_anchors_preset(Control.PRESET_FULL_RECT); start_box.add_child(cc)
	var pc := PanelContainer.new(); pc.add_theme_stylebox_override("panel", _sb(Color(0.08, 0.1, 0.13, 0.97))); pc.custom_minimum_size = Vector2(620, 0); cc.add_child(pc)
	var vb := VBoxContainer.new(); vb.add_theme_constant_override("separation", 10); pc.add_child(vb)
	var t := Label.new(); t.text = "Mining Industry Simulator"; t.add_theme_font_size_override("font_size", 30); t.add_theme_color_override("font_color", Color(0.96, 0.71, 0.0)); t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; vb.add_child(t)
	var st := Label.new(); st.text = "Проект «Ёшлик-1» · ТОО «Горно-рудные технологии» · %s" % VERSION; st.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; vb.add_child(st)
	var help := Label.new(); help.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	help.text = "Управление:\n• W A S D или стрелки — перемещение камеры, Q / E — поворот\n• колесо мыши — приближение, правая кнопка — вращение, левая или средняя — сдвиг\n• двойной щелчок по самосвалу или экскаватору — карточка машины\n• F — вид от первого лица (ходьба, вход в здания), H — помощник новичка\n• кнопки вверху — пауза и скорость времени (1×–50×)\n• вкладки внизу — диспетчерская, производство, финансы, смены, агрегаты, развитие, ТБ, график ТО, склад, простои, документы, журнал\n\nИгра сохраняется автоматически раз в игровые сутки и при закрытии окна."
	help.add_theme_color_override("font_color", Color(0.85, 0.87, 0.9)); vb.add_child(help)
	_load_settings(); _settings_row(vb)
	var hb := HBoxContainer.new(); hb.alignment = BoxContainer.ALIGNMENT_CENTER; hb.add_theme_constant_override("separation", 14); vb.add_child(hb)
	if has_save:
		var bc := Button.new(); bc.text = "  Продолжить (%s)  " % G.format_time(); bc.pressed.connect(_start_close); hb.add_child(bc)
	var bn := Button.new(); bn.text = "  Новая игра  " if has_save else "  Начать игру  "; bn.pressed.connect(_start_new.bind(has_save)); hb.add_child(bn)
	var bq := Button.new(); bq.text = "  Выход  "; bq.pressed.connect(func(): get_tree().quit()); hb.add_child(bq)

# ---------- настройки: качество графики, громкость, полный экран (хранятся в user://settings.cfg) ----------
const SETTINGS_PATH := "user://settings.cfg"
var settings := {"gfx": 2, "volume": 80, "fullscreen": false, "res": "1600x900", "rays": true}
const RES := ["1280x720", "1600x900", "1920x1080", "2560x1440", "3840x2160"]   # выбор разрешения (заказчик 24.12.2026)
var _gfx_orig := {}

func _load_settings() -> void:
	var cf := ConfigFile.new()
	if cf.load(SETTINGS_PATH) == OK:
		for k in settings: settings[k] = cf.get_value("main", k, settings[k])
	_apply_settings()

func _save_settings() -> void:
	var cf := ConfigFile.new()
	for k in settings: cf.set_value("main", k, settings[k])
	cf.save(SETTINGS_PATH)

## Качество графики: 0 — низкое (слабые ноутбуки), 1 — среднее, 2 — высокое (как задумано)
func _apply_settings() -> void:
	var vp := get_viewport(); var lvl := int(settings.gfx)
	vp.scaling_3d_scale = [0.6, 0.8, 1.0][lvl]
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][lvl] if lvl < 2 else (_gfx_orig.get("msaa", vp.msaa_3d) as Viewport.MSAA)
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 8192][lvl], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_ULTRA][lvl])
	for we: WorldEnvironment in get_tree().root.find_children("*", "WorldEnvironment", true, false):
		var env := we.environment
		if env == null: continue
		if _gfx_orig.is_empty(): _gfx_orig = {"ssao": env.ssao_enabled, "glow": env.glow_enabled, "fog": env.volumetric_fog_enabled, "sdfgi": env.sdfgi_enabled, "ssil": env.ssil_enabled, "msaa": vp.msaa_3d}
		env.ssao_enabled = bool(_gfx_orig.ssao) and lvl >= 1
		env.ssil_enabled = bool(_gfx_orig.ssil) and lvl >= 2
		env.sdfgi_enabled = bool(_gfx_orig.sdfgi) and lvl >= 2
		env.volumetric_fog_enabled = bool(_gfx_orig.fog) and lvl >= 1
		env.glow_enabled = bool(_gfx_orig.glow) and lvl >= 1
	RayScene.want(lvl >= 2 and bool(settings.rays))
	ParticleShadows.quality(lvl); get_tree().call_group("litter_field", "quality", lvl)
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.0001, float(settings.volume) / 100.0)))
	AudioServer.set_bus_mute(0, int(settings.volume) <= 0)
	if not G.world.args.has("shot"): _apply_res()
	var want_fs := bool(settings.fullscreen)
	if (DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN) != want_fs:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if want_fs else DisplayServer.WINDOW_MODE_WINDOWED)

## Разрешение: в окне — размер окна (по центру экрана, не больше экрана); на весь экран — разрешение трёхмерной картинки
## (надписи и меню — всегда в родном разрешении монитора). Размер меню — по высоте кадра.
func _apply_res() -> void:
	var rs := str(settings.res).split("x"); var want := Vector2i(int(rs[0]), int(rs[1])); var win := get_window()
	var scr := DisplayServer.screen_get_size(win.current_screen)
	if bool(settings.fullscreen):
		get_viewport().scaling_3d_scale = [0.6, 0.8, 1.0][int(settings.gfx)] * clampf(float(want.y) / maxf(1.0, float(scr.y)), 0.25, 1.0)
		win.content_scale_factor = clampf(float(scr.y) / 900.0, 0.8, 2.4)
	else:
		if win.size != want: win.size = want; win.position = DisplayServer.screen_get_position(win.current_screen) + (scr - want) / 2
		win.content_scale_factor = clampf(float(want.y) / 900.0, 0.8, 2.4)

func _settings_row(vb: VBoxContainer) -> void:
	var row := HBoxContainer.new(); row.alignment = BoxContainer.ALIGNMENT_CENTER; row.add_theme_constant_override("separation", 10); vb.add_child(row)
	var l1 := Label.new(); l1.text = "Графика:"; row.add_child(l1)
	var ob := OptionButton.new()
	for nm in ["Низкая (слабый ноутбук)", "Средняя", "Высокая"]: ob.add_item(nm)
	ob.selected = int(settings.gfx)
	ob.item_selected.connect(func(i: int): settings.gfx = i; _apply_settings(); _save_settings()); row.add_child(ob)
	var l3 := Label.new(); l3.text = "   Экран:"; row.add_child(l3)
	var rb := OptionButton.new(); var scr := DisplayServer.screen_get_size(get_window().current_screen)
	for i in RES.size():
		var r: PackedStringArray = str(RES[i]).split("x"); rb.add_item("%s × %s" % [r[0], r[1]])
		if int(r[0]) > scr.x or int(r[1]) > scr.y: rb.set_item_disabled(i, true)      # больше монитора — недоступно
	rb.selected = maxi(0, RES.find(str(settings.res)))
	rb.item_selected.connect(func(i: int): settings.res = RES[i]; _apply_settings(); _save_settings()); row.add_child(rb)
	var l2 := Label.new(); l2.text = "   Громкость:"; row.add_child(l2)
	var sl := HSlider.new(); sl.min_value = 0; sl.max_value = 100; sl.step = 5; sl.value = float(settings.volume); sl.custom_minimum_size = Vector2(120, 0); sl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	sl.value_changed.connect(func(v: float): settings.volume = int(v); _apply_settings(); _save_settings()); row.add_child(sl)
	var rc := CheckButton.new(); rc.text = "Отражения лучами"; rc.tooltip_text = "Настоящие отражения на стёклах, кузовах и воде. Работают при высоком качестве графики."; rc.button_pressed = bool(settings.rays)
	rc.toggled.connect(func(v: bool): settings.rays = v; _apply_settings(); _save_settings()); row.add_child(rc)
	var cb := CheckButton.new(); cb.text = "Полный экран"; cb.button_pressed = bool(settings.fullscreen)
	cb.toggled.connect(func(on: bool): settings.fullscreen = on; _apply_settings(); _save_settings()); row.add_child(cb)

func _start_close() -> void:
	if start_box: start_box.queue_free(); start_box = null
	_set_speed(1)

## Новая игра: сохранение удаляется, приложение перезапускается с чистого состояния
func _start_new(had_save: bool) -> void:
	if not had_save: _start_close(); return
	DirAccess.remove_absolute(ProjectSettings.globalize_path(G.SAVE_PATH))
	OS.set_restart_on_exit(true, OS.get_cmdline_args())
	get_tree().quit()

func _sb(c: Color) -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = c; s.set_corner_radius_all(8); s.set_content_margin_all(8); return s

func _lbl(parent: Node, c: Color) -> Label:
	var l := Label.new(); l.add_theme_color_override("font_color", c); parent.add_child(l); return l

func _set_speed(s: int) -> void:
	if s == 0: G.paused = not G.paused
	else:
		G.paused = false; G.speed = s
		# фиксированный шаг физики 1/60 с при любом ускорении — стабильность подвески и сцепления
		Engine.physics_ticks_per_second = 60 * s; Engine.max_physics_steps_per_frame = maxi(8, s + 4); Engine.time_scale = s
		# отладочная съёмка без видеокарты (--shotres): кадр рисуется секунды — за кадр считается много шагов физики, иначе время почти стоит
		if G.world and G.world.get("args") and G.world.args.has("shotres") and G.world.args.has("until_h"): Engine.max_physics_steps_per_frame = 2000
	get_tree().paused = false
	for k in speed_btns: speed_btns[k].button_pressed = (k == 0 and G.paused) or (k == int(G.speed) and not G.paused and k != 0)
	Engine.time_scale = 0.0001 if G.paused else G.speed

func _toast(e: Dictionary) -> void:
	var l := Label.new(); l.text = "%s: %s" % [e.who, e.text]; l.add_theme_color_override("font_color", Color(1, 0.6, 0.6) if e.kind == "bad" else Color(0.6, 1, 0.75) if e.kind == "good" else Color(1, 1, 1))
	l.add_theme_color_override("font_outline_color", Color.BLACK); l.add_theme_constant_override("outline_size", 4)
	toasts.add_child(l); toasts.move_child(l, 0)
	while toasts.get_child_count() > 5: toasts.get_child(toasts.get_child_count() - 1).queue_free(); break
	get_tree().create_timer(7.0, true, false, true).timeout.connect(func(): if is_instance_valid(l): l.queue_free())

func _open(t: String) -> void:
	tab = "" if tab == t else t; panel.visible = tab != ""; _render()

func _process(dt: float) -> void:
	_t += dt
	if _t < 0.25: return
	_t = 0.0
	var w = G.world
	if not w or not w.world_ready: return
	var si: Dictionary = G.shift_info()
	l_time.text = "🕐 %s · %s%s" % [G.format_time(), si.label, (" · бригада " + si.crew) if si.crew != "" else ""]
	l_money.text = "Счёт: " + G.fmt_money(G.balance)
	var env: EnvironmentCtrl = w.env_ctrl
	l_weather.text = "%s %+d°C" % [env.title(), int(env.temp)]
	l_prod.text = "Руда: %d т · Вскрыша: %d т%s · FPS %d" % [int(w.mining.ore_t), int(w.mining.dumped_t), (" · Задание дня: %d/%d" % [w.goals.done_count(), w.goals.goals.size()]) if w.get("goals") and not w.goals.goals.is_empty() else "", Engine.get_frames_per_second()]
	if tab != "": _render()
	if selected: _render_sel()

func _bar(v: float) -> String:
	var n := int(round(clampf(v, 0, 1) * 10)); var c := "#5fd38d" if v > 0.55 else "#f4b400" if v > 0.25 else "#ff6b6b"
	return "[color=%s]%s[/color][color=#333]%s[/color]" % [c, "█".repeat(n), "█".repeat(10 - n)]

func _st(v) -> String:
	var c: String = {"work": "#a6f0c4", "idle": "#f0e3a6", "broken": "#ffb0b0", "repair": "#a6c8f0"}.get(v.status, "#ffffff")
	return "[color=%s]%s[/color]" % [c, v.status_text]

## Оформление панели: тёмная (вкладки) или «бумажный бланк» (просмотр документа — росписи и печать видны как на бумаге)
func _paper(on: bool) -> void:
	panel.add_theme_stylebox_override("panel", _sb(Color(1.0, 1.0, 1.0, 1.0) if on else Color(0.07, 0.09, 0.12, 0.93)))
	panel_text.add_theme_color_override("default_color", Color(0.07, 0.07, 0.09) if on else Color(1, 1, 1))
	panel_text.add_theme_color_override("table_border", Color(0.3, 0.3, 0.3) if on else Color(0, 0, 0, 0))

func _render() -> void:
	var w = G.world; var t := ""
	if tab != "docview": _paper(false)
	match tab:
		"disp":
			t = "[b][color=#f4b400]Диспетчерская[/color][/b] · рейсов: %d · план: руда %d%% / вскрыша %d%%\n\n" % [w.dispatcher.trips, int(w.dispatcher.plan.EX1 * 100), int(w.dispatcher.plan.EX2 * 100)]
			t += "[table=4][cell][b]№[/b]  [/cell][cell][b]Тип[/b]  [/cell][cell][b]Состояние[/b]  [/cell][cell][b]Топливо[/b][/cell]"
			for v in w.vehicles:
				t += "[cell][url=%s]%s[/url]  [/cell][cell]%s  [/cell][cell]%s  [/cell][cell]%s[/cell]" % [v.number, v.number, v.kind_name, _st(v), _bar(v.fuel / v.fuel_cap)]
			for s in w.pending:
				t += "[cell]%s  [/cell][cell]%s  [/cell][cell][color=#9ab]Поставка/сборка по графику: %s[/color]  [/cell][cell][/cell]" % [s.number, s.get("name", s.kind), "%02d–%02d.12" % [s.assembly[0], s.assembly[1]]]
			t += "[/table]"
		"prod":
			var m: Mining = w.mining
			t = "[b][color=#f4b400]Производство[/color][/b]\n\nДобыто руды: [b]%d т[/b]\nВскрыша на отвал: [b]%d т[/b]\nРуда за сутки: %d т · Вскрыша за сутки: %d т\nОстаток на рудном складе: %d т\nТопливо на АЗС: %s %d л\nРасход ДТ всего: %d л\n\n" % [int(m.ore_t), int(m.dumped_t), int(m.day_ore), int(m.day_over), int(m.rom_t), _bar(w.fuel_station.stock / w.fuel_station.cap), int(w.fuel_station.stock), int(G.fuel_liters)]
			if OverlandConveyor.me != null: t += OverlandConveyor.me.line.render()
			if w.get("goals"): t += w.goals.render()
			for F in m.faces.values(): t += "%s: развал %s %d т · очередь %d\n" % [F.name, _bar(F.pile.tonnes / F.pile.max_t), int(F.pile.tonnes), F.queue.size()]
			if w.get("blasting"): t += w.blasting.render()
		"complex":      # наблюдение за карьером и линия руды: радар борта, съёмка, водоотлив, конвейер
			if SlopeRadar.me != null and is_instance_valid(SlopeRadar.me): t = SlopeRadar.me.render()
			if PitDrain.me != null and is_instance_valid(PitDrain.me): t += PitDrain.me.render()
			if DroneSurvey.me != null and is_instance_valid(DroneSurvey.me): t += DroneSurvey.me.render()
			if OverlandConveyor.me != null and is_instance_valid(OverlandConveyor.me): t += OverlandConveyor.me.line.render() + "[url=line:toggle][color=#9cc7ff]▶ %s линию[/color][/url]\n" % ("Остановить" if OverlandConveyor.me.line.want else "Пустить")
		"fin":
			t = "[b][color=#f4b400]Финансы[/color][/b] · %s\n\n[b]Текущий месяц по статьям[/b]\n" % G.fmt_money(G.balance)
			for c in G.month_totals: t += "%s: [color=%s]%s[/color]\n" % [G.CATEGORY.get(c, c), "#ff8a8a" if G.month_totals[c] < 0 else "#8ee0b0", G.fmt_money(G.month_totals[c])]
			t += "\n[b]Последние операции[/b]\n"
			var L: Array = G.ledger.slice(maxi(0, G.ledger.size() - 20)); L.reverse()
			for l in L: t += "%s · %s · [color=%s]%s[/color]\n" % [l.t, l.note if l.note != "" else G.CATEGORY.get(l.cat, l.cat), "#ff8a8a" if l.amount < 0 else "#8ee0b0", G.fmt_money(l.amount)]
		"sched":
			t = "[b][color=#f4b400]График ТО и ППР — декабрь 2026, проект «%s»[/color][/b]\n%s\n\n" % [G.schedule.get("project", ""), G.schedule.get("company", "")]
			for u in G.schedule.get("units", []):
				var ev := []
				for e in u.events: ev.append("%02d.12 %s (%s ч)" % [int(e.day), e.name, str(e.hours)])
				t += "[b]%s №%s[/b]: %s\n" % [u.model, u.board if u.board else "—", ", ".join(ev)]
		"shifts":
			var si: Dictionary = G.shift_info(); var dc: String = G.day_crew_at(G.total_minutes())
			t = "[b][color=#f4b400]Сменный график[/color][/b]\n\nСейчас: [b]%s[/b]%s\n\n" % [si.label, (", бригада " + si.crew) if si.crew != "" else ""]
			t += "Дневная смена 08:00–19:30 — бригада [b]%s[/b]\nНочная смена 20:00–07:30 — бригада [b]%s[/b]\nПересменки: 07:30–08:00 и 19:30–20:00\n\n" % [dc, G.other_crew(dc)]
			t += "Ближайшая «горбатая» (смена чередования): [b]%s[/b]\n" % G.next_hump_text()
			t += "15-го числа: 08:00–14:00 работает бывшая дневная бригада, с 14:00 — бывшая ночная (уже дневная), с 20:00 бывшая дневная выходит в ночь.\n"
			if w.shifts: t += w.shifts.render()
			if w.get("transport"): t += w.transport.render()
			if w.get("payroll"): t += w.payroll.render()
			var hmk = w.warehouse.get_node_or_null("Hamster") if w.get("warehouse") else null
			if hmk: t += "\n" + hmk.status() + "\n"
		"tb":
			t = w.safety.render() if w.get("safety") else ""
		"dev":
			t = w.development.render() if w.get("development") else ""
		"comp":
			t = w.components.render() if w.get("components") else ""
		"tires":
			t = w.wear.render_tires() if w.get("wear") else ""
		"docview": return
		"store":
			var ms: MaintenanceService = w.maintenance
			t = "[b][color=#f4b400]Склад ТМЦ и ГСМ · ТО[/color][/b]  (нормативы — из графика ТО пользователя)\n\n[b]Циклы ТО[/b]\n"
			for c in ms.cycles.slice(maxi(0, ms.cycles.size() - 10)):
				var links := []
				for k in c.docs: links.append("[url=doc:%s]%s[/url]" % [c.docs[k], c.docs[k]])
				t += "%s №%s (%02d.12): [color=#8ee0b0]%s[/color] · %s\n" % [c.to_name, c.board, c.day, c.stage, " ".join(links)]
			var th: Array = ms.threatened()
			if not th.is_empty(): t += "\n[color=#ff8a8a][b]Под угрозой срыва (7 дней):[/b][/color]\n" + "\n".join(th) + "\n"
			t += "\n[b]Отходы[/b]\n"
			for cat in ms.waste: var wd: Dictionary = ms.waste[cat]; t += "%s: %s %s / %s\n" % [wd.title, MaintenanceService._fmt(wd.cur), wd.unit, MaintenanceService._fmt(wd.cap)]
			t += "\n[b]Остатки[/b]\n[table=8][cell][b]Кат. №[/b] [/cell][cell][b]Наименование[/b] [/cell][cell][b]Ед.[/b] [/cell][cell][b]Склад[/b] [/cell][cell][b]Резерв[/b] [/cell][cell][b]Доступно[/b] [/cell][cell][b]РМУ[/b] [/cell][cell][b]Списано[/b][/cell]"
			for key in G.inv.items:
				var it: Dictionary = G.inv.items[key]; var h: String = G.inv.home(key)
				t += "[cell]%s [/cell][cell]%s [/cell][cell]%s [/cell][cell]%s [/cell][cell]%s [/cell][cell]%s [/cell][cell]%s [/cell][cell]%s[/cell]" % [it.cat, str(it.name).substr(0, 34), it.unit, MaintenanceService._fmt(G.inv.qty(h, key)), MaintenanceService._fmt(G.inv.reserved.get(key, 0.0)), MaintenanceService._fmt(G.inv.available(key)), MaintenanceService._fmt(G.inv.qty("rmu", key)), MaintenanceService._fmt(G.inv.totals[key].wo)]
			t += "[/table]"
		"down":
			var fs: FaultSystem = w.faults
			t = "[b][color=#f4b400]Простои и неисправности[/color][/b]\n\n"
			var open_c: Array = fs.cases.filter(func(c): return c.status != "Закрыт")
			t += "Сейчас в простое: [b]%d[/b] · всего случаев: %d\n\n" % [open_c.size(), fs.cases.size()]
			for c in fs.cases.slice(maxi(0, fs.cases.size() - 14)):
				var links := []
				for k in c.docs: links.append("[url=doc:%s]%s[/url]" % [c.docs[k], c.docs[k]])
				var dur: float = ((c.get("t1", G.minutes)) - c.t0) / 60.0
				t += "[b]№%s[/b] %s — [color=%s]%s[/color] · простой %.1f ч · %s\n" % [c.unit, c.name, "#8ee0b0" if c.status == "Закрыт" else "#ff8a8a", c.status, dur, " ".join(links)]
			t += "\n[b]Готовность вспомогательного парка[/b] (механик по вспомогательной технике)\n"
			var aux: Array = w.vehicles.filter(func(v): return v is AuxVehicle)
			var bad: int = aux.filter(func(v): return v.fault != null).size()
			t += "Всего: %d · исправны: %d · в ремонте: %d\n" % [aux.size(), aux.size() - bad, bad]
			for v in aux:
				var notes := ""
				if v.has_meta("fs"):
					for id in v.get_meta("fs").w:
						var wd: Dictionary = v.get_meta("fs").w[id]
						if wd.stage >= 0: notes += " · " + str(fs.db[id].stages[wd.stage].symptom)
				t += "%s №%s: %s, %.0f м/ч%s\n" % [v.kind_name, v.number, "[color=#ff8a8a]неисправна[/color]" if v.fault else "[color=#8ee0b0]исправна[/color]", v.engine_hours, notes]
		"docs":
			t = "[b][color=#f4b400]Архив документов[/color][/b] · всего %d\n\n" % G.docs.docs.size()
			var D: Array = G.docs.docs.slice(maxi(0, G.docs.docs.size() - 40)); D.reverse()
			var bad := G.docs.docs.filter(func(x): return not G.docs.is_valid(x))
			if bad.size() > 0: t += "[color=#ff5252]Недействительных (без подписи): %d[/color]\n\n" % bad.size()
			for d in D: t += "[url=doc:%s]%s[/url] · %s · %s%s%s\n" % [d.no, d.no, d.title, d.t, (" · №" + d.unit) if d.unit != "" else "", "" if G.docs.is_valid(d) else "  [color=#ff5252]НЕ ПОДПИСАН[/color] [url=sign:%s]Подписать[/url]" % d.no]
		"log":
			t = "[b][color=#f4b400]Журнал событий[/color][/b]\n\n"
			var L: Array = G.log_entries.slice(maxi(0, G.log_entries.size() - 60)); L.reverse()
			for e in L: t += "%s · [b]%s[/b]: %s\n" % [e.t, e.who, e.text]
	panel_text.text = t

func _on_meta(meta) -> void:
	if str(meta).begins_with("doc:"):
		var no := str(meta).substr(4)
		for d in G.docs.docs:
			if d.no == no:
				tab = "docview"; _paper(true); panel_text.text = "[url=back]← к списку[/url]\n\n" + G.docs.render(d, false)
				# росписи ответственных (у каждого своя) и печать ГРТ на путевых листах
				for s in d.signatures:
					panel_text.add_text("%s %s   " % [s.position + (" (" + s.role + ")" if s.role != "" else ""), s.name])
					panel_text.add_image(Signatures.tex(s.get("full", s.name)), 150, 45)
					panel_text.add_text("   %s\n" % s.t)
				if d.signatures.is_empty(): panel_text.append_text("[url=sign:%s][color=#ffb74d]▶ Потребовать подпись ответственного[/color][/url]\n" % d.no)
				if d.type in Documents.STAMPED:
					if stamp == null: stamp = StampView.new(); add_child(stamp)
					panel_text.add_text("М.П.  "); panel_text.add_image(stamp.get_texture(), 130, 130); panel_text.add_text("\n")
				panel_text.add_text("\n")
				for ph in d.get("photos", []):
					var img := Image.load_from_file(ph)
					if img: panel_text.add_image(ImageTexture.create_from_image(img), 360, 225); panel_text.add_text("  ")
				return
	if str(meta).begins_with("radar:"): SlopeRadar.me.move_to(int(str(meta).substr(6))); _render(); return
	if str(meta).begins_with("drone:"): DroneSurvey.me.start(int(str(meta).get_slice(":", 1))); _render(); return
	if str(meta) == "drain:toggle": PitDrain.me.toggle(); _render(); return
	if str(meta) == "line:toggle": OverlandConveyor.me.line.toggle(); _render(); return
	if str(meta).begins_with("inv:"): G.world.development.buy(str(meta).substr(4)); _render(); return
	if str(meta).begins_with("sign:"):
		for d in G.docs.docs: if d.no == str(meta).substr(5): G.docs.request_sign(d); _on_meta("doc:" + d.no)
		return
	if str(meta) == "back": tab = "docs"; _render(); return
	for v in G.world.vehicles:
		if v.number == str(meta): select(v); G.world.rig.follow = v; G.world.rig.dist = 45.0

func select(v) -> void:
	selected = v; sel_panel.visible = v != null
	if v: _render_sel()

func _render_sel() -> void:
	var v = selected
	if not is_instance_valid(v): select(null); return
	var t := "[b][color=#f4b400]%s №%s[/color][/b]\n%s\n\n" % [v.kind_name, v.number, v.model_name]
	t += "Состояние: %s\n" % _st(v)
	if G.world.get("wear"):
		var ws: String = G.world.wear.summary(v)
		if ws != "": t += ws + "\n"
	if v is WheeledVehicle:
		t += "Скорость: %d км/ч\n" % int(absf(v.speed()) * 3.6)
		if v.capacity > 0.0: t += "Загрузка: %d / %d т · масса %d т\n" % [int(v.load_t), int(v.capacity), int(v.mass / 1000.0)]
		t += "Двигатель: %d об/мин · %d °C\n" % [int(v.rpm), int(v.engine_temp)]
		if v.wait_reason != "" and absf(v.speed()) < 0.2 and not v.route.is_empty(): t += "Ожидание: %s\n" % v.wait_reason
	t += "Топливо: %s %d л\nНаработка: %d м/ч\n\n[b]Техническое состояние[/b]\n" % [_bar(v.fuel / v.fuel_cap), int(v.fuel), int(v.engine_hours)]
	var names := {"engine": "Двигатель", "hydraulics": "Гидравлика", "tires": "Шины", "transmission": "Трансмиссия", "brakes": "Тормоза", "suspension": "Подвеска", "undercarriage": "Ходовая часть", "bucket_teeth": "Зубья ковша", "cutting_edge": "Режущая кромка"}
	for k in v.health: t += "%s: %s %d%%\n" % [names.get(k, k), _bar(v.health[k]), int(v.health[k] * 100)]
	sel_text.text = t

var pause_box: PauseMenu

## Esc: закрыть открытую вкладку или выделение, иначе — меню паузы. В виде от первого лица Esc сначала выходит из него (main.gd)
func _esc() -> bool:
	if start_box != null or G.world.fp != null: return false
	if pause_box != null and is_instance_valid(pause_box): pause_box.close(); pause_box = null
	elif tab != "": _open(tab)
	elif selected != null: select(null)
	else: pause_box = PauseMenu.new(); get_child(0).add_child(pause_box); pause_box.setup(self)
	return true

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed and not ev.echo and ev.keycode == KEY_ESCAPE:
		if _esc(): get_viewport().set_input_as_handled()
		return
	if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT and ev.double_click:
		var cam := get_viewport().get_camera_3d()
		var from := cam.project_ray_origin(ev.position); var to := from + cam.project_ray_normal(ev.position) * 3000.0
		var q := PhysicsRayQueryParameters3D.create(from, to); q.collision_mask = 0xFFFFFFFF
		var hit: Dictionary = G.world.get_world_3d().direct_space_state.intersect_ray(q)
		if hit and (hit.collider is WheeledVehicle or hit.collider is Excavator): select(hit.collider)
