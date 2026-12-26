extends RefCounted
## dent.gd <номер> <x> <y> <z> <dx> <dy> <dz> <энергия, кДж> <размер, м> [жёсткость] — удар по машине; место и направление в её осях
static func run(m: Node, a: Array) -> void:
	for v: Variant in m.vehicles:
		if is_instance_valid(v) and str(v.get("number")) == str(a[0]):
			var x: Transform3D = (v as Node3D).global_transform
			var d: float = Dents.me.strike(v, x * Vector3(float(a[1]), float(a[2]), float(a[3])), x.basis * Vector3(float(a[4]), float(a[5]), float(a[6])), float(a[7]) * 1000.0, float(a[9]) if a.size() > 9 else Dents.STONE, float(a[8]))
			print("ВМЯТИНА ", a[0], " глубина ", snappedf(d * 1000.0, 0.1), " мм, место ", x * Vector3(float(a[1]), float(a[2]), float(a[3])), " деталей ", Dents.me._rows.size())
