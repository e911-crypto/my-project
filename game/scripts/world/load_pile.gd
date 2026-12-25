class_name LoadPile
extends RefCounted
## Порода в кузове: шапка груза сплошь закрыта настоящими обломками трёх крупностей (мелочь 10–22 см, куски 25–45 см, глыбы 0,5–0,9 м).
## Раньше на гладкой шапке лежали 18 глыб, а остальное дорисовывала картинка — вблизи груз выглядел каменной кладкой (кадр 112).

const LAYERS: Array = [      # штук, наименьший и наибольший поперечник, м, утоплен на долю поперечника, видно до, м
	[1150, 0.10, 0.22, 0.30, 170.0],
	[190, 0.24, 0.46, 0.34, 420.0],
	[16, 0.50, 0.90, 0.38, 1500.0],
]
const VAR: int = 3           # разных форм на каждую крупность

## root — узел россыпи в кузове; half — полуоси шапки (x, высота, z), base — середина её основания
static func fill(root: Node3D, mat: Material, half: Vector3, base: Vector3, seed_: int) -> void:
	if root.get_child_count() == 0:
		for l: int in LAYERS.size():
			for v: int in VAR:
				var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
				mi.multimesh = MultiMesh.new()
				mi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
				mi.multimesh.mesh = RockShapes.small(v) if l == 0 else RockShapes.hull(v + l * 3)
				mi.multimesh.instance_count = int(LAYERS[l][0]) / VAR
				mi.visibility_range_end = LAYERS[l][4]
				root.add_child(mi)
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = seed_
	for l: int in LAYERS.size():
		var n: int = int(LAYERS[l][0]) / VAR * VAR
		for v: int in VAR:
			var mi: MultiMeshInstance3D = root.get_child(l * VAR + v)
			mi.material_override = mat
			for i: int in n / VAR:
				mi.multimesh.set_instance_transform(i, _one(r, i * VAR + v, n, LAYERS[l], half, base))

## Место по спирали подсолнуха: ровное покрытие без проплешин; крупные куски скатываются к краям
static func _one(r: RandomNumberGenerator, i: int, n: int, q: Array, half: Vector3, base: Vector3) -> Transform3D:
	var a: float = i * 2.399963 + r.randf_range(-0.25, 0.25)
	var d: float = clampf(sqrt((i + 0.5) / n) + r.randf_range(-0.03, 0.03), 0.0, 0.985)
	var k: float = r.randf()
	var s: float = lerpf(q[1], q[2], k * k) * (0.85 + 0.25 * d)
	var e: Vector3 = Vector3(cos(a) * d, sqrt(maxf(0.0, 1.0 - d * d)), sin(a) * d)
	var nr: Vector3 = Vector3(e.x / half.x, e.y / maxf(half.y, 0.05), e.z / half.z).normalized()
	var b: Basis = Basis(Quaternion(Vector3.UP, nr)) * Basis(Vector3.UP, r.randf() * TAU) * Basis(Vector3.RIGHT, r.randf_range(-0.55, 0.55)) * Basis(Vector3.BACK, r.randf_range(-0.55, 0.55))
	b = b * Basis.from_scale(Vector3(s * r.randf_range(0.85, 1.25), s * r.randf_range(0.65, 0.95), s * r.randf_range(0.85, 1.25)))
	return Transform3D(b, base + e * half - nr * s * (float(q[3]) - 0.2))
