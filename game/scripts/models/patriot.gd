class_name Patriot
extends Pickup
## УАЗ Пикап 23632, чёрный, машина горного мастера. Кузов, салон и ходовая — свои сетки (tools/town/pickup/uaz_*.py) по снимкам и заводским размерам:
## docs/measure/uaz_pickup.md. Здесь — материалы, двери и руль на осях, живые приборы и экраны, знаки, место водителя. Оси: x — влево, y — вверх, z — вперёд.
const ART := "res://assets/models/patriotn/"
const WR := 0.3745
const ZF := 1.380
const ZR := -1.620
const TR := 0.800                    # полуколея
const HUB := Vector3(0.385, 1.165, 0.318)
const TILT := 25.0                   # наклон колонки, градусов
const CLU := Vector3(0.385, 1.262, 0.516)      # щиток приборов (uaz_in.py: GC) и его наклон
const CTL := 14.0
const EYE := Vector3(0.385, 1.545, -0.235)
const FLR := 0.665
const PIV := {"door_fl": Vector3(0.905, 0.945, 0.850), "door_fr": Vector3(-0.905, 0.945, 0.850), "door_rl": Vector3(0.905, 0.950, -0.075), "door_rr": Vector3(-0.905, 0.950, -0.075), "hood": Vector3(0, 1.400, 0.860), "tailgate": Vector3(0, 0.660, -2.690)}
const CAB := ["seat_l", "seat_r", "seat_rear", "dash", "cluster", "stack", "floor", "console", "column", "head", "pillars", "belts", "roofbits"]

static func build(a: AuxVehicle) -> void:
	var m: Patriot = Patriot.new()
	m.v = a
	m.art = ART
	m.pre = "patriot"
	m._mats()
	m.B = m._node("body", a, Transform3D.IDENTITY)
	m._fixed(["shell_l", "shell", "cab_rear", "bumper", "front_trim", "fog_l", "fog_r", "grille", "head_l", "head_r", "glass_f", "cowl", "bed", "bed_l", "bed_r", "tail_l", "tail_r", "rbump_l", "rbump_r", "rear_bar", "steps", "chassis"])
	m._inner(["shell_l", "shell", "cab_rear", "hood"])
	m._cab(CAB)
	m._hinged(PIV)
	m._steer(HUB, TILT)
	m._dash()
	m._signs()
	WhipFlag.fit(a, m.B, Vector3(0.795, 1.315, -1.460))
	CabinThings.fit(a, m.B, {"radio": [Vector3(-0.10, 1.3300, 0.660), -9.0, -3.5], "journal": [Vector3(-0.45, 1.3355, 0.735), 171.0, -3.5]})
	MirrorCharm.fit(m.B, "beads", Vector3(0.0, 1.7476, 0.345))
	m._wheels(ZF, ZR, TR, WR)
	a.seat_data = {"bus": false, "hip": Vector3(0.385, 0.985, -0.215), "wheel": HUB, "wheel_up": Vector3(0, cos(deg_to_rad(TILT)), sin(deg_to_rad(TILT))), "wheel_r": 0.187, "floor": FLR, "pedal_z": 0.66}
	CabinLight.fit(m.B, AABB(Vector3(-0.86, 0.75, -1.16), Vector3(1.72, 1.05, 1.90)), 3, 0.9)
	m._eye(EYE)

func _mats() -> void:
	mats(Color(0.150, 0.190, 0.162), Color(0.034, 0.035, 0.038))      # тёмно-зелёный металлик
	M["body"] = coat(Color(0.150, 0.190, 0.162), 0.45)
	M["chrome"] = CarLook.metal(Color(0.80, 0.81, 0.82), 0.06, 0.10)      # хром отражает своим лучом то, что рядом: корпус зеркала больше не белый от неба (кадр 173)
	var Q: Dictionary = {
		"trim": _tex(Color(0.054, 0.055, 0.058), 0.62, 0.10, "leat_n", "", 0.5), "bliner": plain(Color(0.040, 0.041, 0.043), 0.74, 0.0, 0.4), "seal": plain(Color(0.020, 0.020, 0.021), 0.70, 0.0, 0.3), "frit": plain(Color(0.010, 0.010, 0.011), 0.22),
		"tyre": M["rubber"], "rim": plain(Color(0.33, 0.34, 0.35), 0.34, 0.65), "refl": plain(Color(0.86, 0.87, 0.88), 0.09, 1.0), "chassis": plain(Color(0.040, 0.040, 0.042), 0.66, 0.30), "lamp_in": plain(Color(0.055, 0.056, 0.060), 0.36), "clear": plain(Color(0.78, 0.79, 0.78), 0.12),
		"red": plain(Color(0.42, 0.018, 0.014), 0.14), "amber": plain(Color(0.80, 0.27, 0.02), 0.16), "led": plain(Color(0.86, 0.88, 0.90), 0.18), "glass_bulb": plain(Color(0.80, 0.81, 0.80), 0.06), "plate_f": plain(Color(0.80, 0.81, 0.80), 0.40), "plate_r": plain(Color(0.80, 0.81, 0.80), 0.40),
		"dash": _tex(Color(0.056, 0.057, 0.060), 0.62, 0.075, "leat_n", "", 1.0), "trimd": _tex(Color(0.044, 0.045, 0.048), 0.56, 0.060, "leat_n", "", 0.6), "trimg": plain(Color(0.21, 0.215, 0.22), 0.44, 0.1), "silver": plain(Color(0.45, 0.46, 0.475), 0.34, 0.55), "silverd": plain(Color(0.33, 0.335, 0.35), 0.40, 0.5),
		"stackd": plain(Color(0.066, 0.068, 0.073), 0.50, 0.2), "btn": plain(Color(0.020, 0.020, 0.022), 0.42), "icon": plain(Color(0.78, 0.80, 0.78), 0.5), "redt": plain(Color(0.62, 0.03, 0.02), 0.4), "green": plain(Color(0.05, 0.52, 0.12), 0.4), "lcd": plain(Color(0.010, 0.011, 0.014), 0.10),
		"dial": plain(Color(0.012, 0.012, 0.013), 0.5), "grille": plain(Color(0.028, 0.028, 0.030), 0.62), "perf": plain(Color(0.040, 0.041, 0.043), 0.55), "carpet": _tex(Color(0.044, 0.044, 0.046), 0.96, 0.016, "cloth_n", "", 1.4), "mat": plain(Color(0.026, 0.026, 0.027), 0.68, 0.0, 0.45),
		"leather": _tex(Color(0.030, 0.030, 0.032), 0.42, 0.090, "leat_n", "", 1.0), "leather2": _tex(Color(0.034, 0.034, 0.037), 0.46, 0.090, "leat_n", "", 0.9), "grip": _tex(Color(0.036, 0.037, 0.040), 0.54, 0.050, "leat_n", "", 0.5), "seatc": _tex(Color(1.0, 1.0, 1.0), 0.92, 0.072, "seat_n", "seat_a", 1.0),
		"seats": _tex(Color(0.040, 0.041, 0.044), 0.90, 0.022, "cloth_n", "", 1.0), "seatb": plain(Color(0.036, 0.036, 0.039), 0.70), "stitch": plain(Color(0.40, 0.405, 0.41), 0.80, 0.0, 0.3), "stitchd": plain(Color(0.10, 0.10, 0.11), 0.70), "headl": _tex(Color(0.52, 0.52, 0.50), 0.95, 0.030, "cloth_n", "", 0.6),
		"pillar": _tex(Color(0.23, 0.23, 0.225), 0.66, 0.075, "leat_n", "", 0.6), "strap": _tex(Color(0.022, 0.022, 0.024), 0.72, 0.012, "cloth_n", "", 1.2), "label": plain(Color(0.84, 0.78, 0.34), 0.45), "lampw": plain(Color(0.80, 0.81, 0.79), 0.28), "discm": plain(Color(0.36, 0.35, 0.34), 0.36, 0.85),
		"alum": plain(Color(0.44, 0.45, 0.46), 0.42, 0.7), "exhaust": plain(Color(0.17, 0.13, 0.10), 0.78, 0.45), "tankp": plain(Color(0.030, 0.030, 0.031), 0.56)}
	for q: String in Q:
		M[q] = Q[q]
	CabSkin.all(M, {"dash": "soft", "trimd": "hard", "trim": "hard", "trimg": "satin", "stackd": "satin", "btn": "satin", "mat": "rubber", "leather": "hide", "leather2": "hide", "grip": "hide", "seatb": "hard", "pillar": "hard", "headl": "felt", "carpet": "felt", "grille": "satin", "perf": "perf", "seats": "weave"})
	M["liner"] = M["bliner"]      # пластиковый вкладыш кузова
	M["lens"] = M["lensglass"]

# ---------- приборы ----------
## Тахометр с указателем температуры, спидометр с указателем топлива, бортовой компьютер между ними, экран магнитолы
func _dash() -> void:
	var X: Transform3D = _fr(CLU, CTL)
	_face(X, Vector2(-0.098, 0.004), 0.1216, "d_rpm.png", "rpm", "temp", Vector2(0.054, 0.0185), 0.0356)
	_face(X, Vector2(0.098, 0.004), 0.1216, "d_speed.png", "speed", "fuel", Vector2(0.054, 0.0185), 0.0356)
	display(X * Transform3D(Basis.IDENTITY, Vector3(0, 0.012, -0.0113)), 0.056, 0.054, "trip")
	display(_fr(Vector3(0, 1.1429, 0.4417), 8.46), 0.155, 0.089, "media")
	_dials_done()

func _signs() -> void:
	B.add_child(decal(ART + "gos.png", Vector3(0, 0.7100, 2.2322), Vector3.RIGHT, Vector3.UP, 0.52))
	(v.parts["tailgate"] as Node3D).add_child(decal(ART + "gos.png", Vector3(-0.030, 0.9330, -2.7507) - (PIV["tailgate"] as Vector3), Vector3.LEFT, Vector3.UP, 0.52))
	for sd: float in [1.0, -1.0]:      # знак «Горно-рудные технологии» на передних дверях
		var nm: String = "door_fl" if sd > 0.0 else "door_fr"
		grt(v.parts[nm], Vector3(sd * 0.9345, 0.945, 0.335) - (PIV[nm] as Vector3), Vector3(0, 0, -sd), 0.42)
