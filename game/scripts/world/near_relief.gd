class_name NearRelief
extends Node3D
## Подробный рельеф вокруг камеры: сетка 160 × 160 м с шагом 0,25 → 0,5 → 1 м вместо узлов 2–6 м. Высоту берёт из карты рельефа, а выступы и ниши
## скалы, куски осыпи, кочки и борозды размыва поднимает шейдер рельефа (terrain.gdshader, UV2.x = 1) — силуэт и тени настоящие, а не нарисованные.
## Общая сетка под этим участком опускается; физика прежняя (карта высот 2 м), отклонение на степи до 0,1 м, на скальных откосах до 0,6 м.

const HALF := 80.0
const SNAP := 2.0
const RINGS := [[0.25, 20.0, 0.0], [0.5, 44.0, 19.0], [1.0, 80.0, 43.0]]      # шаг, полуразмер, вырез, м
var T: Terrain
var tris := 0
var _mi: Array[MeshInstance3D] = []

func setup(t: Terrain) -> void:
	T = t; name = "NearRelief"; var B := DumpSite.BOX
	T.material.set_shader_parameter("nr_hole", Vector4(B.x0, B.z0, B.x1, B.z1))
	for R: Array in RINGS:
		var mi := MeshInstance3D.new(); mi.mesh = _ring(R[0], R[1], R[2]); mi.material_override = T.material
		mi.custom_aabb = AABB(Vector3(-R[1] - 1.0, -140.0, -R[1] - 1.0), Vector3(R[1] * 2.0 + 2.0, 260.0, R[1] * 2.0 + 2.0)); add_child(mi); _mi.append(mi)

func _ring(st: float, half: float, hole: float) -> ArrayMesh:
	var n := int(round(half * 2.0 / st)); var v := PackedVector3Array(); var uv := PackedVector2Array(); var ix := PackedInt32Array()
	v.resize((n + 1) * (n + 1)); uv.resize(v.size()); uv.fill(Vector2(1.0, st)); var k := 0
	for j in n + 1:
		for i in n + 1: v[k] = Vector3(i * st - half, 0.0, j * st - half); k += 1
	for j in n:
		var z := (j + 0.5) * st - half
		for i in n:
			if absf((i + 0.5) * st - half) < hole and absf(z) < hole: continue
			var a := j * (n + 1) + i
			if (i + j) % 2 == 0: ix.append_array([a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1])      # диагонали чередуются — рельеф без косой «расчёски»
			else: ix.append_array([a, a + 1, a + n + 2, a, a + n + 2, a + n + 1])
	var nr := PackedVector3Array(); nr.resize(v.size()); nr.fill(Vector3.UP); var tg := PackedFloat32Array(); tg.resize(v.size() * 4)
	for q in v.size(): tg[q * 4] = 1.0; tg[q * 4 + 3] = 1.0
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = nr; arr[Mesh.ARRAY_TANGENT] = tg; arr[Mesh.ARRAY_TEX_UV2] = uv; arr[Mesh.ARRAY_INDEX] = ix; tris += ix.size() / 3
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); return m

func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_3d(); var on := false
	if cam != null and (G.world == null or G.world.get("hud") == null or int(G.world.hud.settings.gfx) > 0):
		var c := cam.global_position; var p := Vector3(snappedf(c.x, SNAP), 0.0, snappedf(c.z, SNAP))
		on = absf(c.x) < 1060.0 and absf(c.z) < 1060.0 and c.y - T.height_at(c.x, c.z) < 70.0
		if on and (p != position or not visible): position = p; T.material.set_shader_parameter("nr_area", Vector4(p.x, p.z, HALF, 0.0))
	if on != visible:
		visible = on
		if not on: T.material.set_shader_parameter("nr_area", Vector4.ZERO)
