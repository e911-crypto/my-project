class_name AudioCtrl
extends Node
## П.91 — звук: процедурный синтез (готовых файлов нет). Дизель самосвала (высота от оборотов), сигнал заднего хода,
## гидравлика экскаватора, ветер. 3D-источники на ближайших к камере машинах, затухание по расстоянию.

const RATE := 22050
const MAX_SRC := 6
var s_diesel: AudioStreamWAV
var s_beep: AudioStreamWAV
var s_hyd: AudioStreamWAV
var s_wind: AudioStreamWAV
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
	wind = AudioStreamPlayer.new(); wind.stream = s_wind; wind.volume_db = -22.0; add_child(wind)
	if DisplayServer.get_name() != "headless": wind.play()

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
		var near: Array = G.world.vehicles.filter(func(v): return is_instance_valid(v) and (v is HaulTruck or v is Excavator))
		near.sort_custom(func(a, b): return a.global_position.distance_squared_to(cam.global_position) < b.global_position.distance_squared_to(cam.global_position))
		near = near.slice(0, MAX_SRC)
		for v in src.keys():
			if not is_instance_valid(v) or not (v in near):
				for k in src[v]: if is_instance_valid(src[v][k]): src[v][k].queue_free()
				src.erase(v)
		for v in near:
			if src.has(v): continue
			if v is HaulTruck: src[v] = {"eng": _player(v, s_diesel, 22.0, 2.0), "beep": _player(v, s_beep, 10.0, -6.0)}
			else: src[v] = {"eng": _player(v, s_diesel, 22.0, 4.0), "hyd": _player(v, s_hyd, 14.0, -4.0)}
	for v in src:
		var s: Dictionary = src[v]
		if v is HaulTruck:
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
		wind.volume_db = lerpf(-30.0, -10.0, clampf(ws / 15.0, 0.0, 1.0))
