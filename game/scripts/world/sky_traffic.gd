class_name SkyTraffic
extends Node
## Самолёты на эшелоне: случайные пролёты, инверсионный след, огни ночью, далёкий гул. Рисует небо — shaders/contrail.gdshaderinc.
## След появляется, только если на высоте холоднее порога Шмидта — Эпплмана; в сухом воздухе тает за минуту, во влажном держится до четверти часа.
## Размеры и скорости машин — справочные; частота пролётов, влажность и ветер на высоте — ОЦЕНКА.
const N := 6
## размах м, длина м, двигателей, воздушная скорость м/с, высота от…до м, доля
const KIND := {
	"A320": [35.8, 37.6, 2, 230.0, 10000.0, 11900.0, 0.34], "B737": [35.8, 39.5, 2, 231.0, 10100.0, 12200.0, 0.24], "B787": [60.1, 62.8, 2, 250.0, 10700.0, 12800.0, 0.14],
	"B777": [64.8, 73.9, 2, 248.0, 9800.0, 12200.0, 0.14], "B748": [68.4, 76.3, 4, 252.0, 9500.0, 12000.0, 0.09], "IL76": [50.5, 46.6, 4, 210.0, 9000.0, 11000.0, 0.05]}
static var me: SkyTraffic
var ctrl
var all: Array = []                 # {k, p (x, z), h, dir, air, v, life, s, t}
var time := 0.0; var next := 40.0; var rng := RandomNumberGenerator.new()
var _snd: AudioStreamPlayer; var _db := -80.0

static func full(e) -> void: me = SkyTraffic.new(); me.ctrl = e; me.name = "SkyTraffic"; e.add_child(me)
func _ready() -> void:
	rng.randomize()
	for i in 2: if rng.randf() < 0.75: spawn("", rng.randf_range(60.0, 520.0))      # к началу игры небо уже живёт

## Ветер на эшелоне: западный поток средних широт и доля приземного
func aloft() -> Vector2: var W := WeatherFront.me; return Vector2(24.0 + 1.2 * cos(W.ang) * W.v[8], 5.0 + 1.2 * sin(W.ang) * W.v[8])
## Температура на высоте h: 6,5° на километр от средней для месяца у земли, выше тропопаузы не падает
func temp_at(h: float) -> float: var m: int = G.date().month; var t: float = [-10, -8, 2, 12, 19, 25, 27, 25, 18, 9, 0, -7][m]; return maxf(t - 0.0065 * h, -56.0 - 4.0 * cos((m - 6.5) / 12.0 * TAU))

## Новый пролёт. gone — сколько секунд назад он появился на краю неба; near — на каком расстоянии пройдёт от зрителя, м: плюс — справа по курсу, минус — слева, без числа — случайно; course — курс, град
func spawn(kind := "", gone := 0.0, near := 1.0e9, course := -1.0, life_s := -1.0) -> Dictionary:
	if all.size() >= N: return {}
	var k := kind
	if k == "":
		var r := rng.randf(); k = "A320"
		for q: String in KIND: r -= float(KIND[q][6]); if r <= 0.0: k = q; break
	var K: Array = KIND[k]; var c := course
	if c < 0.0: c = (95.0 if rng.randf() < 0.5 else 285.0) + rng.randfn(0.0, 13.0) if rng.randf() < 0.75 else rng.randf() * 360.0      # трассы Европа — Азия, реже — поперёк
	var east := sin(deg_to_rad(c)) >= 0.0; var lv := snappedf(rng.randf_range(K[4], K[5]) / 304.8, 2.0) + (1.0 if east else 0.0)      # эшелоны: на восток — нечётные, на запад — чётные тысячи футов
	var h := lv * 304.8; var dir := Vector2(sin(deg_to_rad(c)), -cos(deg_to_rad(c))); var side := near if near < 1.0e8 else 17000.0 * sqrt(rng.randf()) * (1.0 if rng.randf() < 0.5 else -1.0)
	var cam := get_viewport().get_camera_3d(); var o := Vector2(cam.global_position.x, cam.global_position.z) if cam != null else Vector2.ZERO; var gs := dir * float(K[3]) + aloft()
	var gd := gs.normalized(); var T := temp_at(h); var hum := clampf(rng.randf() * 0.75 + float(WeatherFront.me.v[2]) * 0.45, 0.0, 1.0)      # перистые облака — признак влажного воздуха наверху
	var life := 0.0 if T > -40.0 else lerpf(55.0, 950.0, hum * hum) * clampf((-40.0 - T) / 5.0 + 0.45, 0.0, 1.0)
	if life_s >= 0.0: life = life_s
	var a := {"k": k, "p": o - gd * 105000.0 + Vector2(-gd.y, gd.x) * side + gs * gone, "h": h, "dir": dir, "air": float(K[3]) * gone + 400000.0, "v": float(K[3]), "life": life, "s": rng.randf(), "t": gone}
	all.append(a); return a

func _process(dt: float) -> void:
	if G.fixed_dt > 0.0: dt = G.fixed_dt
	if G.paused: dt = 0.0
	time = fposmod(time + dt, 3600.0); next -= dt
	if next <= 0.0: next = 25.0 - log(maxf(rng.randf(), 0.001)) * 170.0; spawn()
	var cam := get_viewport().get_camera_3d(); var o := cam.global_position if cam != null else Vector3.ZERO; var w := aloft(); var loud := -80.0
	for a: Dictionary in all.duplicate():
		var gs: Vector2 = a.dir * a.v + w; a.p += gs * dt; a.air += a.v * dt; a.t += dt
		var q: Vector2 = a.p - Vector2(o.x, o.z)
		if q.dot(gs) > 0.0 and q.length() > 110000.0 + a.v * a.life * 0.8: all.erase(a); continue
		var r := sqrt(q.length_squared() + pow(a.h - o.y, 2.0)); var e: Vector2 = q - gs * (r / 305.0); r = sqrt(e.length_squared() + a.h * a.h)      # звук идёт оттуда, где самолёт был полминуты назад
		loud = maxf(loud, -27.0 - 34.0 * log(r / 10000.0) / log(10.0) + (4.0 if KIND[a.k][2] == 4 else 0.0))
	_hear(dt, loud); put(ctrl.sky_mat)

func put(m: ShaderMaterial) -> void:
	m.set_shader_parameter("tr_n", all.size()); if all.is_empty(): return
	var P: Array[Vector4] = []; var D: Array[Vector4] = []; var S: Array[Vector4] = []
	for i in N:
		var a: Dictionary = all[mini(i, all.size() - 1)]; var K: Array = KIND[a.k]
		P.append(Vector4(a.p.x, a.p.y, a.h, a.air)); D.append(Vector4(a.dir.x, a.dir.y, a.v, a.life)); S.append(Vector4(K[0], K[1], K[2], a.s))
	m.set_shader_parameter("tr_p", P); m.set_shader_parameter("tr_d", D); m.set_shader_parameter("tr_s", S); m.set_shader_parameter("tr_time", time); m.set_shader_parameter("tr_noise", CloudField.vol)

## Гул с высоты: тихий, низкий, слышен только в спокойную погоду
func _hear(dt: float, db: float) -> void:
	if DisplayServer.get_name() == "headless": return
	if _snd == null: _snd = AudioStreamPlayer.new(); _snd.stream = _noise(); _snd.volume_db = -80.0; add_child(_snd)
	var W := WeatherFront.me; db -= W.now.length() * 0.9 + W.rain * 1.2 + (14.0 if ctrl.get("_roof") != null and float(ctrl._roof) > 0.5 else 0.0); _db = move_toward(_db, db, dt * 6.0) if _db > -70.0 else maxf(db, -69.0)
	if db > -52.0 and not _snd.playing: _snd.play()
	elif db < -58.0 and _snd.playing: _snd.stop()
	if _snd.playing: _snd.volume_db = _db
static func _noise() -> AudioStreamWAV:
	var rate := 11025; var n := rate * 9; var x := rate; var f := PackedFloat32Array(); f.resize(n + x); var a := 0.0; var b := 0.0; var g := 0.0; var r := RandomNumberGenerator.new(); r.seed = 11
	for i in n + x: var w := r.randf() * 2.0 - 1.0; a = lerpf(a, w, 0.055); b = lerpf(b, a, 0.09); g = lerpf(g, r.randf(), 0.0004); f[i] = b * (0.75 + 0.5 * g)
	var d := PackedByteArray(); d.resize(n * 2)
	for i in n: var v := f[i] if i >= x else lerpf(f[i + n], f[i], float(i) / x); d.encode_s16(i * 2, int(clampf(v * 5.0, -1.0, 1.0) * 30000.0))      # конец переходит в начало без щелчка
	var s := AudioStreamWAV.new(); s.format = AudioStreamWAV.FORMAT_16_BITS; s.mix_rate = rate; s.data = d; s.loop_mode = AudioStreamWAV.LOOP_FORWARD; s.loop_end = n; return s
