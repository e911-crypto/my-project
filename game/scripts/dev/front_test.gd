class_name FrontTest
extends RefCounted
## Проверка погоды (--fronttest): 5 ч с фронтом — ясно → дождь → гроза → ясно; порывы ветра; тень облаков; снег зимой.
static func run(m) -> void:
	var F := WeatherFront.me; var e = m.env_ctrl; var tree: SceneTree = m.get_tree(); m.get_viewport().disable_3d = true; e.set_weather("clear", true); e.weather_timer = 1.0e9
	var s := Vector3(0.5, 0.75, 0.43).normalized(); var t := 0.0
	for q in [["rain", 90], ["storm", 60], ["clear", 150]]:
		F.aim(q[0]); var mx := 0.0; var mn := 1.0; var fl := 0; var was := false
		for i in int(q[1]) * 12: F.step(5.0 if i % 3 else 1.0, 5.0, s); mx = maxf(mx, F.now.length()); mn = minf(mn, F.sunlight); if F.flash > 0.2 and not was: fl += 1
		for i in 1: pass
		t += q[1]; print("ПОГОДА %3d мин, цель %s: видно «%s» %s | кучевые %.2f пелена %.2f | дождь %.1f мм/ч | ветер %.1f, порыв до %.1f м/с, направление %.0f° | солнце от %.2f до сейчас %.2f | вспышек %d" % [t, q[0], F.observed(), F.title(), F.cov, F.st, F.rain, F.v[8], mx, rad_to_deg(F.ang), mn, F.sunlight, fl])
	var sh := 0.0; var n := 0; for i in 60: for j in 60: sh += 1.0 if CloudField.shade(Vector3(i * 311.0, 0, j * 317.0), s, F.off, F.cov, F.v[3], F.v[4]) < 0.5 else 0.0; n += 1
	print("ПОГОДА ясно: в тени облаков %.0f %% земли; дымка %.1f·10⁻⁵, туман %.4f" % [sh * 100.0 / n, F.haze * 1.0e5, F.fog])
	var t0 := Time.get_ticks_usec(); for i in 200: F.light(e.sky_mat, e.sun, s, 0.016)
	print("ПОГОДА свет неба: %.3f мс на кадр, солнце %.2f %s, рассеянный %s" % [(Time.get_ticks_usec() - t0) / 200000.0, e.sun.light_energy, e.sun.light_color, F._df.snappedf(0.001)])
	for w in ["clear", "overcast", "storm"]:
		e.set_weather(w, true); for k in 90: await tree.process_frame
		print("ПОГОДА экспозиция: %s, освещённость %.2f → %.2f" % [w, F.lum, e.env.tonemap_exposure])
	tree.quit()
