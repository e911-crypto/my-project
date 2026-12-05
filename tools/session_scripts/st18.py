p='audio/audio_ctrl.gd'; s=open(p).read()
def R(a,b):
    global s
    assert s.count(a)==1, a[:60]; s=s.replace(a,b)
R("## гидравлика экскаватора, ветер. 3D-источники на ближайших к камере машинах, затухание по расстоянию.",
  "## гидравлика экскаватора, двигатели служебных машин и автобусов, ветер и дождь по погоде, сирены и взрыв БВР.\n## 3D-источники на ближайших к камере машинах, затухание по расстоянию.")
R("const MAX_SRC := 6","const MAX_SRC := 8")
R("var s_wind: AudioStreamWAV","var s_wind: AudioStreamWAV\nvar s_car: AudioStreamWAV\nvar s_rain: AudioStreamWAV\nvar rain: AudioStreamPlayer\nvar _hp := 0.0")
R("""	wind = AudioStreamPlayer.new(); wind.stream = s_wind; wind.volume_db = -22.0; add_child(wind)
	if DisplayServer.get_name() != "headless": wind.play()""","""	s_car = _make(1.0, func(t: float) -> float:          # дизель служебной машины/автобуса: выше и тише карьерного
		var f := 50.0
		var pulse := pow(maxf(0.0, sin(TAU * f * t)), 4.0)
		return 0.45 * pulse + 0.25 * sin(TAU * f * 2.0 * t) + 0.12 * (randf() * 2.0 - 1.0) * (0.4 + pulse))
	s_rain = _make(2.0, func(t: float) -> float:          # дождь: высокочастотный шум с редкими каплями
		var n := randf() * 2.0 - 1.0; _hp = n - _hp * 0.6
		return 0.35 * _hp + (0.5 * (randf() * 2.0 - 1.0) if randf() < 0.002 else 0.0))
	wind = AudioStreamPlayer.new(); wind.stream = s_wind; wind.volume_db = -22.0; add_child(wind)
	rain = AudioStreamPlayer.new(); rain.stream = s_rain; rain.volume_db = -60.0; add_child(rain)
	if DisplayServer.get_name() != "headless": wind.play(); rain.play()

## Разовый звук в точке мира (сирена, взрыв); источник удаляется после окончания
func one_shot(pos: Vector3, s: AudioStream, unit := 60.0, db := 0.0) -> void:
	if DisplayServer.get_name() == "headless" or G.world == null: return
	var p := AudioStreamPlayer3D.new(); p.stream = s; p.unit_size = unit; p.max_distance = 4000.0; p.volume_db = db
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	G.world.add_child(p); p.global_position = pos; p.play(); p.finished.connect(p.queue_free)

## Сирена БВР: warn — 1 продолжительный, fire — 2 продолжительных, clear — 3 коротких (как в журнале оповещения)
func siren(pos: Vector3, kind: String) -> void:
	if DisplayServer.get_name() == "headless": return
	var on: Array = {"warn": [[0.0, 4.0]], "fire": [[0.0, 3.0], [4.0, 7.0]], "clear": [[0.0, 0.7], [1.2, 1.9], [2.4, 3.1]]}[kind]
	var total: float = on[-1][1] + 0.3
	var s := _make(total, func(t: float) -> float:
		for seg in on:
			if t >= seg[0] and t < seg[1]:
				var k := minf(1.0, minf(t - seg[0], seg[1] - t) * 8.0)      # мягкое включение/выключение
				var f := 640.0 + 260.0 * sin(TAU * 0.6 * (t - seg[0]))     # вой сирены
				return k * (0.55 * sin(TAU * f * t) + 0.2 * sin(TAU * f * 2.0 * t))
		return 0.0)
	s.loop_mode = AudioStreamWAV.LOOP_DISABLED
	one_shot(pos, s, 90.0, 6.0)

## Массовый взрыв: низкий удар и раскатистый гул, затухающий за ~5 с
func boom(pos: Vector3) -> void:
	if DisplayServer.get_name() == "headless": return
	var lp := [0.0]
	var s := _make(5.5, func(t: float) -> float:
		lp[0] = lerpf(lp[0], randf() * 2.0 - 1.0, 0.03 + 0.1 * exp(-t * 4.0))
		var env_ := exp(-t * 0.9) * (1.0 - exp(-t * 60.0))
		return clampf(env_ * (lp[0] * 5.0 + 0.6 * sin(TAU * 38.0 * t) * exp(-t * 2.5)), -1.0, 1.0))
	s.loop_mode = AudioStreamWAV.LOOP_DISABLED
	one_shot(pos, s, 260.0, 10.0)""")
R("near: Array = G.world.vehicles.filter(func(v): return is_instance_valid(v) and (v is HaulTruck or v is Excavator))",
  "near: Array = G.world.vehicles.filter(func(v): return is_instance_valid(v) and (v is HaulTruck or v is Excavator or v is AuxVehicle))")
R("""			if v is HaulTruck: src[v] = {""","""			if v is AuxVehicle: src[v] = {"eng": _player(v, s_car, 12.0, -2.0)}
			elif v is HaulTruck: src[v] = {""")
R("""		if v is HaulTruck:
			var on: bool""","""		if v is AuxVehicle:
			var sp := absf(float(v.speed()))
			s.eng.stream_paused = sp < 0.05                      # стоит — двигатель заглушен
			s.eng.pitch_scale = clampf(0.75 + sp / 14.0, 0.75, 1.9)
		elif v is HaulTruck:
			var on: bool""")
R("""		wind.volume_db = lerpf(-30.0, -10.0, clampf(ws / 15.0, 0.0, 1.0))""","""		wind.volume_db = lerpf(-30.0, -8.0, clampf(ws / 15.0, 0.0, 1.0))
		rain.volume_db = lerpf(rain.volume_db, -14.0 if G.world.env_ctrl.weather == "rain" else -60.0, minf(1.0, dt * 0.5))""")
open(p,'w').write(s)

p='world/environment_ctrl.gd'; s=open(p).read()
a="	weather = w; weather_timer = 600.0 + randf() * 1800.0"
assert a in s
s=s.replace(a,a+'''
	# сила ветра по погоде (м/с): от неё громкость ветра
	wind = Vector3(0.94, 0, 0.34) * float({"clear": 2.5, "cloudy": 4.0, "rain": 5.0, "snow": 6.0, "blizzard": 15.0, "fog": 1.0}[w])''')
open(p,'w').write(s)

p='sim/blasting.gd'; s=open(p).read()
R("""		while not (G.hour_f() >= 11.9 and G.hour_f() < 12.6): await _wait_min(5.0)""",
"""		var noted := false
		while true:   # окно взрыва; в туман и метель взрыв запрещён — не видно оцепления и разлёта (переносится на следующий день)
			var win := G.hour_f() >= 11.9 and G.hour_f() < 12.6
			var wth: String = G.world.env_ctrl.weather if G.world.env_ctrl else "clear"
			if win and not (wth in ["fog", "blizzard"]): break
			if win and not noted:
				G.add_log("Горный мастер", "Массовый взрыв на %s перенесён: %s, видимость недостаточна для оцепления и наблюдения за разлётом. Повтор — в следующий обеденный перерыв." % [F.name, str(EnvironmentCtrl.WEATHER_NAMES[wth]).to_lower()], "warn")
				noted = true
			if not win: noted = false
			await _wait_min(5.0)""")
R("""	_show_sign(center, "⚠ ПРЕДУПРЕДИТЕЛЬНЫЙ СИГНАЛ")""","""	_show_sign(center, "⚠ ПРЕДУПРЕДИТЕЛЬНЫЙ СИГНАЛ"); G.world.audio.siren(center, "warn")""")
R("""	_show_sign(center, "⚠ БОЕВОЙ СИГНАЛ — ВЗРЫВ")""","""	_show_sign(center, "⚠ БОЕВОЙ СИГНАЛ — ВЗРЫВ"); G.world.audio.siren(center, "fire")""")
R("""	_show_sign(center, "ОТБОЙ")""","""	_show_sign(center, "ОТБОЙ"); G.world.audio.siren(center, "clear")""")
R("""	_shockwave(c)
""","""	_shockwave(c); G.world.audio.boom(c)
""")
open(p,'w').write(s)
print("OK")
