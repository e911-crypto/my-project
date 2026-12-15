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
var barrel_at_b := false   # гильза у точки b (например, цилиндр подъёма HD785-7: гильза вверху у кузова, шток вниз к раме)

## radii (необязательно, для 2 ступеней): [гильза, 1-я выдвижная ступень, шток, кольца] — радиусы, м.
func _init(p: Node3D, anchor_a: Vector3, ob: Node3D, local_b: Vector3, r := 0.16, stages := 1, at_b := false, radii: Array = []) -> void:
	parent = p; a = anchor_a; obj_b = ob; b_local = local_b; barrel_at_b = at_b
	var rb: float = radii[0] if radii.size() > 0 else r * 1.35
	var r1: float = radii[1] if radii.size() > 1 else r * 0.72
	var r2: float = radii[2] if radii.size() > 2 else r * 0.5
	var rr: float = radii[3] if radii.size() > 3 else r * 1.5
	root = Node3D.new(); parent.add_child(root)
	var M := Kit.mats()
	var bm := CylinderMesh.new(); bm.top_radius = rb; bm.bottom_radius = rb; bm.height = 1.0; bm.radial_segments = 12
	body = MeshInstance3D.new(); body.mesh = bm; body.material_override = M.yellow; root.add_child(body)
	var rm := CylinderMesh.new(); rm.top_radius = r1; rm.bottom_radius = r1; rm.height = 1.0; rm.radial_segments = 10
	rod = MeshInstance3D.new(); rod.mesh = rm; rod.material_override = M.chrome; root.add_child(rod)
	# торцевые кольца корпуса и проушины
	for i in 2:
		var cm := CylinderMesh.new(); cm.top_radius = rr; cm.bottom_radius = rr; cm.height = 0.08; cm.radial_segments = 14
		var ring := MeshInstance3D.new(); ring.mesh = cm; ring.material_override = M.black_paint; root.add_child(ring); rings.append(ring)
	if stages >= 2:
		var sm := CylinderMesh.new(); sm.top_radius = r2; sm.bottom_radius = r2; sm.height = 1.0; sm.radial_segments = 10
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
	var rl := maxf(0.2, L - body_len * 0.85)
	if barrel_at_b:
		# гильза у b (вверху), ступени выдвигаются к a: 1-я ступень сразу из головки гильзы, шток — к проушине у a
		body.scale = Vector3(1, body_len, 1); body.position = Vector3(0, L - body_len / 2.0, 0)
		rings[0].position = Vector3(0, L - 0.05, 0); rings[1].position = Vector3(0, L - body_len + 0.04, 0)
		var s1b := rl * 0.55
		var top1 := L - body_len * 0.9
		rod.scale = Vector3(1, s1b, 1); rod.position = Vector3(0, top1 - s1b / 2.0, 0)
		if stage2:
			var s2b := maxf(0.1, top1 - s1b + 0.05)
			stage2.scale = Vector3(1, s2b, 1); stage2.position = Vector3(0, s2b / 2.0, 0)
		return
	body.scale = Vector3(1, body_len, 1); body.position = Vector3(0, body_len / 2.0, 0)
	rings[0].position = Vector3(0, 0.05, 0); rings[1].position = Vector3(0, body_len - 0.04, 0)
	if stage2:
		# две выдвижные ступени: первая (толще) и вторая (тоньше) делят ход поровну
		var s1 := rl * 0.55
		rod.scale = Vector3(1, s1, 1); rod.position = Vector3(0, body_len * 0.9 + s1 / 2.0, 0)
		var s2 := L - (body_len * 0.9 + s1) + 0.05
		stage2.scale = Vector3(1, maxf(0.1, s2), 1); stage2.position = Vector3(0, L - s2 / 2.0, 0)
	else:
		rod.scale = Vector3(1, rl, 1); rod.position = Vector3(0, L - rl / 2.0, 0)
