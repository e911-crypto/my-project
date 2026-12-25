extends Node3D
## Проверка жизни кошек без остального мира: сутки по 6 минут на час. Печатает занятия, расстояния, заходы в стену, кормёжку.
var args := {}; var env_ctrl = null; var terrain; var fx = null; var hud = null; var vehicles: Array = []; var warehouse = null
func ground_at(_x: float, _z: float) -> float: return 0.0
func _ready() -> void:
	terrain = load("res://scripts/dev/air_ground.gd").new(); add_child(terrain); G.world = self; var L := CatLife.new(); add_child(L); L.setup(); L.hold = true
	var use := {}; var wall := 0; var near := 9.0; var vmax := 0.0; var jump := 0.0; var prev: Array = []; var t := 0.0; var dt := 0.05; var fed := 0; var bad := 0
	for c in L.cats: use[c.n] = {}; prev.append(c.b.position)
	var t0 := Time.get_ticks_msec(); var h0: int = G.start_hour; var ate := {}
	while t < 6.0 * 360.0 and Time.get_ticks_msec() - t0 < 50000:
		t += dt; G.start_hour = 7 + int(t / 360.0); G.minutes = fmod(t / 6.0, 60.0)
		var h := 7.0 + t / 360.0
		if absf(h - 8.35) < dt / 360.0: L.food = [1.0, 0.9, 0.8]; L._food_up(); fed += 1; for c in L.cats: L._choose(c)
		if absf(h - 10.0) < dt / 360.0: for c in L.cats: L._scare(c, L._p2(c) + Vector2(0, 3), 1.0)
		for c in L.cats:
			L._step(c, dt); use[c.n][c.do] = use[c.n].get(c.do, 0.0) + dt; var p := L._p2(c); var i: int = c.i
			if CatLife.WALL.grow(-0.05).has_point(p): wall += 1
			if not CatLife.ROAM.grow(6.0).has_point(p): bad += 1
			var d: float = (c.b.position - prev[i]).length(); if c.do != "leap": jump = maxf(jump, d / dt)
			prev[i] = c.b.position; vmax = maxf(vmax, c.v)
			for o in L.cats: if o.i > i: near = minf(near, p.distance_to(L._p2(o)))
	print("ВРЕМЯ с ", snappedf(t, 1.0), " счёт мс ", Time.get_ticks_msec() - t0, " в стене ", wall, " далеко ", bad, " ближайшие м ", snappedf(near, 0.01), " скорость до ", snappedf(vmax, 0.1), " сдвиг до м/с ", snappedf(jump, 0.1), " кормёжек ", fed, " еда ", L.food)
	for n in use: var s := ""; for k in use[n]: s += "%s %d%%  " % [k, roundi(100.0 * use[n][k] / t)]; print(n, ": ", s)
	OS.kill(OS.get_process_id())
