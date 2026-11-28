class_name HydCyl
extends RefCounted
## Гидроцилиндр между двумя точками крепления в разных узлах машины.
## Корпус и шток пересчитываются каждый кадр: шток реально выдвигается/втягивается.

var parent: Node3D
var a: Vector3
var obj_b: Node3D
var b_local: Vector3
var root: Node3D
var body: MeshInstance3D
var rod: MeshInstance3D

var stage2: MeshInstance3D = null
var rings: Array = []

func _init(p: Node3D, anchor_a: Vector3, ob: Node3D, local_b: Vector3, r := 0.16, stages := 1) -> void:
	parent = p; a = anchor_a; obj_b = ob; b_local = local_b
	root = Node3D.new(); parent.add_child(root)
	var M := Kit.mats()
	var bm := CylinderMesh.new(); bm.top_radius = r * 1.35; bm.bottom_radius = r * 1.35; bm.height = 1.0; bm.radial_segments = 12
	body = MeshInstance3D.new(); body.mesh = bm; body.material_override = M.yellow; root.add_child(body)
	var rm := CylinderMesh.new(); rm.top_radius = r * 0.72; rm.bottom_radius = r * 0.72; rm.height = 1.0; rm.radial_segments = 10
	rod = MeshInstance3D.new(); rod.mesh = rm; rod.material_override = M.chrome; root.add_child(rod)
	# торцевые кольца корпуса и проушины
	for i in 2:
		var cm := CylinderMesh.new(); cm.top_radius = r * 1.5; cm.bottom_radius = r * 1.5; cm.height = 0.08; cm.radial_segments = 14
		var ring := MeshInstance3D.new(); ring.mesh = cm; ring.material_override = M.black_paint; root.add_child(ring); rings.append(ring)
	if stages >= 2:
		var sm := CylinderMesh.new(); sm.top_radius = r * 0.5; sm.bottom_radius = r * 0.5; sm.height = 1.0; sm.radial_segments = 10
		stage2 = MeshInstance3D.new(); stage2.mesh = sm; stage2.material_override = M.chrome; root.add_child(stage2)

func update() -> void:
	if not is_instance_valid(obj_b) or not obj_b.is_inside_tree(): return
	var bw := obj_b.global_transform * b_local
	var bl := parent.global_transform.affine_inverse() * bw
	var d := bl - a; var L := d.length()
	if L < 0.01: return
	var up := d / L
	root.transform = Transform3D(Basis(Quaternion(Vector3.UP, up)), a)
	var body_len := maxf(0.5, L * 0.58)
	body.scale = Vector3(1, body_len, 1); body.position = Vector3(0, body_len / 2.0, 0)
	var rl := maxf(0.2, L - body_len * 0.85)
	rings[0].position = Vector3(0, 0.05, 0); rings[1].position = Vector3(0, body_len - 0.04, 0)
	if stage2:
		# две выдвижные ступени: первая (толще) и вторая (тоньше) делят ход поровну
		var s1 := rl * 0.55
		rod.scale = Vector3(1, s1, 1); rod.position = Vector3(0, body_len * 0.9 + s1 / 2.0, 0)
		var s2 := L - (body_len * 0.9 + s1) + 0.05
		stage2.scale = Vector3(1, maxf(0.1, s2), 1); stage2.position = Vector3(0, L - s2 / 2.0, 0)
	else:
		rod.scale = Vector3(1, rl, 1); rod.position = Vector3(0, L - rl / 2.0, 0)
