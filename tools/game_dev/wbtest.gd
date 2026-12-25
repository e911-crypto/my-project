extends SceneTree
func _init() -> void:
	var A: GDScript = load("res://scripts/world/atmosphere.gd")
	for q: Array in [[68.0, 2.2e-5], [57.0, 2.2e-5], [57.0, 4e-5], [35.0, 2.2e-5], [20.0, 2.2e-5], [8.0, 2.2e-5], [2.0, 2.2e-5]]:
		var h := deg_to_rad(q[0]); var s := Vector3(0, sin(h), cos(h)); var T: Vector3 = A.trans(300.0, s.y, q[1]) * A.SUN; var D: Vector3 = A.diffuse(s, q[1]); var t := T * s.y + D; var hz: Vector3 = A.sky(Vector3(1, 0.02, 0).normalized(), s, q[1])
		print("h %.0f haze %.6f  солнце/g %.3f %.3f %.3f  небо/g %.2f %.2f %.2f  сумма/g %.3f %.3f %.3f  горизонт/g %.2f %.2f %.2f  доля неба %.2f" % [q[0], q[1], T.x / T.y, 1.0, T.z / T.y, D.x / D.y, 1.0, D.z / D.y, t.x / t.y, 1.0, t.z / t.y, hz.x / hz.y, 1.0, hz.z / hz.y, D.y / t.y])
	quit()
