extends SceneTree
## Смотровой стенд детали: wview.gd <куда.png> <что> — дворник крупно, проверка выворота граней
func _init() -> void:
	_go.call_deferred()
func _go() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var w: Node3D = Node3D.new(); root.add_child(w)
	var env: Environment = Environment.new(); env.background_mode = Environment.BG_SKY; env.sky = Sky.new(); env.sky.sky_material = ProceduralSkyMaterial.new(); env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.tonemap_exposure = 1.5; env.ssao_enabled = true
	var we: WorldEnvironment = WorldEnvironment.new(); we.environment = env; w.add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-48, 40, 0); sun.light_energy = 1.6; sun.shadow_enabled = true; w.add_child(sun)
	var r0: float = 0.18; var r1: float = 0.82
	var b: MeshInstance3D = MeshInstance3D.new(); b.mesh = WiperModel.blade(r0, r1); w.add_child(b)
	var c: MeshInstance3D = MeshInstance3D.new(); c.mesh = WiperModel.base(r0, r1); w.add_child(c)
	for m: ArrayMesh in [b.mesh, c.mesh]:
		var bad: int = 0; var all: int = 0
		for s: int in m.get_surface_count():
			var A: Array = m.surface_get_arrays(s); var V: PackedVector3Array = A[0]; var N: PackedVector3Array = A[1]; var I: PackedInt32Array = A[Mesh.ARRAY_INDEX]
			for i: int in range(0, I.size(), 3):
				var g: Vector3 = (V[I[i + 1]] - V[I[i]]).cross(V[I[i + 2]] - V[I[i]]); if g.length() < 1e-12: continue
				all += 1; bad += int(g.dot(N[I[i]] + N[I[i + 1]] + N[I[i + 2]]) > 0.0)
		print("ГРАНЕЙ ", all, " вывернуто ", bad)
	var gl: MeshInstance3D = MeshInstance3D.new(); var pm: PlaneMesh = PlaneMesh.new(); pm.size = Vector2(1.2, 0.7); pm.orientation = PlaneMesh.FACE_Z; gl.mesh = pm; gl.position = Vector3(0.45, 0, -0.001); var gm: StandardMaterial3D = StandardMaterial3D.new(); gm.albedo_color = Color(0.55, 0.60, 0.60); gm.roughness = 0.25; gl.material_override = gm; w.add_child(gl)
	var cam: Camera3D = Camera3D.new(); cam.fov = 30; w.add_child(cam); cam.look_at_from_position(Vector3(0.10, -0.62, 0.62) if a.size() < 2 else str_to_var(a[1]), Vector3(0.30, 0, 0.01) if a.size() < 3 else str_to_var(a[2])); cam.make_current()
	for i: int in 24: await process_frame
	root.get_texture().get_image().save_png(a[0]); print("КАДР ГОТОВ"); quit()
