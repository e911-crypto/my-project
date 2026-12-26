extends RefCounted
## devil.gd [x z R возраст жизнь] — поставить вихрь; без слов — убрать все
static func run(m: Node, a: Array) -> void:
	for d: Dictionary in DustDevils.me.all:
		(d.n as Node3D).queue_free()
	DustDevils.me.all.clear()
	if a.size() >= 5:
		var d: Dictionary = DustDevils.me.spawn(Vector3(float(a[0]), 0.0, float(a[1])), float(a[2]), float(a[4]))
		d.t = float(a[3])
	print("ВИХРЕЙ ", DustDevils.me.all.size())
