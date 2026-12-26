extends RefCounted
## bedwear.gd <номер> <днище мм> <борта мм> … — остаток обшивки кузова; печатает, откуда снимать
static func run(m: Node, a: Array) -> void:
	for i: int in range(0, a.size(), 3):
		for v: Variant in m.vehicles:
			if is_instance_valid(v) and str(v.get("number")) == str(a[i]):
				BedLiner.fit(v, {"Днище": float(a[i + 1]), "Борта": float(a[i + 2])})
				var x: Transform3D = (v.get("body_pivot") as Node3D).global_transform
				var c: Vector3 = x * Vector3(0.0, 0.1, 1.6)
				var h: Vector3 = x.basis.z
				print("КУЗОВ ", a[i], " середина ", c, " нос ", h, " обшивка ", x.origin, " есть ", v.body_pivot.get_node_or_null("BedLiner") != null)
