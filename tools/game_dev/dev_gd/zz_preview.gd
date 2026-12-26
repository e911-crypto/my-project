extends Node3D
## Просмотр вещей крупно (временный)
func _ready() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.64, 0.66)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.8, 0.82, 0.86)
	e.ambient_light_energy = 0.55
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.85, -0.6, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var floor_mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(4, 4)
	floor_mi.mesh = pm
	add_child(floor_mi)
	var p := RoomPersonal.new()
	p._rng.seed = 5
	var kinds := ["work", "work", "work", "sneakers", "rubber", "valenki"]
	for i in kinds.size():
		var x := Transform3D(Basis(Vector3.UP, 0.55 if i % 2 == 0 else 1.25), Vector3((i % 3) * 0.42 - 0.42, 0, -0.45 if i < 3 else 0.12))
		p._shoes(x, kinds[i])
		p._shadow(x, 0.17, 0.18, 1.0)
	var holder := MeshInstance3D.new()
	var room := Node3D.new()
	add_child(room)
	var mesh := ArrayMesh.new()
	for key: Variant in p._s:
		var s: Dictionary = p._s[key]
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = s.v
		a[Mesh.ARRAY_NORMAL] = s.n
		a[Mesh.ARRAY_COLOR] = s.c
		a[Mesh.ARRAY_TEX_UV] = s.u
		a[Mesh.ARRAY_INDEX] = s.i
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		mesh.surface_set_material(mesh.get_surface_count() - 1, RoomPersonal._material(key))
	holder.mesh = mesh
	add_child(holder)
	var cam := Camera3D.new()
	cam.fov = 40.0
	add_child(cam)
	cam.look_at_from_position(Vector3(0.55, 0.85, 1.25), Vector3(0.0, 0.09, -0.12), Vector3.UP)
	for i in 30:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("res://../zz_preview.png")
	get_tree().quit()
