class_name AudioCtrl
extends Node
## П.91 — звук: процедурный синтез (готовых файлов нет). Дизель самосвала (высота от оборотов), сигнал заднего хода,
## гидравлика экскаватора, двигатели служебных машин и автобусов, ветер и дождь по погоде, сирены и взрыв БВР.
## 3D-источники на ближайших к камере машинах, затухание по расстоянию.

const RATE := 22050
const MAX_SRC := 8
var s_diesel: AudioStreamWAV
var s_beep: AudioStreamWAV
var s_hyd: AudioStreamWAV
var s_wind: AudioStreamWAV
var s_car: AudioStreamWAV
var s_rain: AudioStreamWAV
var rain: AudioStreamPlayer
var _hp := 0.0
var src := {}      # машина → {eng, beep}
var wind: AudioStreamPlayer
var _t := 0.0
var _lp := 0.0

func _ready() -> void:
	s_diesel = _make(1.0, func(t: float) -> float:
		var f := 32.0
		var pulse := pow(maxf(0.0, sin(TAU * f * t)), 6.0)         # такты цилиндров
		return 0.55 * pulse + 0.25 * sin(TAU * f * 2.0 * t) + 0.12 * sin(TAU * f * 3.0 * t) + 0.18 * (randf() * 2.0 - 1.0) * (0.4 + pulse))
	s_beep = _make(1.0, func(t: float) -> float: return 0.6 * sin(TAU * 1100.0 * t) if fmod(t, 1.0) < 0.45 else 0.0)
	s_hyd = _make(1.0, func(t: float) -> float: return 0.35 * sin(TAU * 410.0 * t + 0.6 * sin(TAU * 7.0 * t)) + 0.15 * (randf() * 2.0 - 1.0))
	s_wind = _make(2.0, func(t: float) -> float:
		_lp = lerpf(_lp, randf() * 2.0 - 1.0, 0.04)   # низкочастотный шум (член класса — состояние фильтра между вызовами)
		return _lp * 6.0 * (0.6 + 0.4 * sin(TAU * 0.5 * t)))
	s_car = _make(1.0, func(t: float) -> float:          # дизель служебной машины/автобуса: выше и тише карьерного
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
	one_shot(pos, s, 260.0, 10.0)

## Синтез зацикленного звука: f(t) → [-1..1], 16 бит, моно
func _make(sec: float, f: Callable) -> AudioStreamWAV:
	var n := int(RATE * sec)
	var data := PackedByteArray(); data.resize(n * 2)
	for i in n:
		var v := int(clampf(f.call(float(i) / RATE), -1.0, 1.0) * 32000.0)
		data.encode_s16(i * 2, v)
	var w := AudioStreamWAV.new(); w.format = AudioStreamWAV.FORMAT_16_BITS; w.mix_rate = RATE; w.stereo = false; w.data = data
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD; w.loop_begin = 0; w.loop_end = n
	return w

func _player(parent: Node3D, s: AudioStream, unit := 18.0, db := 0.0) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new(); p.stream = s; p.unit_size = unit; p.max_distance = 600.0; p.volume_db = db
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE; parent.add_child(p); p.play(); return p

func _process(dt: float) -> void:
	if DisplayServer.get_name() == "headless" or G.world == null or G.world.get("vehicles") == null: return
	_t -= dt
	if _t <= 0.0:
		_t = 0.5
		var cam := get_viewport().get_camera_3d()
		if cam == null: return
		var near: Array = G.world.vehicles.filter(func(v): return is_instance_valid(v) and (v is HaulTruck or v is Excavator or v is AuxVehicle))
		near.sort_custom(func(a, b): return a.global_position.distance_squared_to(cam.global_position) < b.global_position.distance_squared_to(cam.global_position))
		near = near.slice(0, MAX_SRC)
		for v in src.keys():
			if not is_instance_valid(v) or not (v in near):
				for k in src[v]: if is_instance_valid(src[v][k]): src[v][k].queue_free()
				src.erase(v)
		for v in near:
			if src.has(v): continue
			if v is AuxVehicle: src[v] = {"eng": _player(v, s_car, 12.0, -2.0)}
			elif v is HaulTruck: src[v] = {"eng": _player(v, s_diesel, 22.0, 2.0), "beep": _player(v, s_beep, 10.0, -6.0)}
			else: src[v] = {"eng": _player(v, s_diesel, 22.0, 4.0), "hyd": _player(v, s_hyd, 14.0, -4.0)}
	for v in src:
		var s: Dictionary = src[v]
		if v is AuxVehicle:
			var sp := absf(float(v.speed()))
			s.eng.stream_paused = sp < 0.05                      # стоит — двигатель заглушен
			s.eng.pitch_scale = clampf(0.75 + sp / 14.0, 0.75, 1.9)
		elif v is HaulTruck:
			var on: bool = v.engine_on
			s.eng.stream_paused = not on
			s.eng.pitch_scale = clampf(v.rpm / 900.0, 0.5, 2.4)
			s.eng.volume_db = lerpf(-6.0, 4.0, clampf((v.rpm - 650.0) / 1300.0, 0.0, 1.0))
			s.beep.stream_paused = not (v.reverse and absf(v.speed()) > 0.05)
		else:
			s.eng.pitch_scale = 1.15 if v.working else 0.8
			s.hyd.stream_paused = not v.working
	if G.world.get("env_ctrl") and G.world.env_ctrl.get("wind") != null:
		var wv = G.world.env_ctrl.wind; var ws: float = (wv.length() if (wv is Vector3 or wv is Vector2) else float(wv))
		wind.volume_db = lerpf(-30.0, -8.0, clampf(ws / 15.0, 0.0, 1.0))
		rain.volume_db = lerpf(rain.volume_db, -14.0 if G.world.env_ctrl.weather == "rain" else -60.0, minf(1.0, dt * 0.5))
