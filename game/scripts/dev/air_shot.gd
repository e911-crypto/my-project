class_name AirShot
extends RefCounted
## Съёмка: самолёты и птицы в заданном месте. Список через «+»: plane,вид,секунд с появления,проход мимо м,курс[,жизнь следа] | birds,вид,число,x,z,курс рад,высота[,секунд полёта]
static func put(spec: String) -> void:
	for s: String in spec.split("+", false):
		var q := s.split(",")
		if q[0] == "clear": WeatherFront.me.rain_fix = -1.0; SkyTraffic.me.all.clear(); SkyTraffic.me.next = 1e9; Birds.me.groups.clear(); Birds.me.next = 1e9
		elif q[0] == "plane": SkyTraffic.me.spawn(q[1], float(q[2]), float(q[3]), float(q[4]), float(q[5]) if q.size() > 5 else -1.0)
		elif q[0] == "ham":      # ham,поза — Свинёнок замер в позе
			var h = G.world.warehouse.get_node("Hamster"); h.debug_pose(q[1]); h.rig._bl = 9.0; h.rig._eart = 9.0
			for i in 80: h._process(1.0 / 40.0); h.rig.step(1.0 / 40.0)
			h.set_process(false); h.rig.frozen = true
		elif q[0] == "cat": CatLife.me.pose(q[1], q[2], float(q[3]), float(q[4]), deg_to_rad(float(q[5])))      # cat,имя,поза,x,z,курс°
		elif q[0] == "rain": WeatherFront.me.rain_fix = float(q[1])      # rain,мм/ч — сила дождя над камерой
		elif q[0] == "bolt": var W := WeatherFront.me; W.bolt(q[1], deg_to_rad(float(q[2])), float(q[3]), int(q[4]) if q.size() > 4 else 7); W.hold = float(q[5]) if q.size() > 5 else 1.0; W.core = deg_to_rad(float(q[6]) if q.size() > 6 else float(q[2])); if q[1] != "cloud": Lightning.put(W.hold)      # bolt,ground|crawl|cloud,азимут°,м[,зерно[,яркость]]
		elif q[0] == "birds":
			var p := Vector3(float(q[3]), 0.0, float(q[4])); var h := float(q[6])
			if h >= 1000.0: h -= 1000.0 + Birds.me._gy(p)      # высота от 1000 — это отметка над уровнем моря, а не над землёй
			Birds.me.stage(q[1], int(q[2]), p, float(q[5]), h, float(q[7]) if q.size() > 7 else 12.0)
	SkyTraffic.me.put(SkyTraffic.me.ctrl.sky_mat)
