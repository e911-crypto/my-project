extends RefCounted
## Проба экспозиции на сервере кадров: expo.gd <множитель>; 0 — вернуть обычную
static func run(m: Node, a: PackedStringArray) -> void:
	var e: Node = m.env_ctrl
	var k: float = float(a[0]) if a.size() > 0 else 1.0
	print("ЭКСПОЗИЦИЯ сейчас ", e._ex, " удержание ", e.tone_hold, " ночь ", NightLight.pre_sky, " солнце ", e.sun.light_energy, " фон ", e.env.ambient_light_energy, " гроза ", WeatherFront.me.v[11])
	e.tone_hold = k > 0.0
	if k > 0.0:
		e.env.tonemap_exposure = e._ex * k
