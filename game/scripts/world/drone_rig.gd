class_name DroneRig
extends CrusherPlant
## Коптер маркшейдера и его стартовая площадка: складной коврик, кейс, базовая станция GNSS на штативе. Размеры — ОЦЕНКА по классу «промышленный квадрокоптер».
var body: Node3D
var _disc: Array[MeshInstance3D] = []
var _blade: Array[MeshInstance3D] = []
var _gim: Node3D
var _eye: StandardMaterial3D
var home := Vector3.ZERO
var _r := 0.0

static func make(p: Node, t: Terrain, at: Vector2) -> DroneRig:
	var c := DroneRig.new()
	c.name = "DroneRig"; p.add_child(c); c.T = t; c.home = Vector3(at.x, t.height_at(at.x, at.y), at.y)
	if DisplayServer.get_name() == "headless": return c
	c._mats()
	c.M["org"] = c._paint(Color(0.85, 0.28, 0.03), 2); c.M["body"] = c._paint(Color(0.10, 0.105, 0.11), 2); c.M["shell"] = c._paint(Color(0.55, 0.56, 0.57), 2)
	c._pad(); c._copter(); return c

func _pad() -> void:
	var g := func(x: float, z: float) -> float: return T.height_at(home.x + x, home.z + z)
	F = Transform3D(Basis.IDENTITY, home)
	k.cyl(M["org"], 0.75, 0.75, 0.012, home + Vector3(0, 0.03, 0), Vector3.ZERO, 48)
	k.cyl(M["body"], 0.60, 0.60, 0.014, home + Vector3(0, 0.032, 0), Vector3.ZERO, 48)
	k.cyl(M["org"], 0.54, 0.54, 0.016, home + Vector3(0, 0.034, 0), Vector3.ZERO, 48)
	for x: float in [-0.14, 0.14]: bx("white", Vector3(0.06, 0.004, 0.42), Vector3(x, 0.043, 0))
	bx("white", Vector3(0.28, 0.004, 0.06), Vector3(0, 0.043, 0))
	# кейс с откинутой крышкой, запасные батареи
	var y: float = g.call(1.6, 0.5) - home.y
	bx("body", Vector3(0.62, 0.24, 0.46), Vector3(1.6, y + 0.13, 0.5)); bx("body", Vector3(0.62, 0.46, 0.07), Vector3(1.6, y + 0.46, 0.25), Vector3(-0.25, 0, 0)); bx("shell", Vector3(0.56, 0.03, 0.40), Vector3(1.6, y + 0.255, 0.5))
	for q in 3: bx("body", Vector3(0.10, 0.07, 0.17), Vector3(1.42 + q * 0.17, y + 0.30, 0.5))
	# база GNSS: штатив, приёмник, кабель питания
	var c := Vector3(-1.9, 0.0, 0.9); c.y = g.call(c.x, c.z) - home.y; var top := c + Vector3(0, 1.45, 0)
	for q in 3:
		var a := TAU * q / 3.0 + 0.4; var f := c + Vector3(cos(a) * 0.55, 0, sin(a) * 0.55); f.y = g.call(f.x, f.z) - home.y - 0.04
		tb("yellow", [top + Vector3(cos(a) * 0.06, -0.03, sin(a) * 0.06), top.lerp(f, 0.55)], 0.021, 10); tb("steel", [top.lerp(f, 0.45), f], 0.012, 8)
	cy("steel", 0.09, 0.09, 0.03, top, 24); cy("steel", 0.016, 0.016, 0.24, top + Vector3(0, 0.13, 0), 12); cy("shell", 0.095, 0.105, 0.075, top + Vector3(0, 0.28, 0), 28); cy("body", 0.055, 0.095, 0.03, top + Vector3(0, 0.33, 0), 28)
	F = Transform3D.IDENTITY; k.build(self).name = "pad"; k = Kit.new()

func _copter() -> void:
	body = Node3D.new(); body.name = "copter"; add_child(body); F = Transform3D.IDENTITY
	k.ellipsoid(M["shell"], 0.5, Vector3(0, 0.02, 0), Vector3(0.24, 0.13, 0.44), Vector3.ZERO, 24); bx("body", Vector3(0.17, 0.07, 0.36), Vector3(0, -0.015, 0)); bx("body", Vector3(0.13, 0.055, 0.17), Vector3(0, 0.075, -0.06))
	var blur := StandardMaterial3D.new(); blur.albedo_color = Color(0.05, 0.05, 0.055, 0.16); blur.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; blur.cull_mode = BaseMaterial3D.CULL_DISABLED; blur.roughness = 0.5
	for q in 4:
		var s := Vector2(-1.0 if q % 2 == 0 else 1.0, -1.0 if q < 2 else 1.0); var m := Vector3(s.x * 0.33, 0.06, s.y * 0.30)
		tb("body", [Vector3(s.x * 0.07, 0.0, s.y * 0.12), m - Vector3(0, 0.03, 0)], 0.016, 12); cy("steel", 0.024, 0.026, 0.045, m, 20); cy("body", 0.020, 0.030, 0.03, m - Vector3(0, 0.035, 0), 20)
		tb("body", [m - Vector3(0, 0.05, 0), Vector3(m.x * 0.96, -0.19, m.z * 0.92)], 0.008, 8)      # стойка
		var d := MeshInstance3D.new(); var dm := CylinderMesh.new(); dm.top_radius = 0.225; dm.bottom_radius = 0.225; dm.height = 0.002; dm.radial_segments = 40; dm.material = blur; d.mesh = dm; d.position = m + Vector3(0, 0.034, 0); d.visible = false; d.set_meta("rt", false); d.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; body.add_child(d); _disc.append(d)
		var kb := Kit.new(); kb.box(M["body"], Vector3(0.44, 0.003, 0.026), Vector3.ZERO, Vector3(0.12, 0, 0)); var b := kb.build(body); b.position = m + Vector3(0, 0.034, 0); b.rotation.y = q * 0.9; _blade.append(b)
	for x: float in [-0.10, 0.10]: tb("body", [Vector3(x, 0.05, 0.12), Vector3(x * 1.3, 0.17, 0.10)], 0.006, 8)      # антенны RTK
	k.build(body); k = Kit.new()
	_gim = Node3D.new(); _gim.position = Vector3(0, -0.09, -0.17); body.add_child(_gim); bx("body", Vector3(0.085, 0.075, 0.075), Vector3.ZERO); k.cyl(M["glass"], 0.026, 0.026, 0.03, Vector3(0, 0, -0.045), Vector3(PI / 2, 0, 0), 24); k.build(_gim); k = Kit.new()
	_eye = StandardMaterial3D.new(); _eye.albedo_color = Color.BLACK; _eye.emission_enabled = true; _eye.emission = Color(1.0, 0.12, 0.05); _eye.emission_energy_multiplier = 3.0
	for x: float in [-0.33, 0.33]: k.sphere(_eye, 0.008, Vector3(x, 0.02, -0.33), Vector3.ONE, 10)
	k.build(body); k = Kit.new(); place(home + Vector3(0, 0.235, 0), Vector3.UP, 0.0, false)

## up — куда смотрит верх (наклон от разгона и ветра), yaw — курс, spin — винты крутятся
func place(p: Vector3, up: Vector3, yaw: float, spin: bool) -> void:
	if body == null: return
	var z := Vector3(sin(yaw), 0, cos(yaw)); var x := up.cross(z).normalized(); body.global_transform = Transform3D(Basis(x, up, x.cross(up)).orthonormalized(), p)
	for d in _disc: d.visible = spin
	for b in _blade: b.visible = not spin
	_gim.rotation.x = -PI / 2 if spin else 0.0
	_eye.emission_energy_multiplier = (9.0 if fmod(Time.get_ticks_msec() * 0.001, 1.0) < 0.12 else 1.0) if spin else 0.4
