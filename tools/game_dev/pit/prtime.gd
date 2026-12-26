# Замер снимка отражений цеха: солнце с тенью, без тени, погашено
static func run(m, _a) -> void:
	var cam: Camera3D = m.get_viewport().get_camera_3d(); var x0 := cam.global_transform; cam.global_position = Vector3(131, 1.9, 99)
	var r := RoomSet.at(cam.global_position); print("ЗАМЕР помещение ", r)
	for md: int in [2, 1, 0, 2]:
		RoomSet.sun_mode = md; for o in RoomSet.all: for i in range(0, o.probes.size(), 2): o._warm[i] = true
		r._warm.erase(4); var t := Time.get_ticks_msec(); await RoomSet.warm(cam); print("ЗАМЕР солнце ", md, ": ", Time.get_ticks_msec() - t, " мс")
	RoomSet.sun_mode = 2; for o in RoomSet.all: o._warm.clear()
	cam.global_transform = x0
