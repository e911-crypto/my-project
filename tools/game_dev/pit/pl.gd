extends RefCounted
## pl.gd <борт> x z курс° [двигатель 0/1] — поставить машину на место для съёмки
static func run(m: Node, a: Array) -> void:
	for v: Variant in m.vehicles:
		if is_instance_valid(v) and str(v.get("number")) == str(a[0]):
			v.call("place", Vector3(float(a[1]), 0.0, float(a[2])), deg_to_rad(float(a[3])))
			if a.size() > 4 and str(a[4]) == "1":
				v.set("engine_on", true)
				v.set("parked", false)
			print("ПОСТАВЛЕНА ", a[0], " ", (v as Node3D).global_position.snappedf(0.01))
