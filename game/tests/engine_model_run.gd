extends SceneTree
## Пробный запуск расчётной модели ДВС: godot --headless --path game -s tests/engine_model_run.gd [-- сценарий]
var E

func _row(tag: String) -> void:
	var o: Dictionary = E.out
	print("%-22s t=%6.1f n=%6.0f M=%6.0f P=%6.0f q=%5.0f rail=%5.0f boost=%4.0f/%4.0f egt=%4.0f/%4.0f oilP=%.2f oilT=%4.0f cool=%4.0f bsfc=%4.0f h05=%5.0f λ=%.2f %s" % [tag, E.sim_time, o["rpm"], o["torque_nm"], o["power_kw"],
		o["fuel_mg"], o["rail_mpa"], o["boost_kpa"][0], o["boost_kpa"][1], o["egt_c"][0], o["egt_c"][1], o["oil_press_mpa"], o["oil_temp_c"], o["coolant_temp_c"], o["bsfc_g_kwh"],
		o["vib_half_order_nm"], o["cyl_lambda"][0], o["status"]])

func run(sec: float, dyno_rpm: float = 0.0) -> void:
	var t := 0.0
	var li: float = E.load_torque
	while t < sec:
		if dyno_rpm > 0.0:      # нагрузочный стенд держит обороты
			li = clampf(li + (E.rpm() - dyno_rpm) * 0.9, 0.0, 9000.0)
			E.load_torque = li + (E.rpm() - dyno_rpm) * 25.0
			E.load_torque = clampf(E.load_torque, 0.0, 9000.0)
		E.step(0.02)
		t += 0.02

func _init() -> void:
	E = load("res://scripts/sim/engine_model.gd").new()
	var t0 := Time.get_ticks_msec()
	E.key_on = true; E.starter_on = true
	run(3.0); _row("пуск 3 с")
	E.starter_on = false
	run(10.0); _row("холостой ход")
	print("  симуляция 13 с заняла ", Time.get_ticks_msec() - t0, " мс")
	E.throttle = 1.0
	run(8.0, 1900.0); _row("полная, 1900")
	run(15.0, 1900.0); _row("полная, 1900 (+15 с)")
	run(15.0, 1350.0); _row("полная, 1350")
	print("  imep ", E.out["cyl_imep_bar"].map(func(v): return snappedf(v, 0.1)))
	print("  pmax ", E.out["cyl_pmax_bar"].map(func(v): return snappedf(v, 1.0)))
	print("  всего ", Time.get_ticks_msec() - t0, " мс; коды: ", E.codes.map(func(c): return c["code"]))
	quit()
