extends RefCounted
## run pit/sunchk.gd x y z — крыша над камерой и тень облака в точке
static func run(m, a: PackedStringArray) -> void:
	var p := Vector3(float(a[0]), float(a[1]), float(a[2])); var cam := m.get_viewport().get_camera_3d() as Camera3D
	var q := PhysicsRayQueryParameters3D.create(p, p + Vector3(0, 40, 0)); var h := cam.get_world_3d().direct_space_state.intersect_ray(q)
	print("НАД: ", h.get("collider"), " ", h.get("position"), " высота рельефа ", m.terrain.height_at(p.x, p.z))
	var e = m.env_ctrl if m.get("env_ctrl") != null else m.world.env_ctrl if m.get("world") != null else null
	for n in m.find_children("*", "DirectionalLight3D", true, false): if n.visible and n.light_energy > 0.1: print("СОЛНЦЕ ", n.name, " ", n.global_transform.basis.z, " энергия ", n.light_energy)
	var W := WeatherFront.me
	if W != null: print("ФРОНТ тень в камере ", W.shade_cam, " солнца ", W.sunlight, " облачность ", W.v[0], " смещение ", W.off, " солнце ", m.env_ctrl.sun.global_transform.basis.z)
	for dx: Vector2 in [Vector2(0,0), Vector2(300,0), Vector2(-300,0), Vector2(0,300), Vector2(0,-300), Vector2(600,0), Vector2(-600,0)]: print("  тень ", dx, " ", CloudField.shade(p + Vector3(dx.x, 0, dx.y), m.env_ctrl.sun.global_transform.basis.z, W.off, W.v[0], W.v[3], W.v[4]))
