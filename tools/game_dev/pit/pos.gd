extends RefCounted
## pos.gd — где стоит вся техника: номер, род, место, куда смотрит
static func run(m: Node, _a: Array) -> void:
	for v: Variant in m.vehicles:
		if is_instance_valid(v):
			var x: Transform3D = (v as Node3D).global_transform
			print("МЕСТО ", v.get("number"), " ", v.get("kind"), " ", x.origin.snappedf(0.01), " +z ", x.basis.z.snappedf(0.01))
