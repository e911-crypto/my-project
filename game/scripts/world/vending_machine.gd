class_name VendingMachine
extends RefCounted
## Торговые автоматы «СНЕКИ» и «НАПИТКИ» (0,86 × 1,83 × 0,72 м): сетки assets/shop/vend_*.res (tools/interiors/make_vending.py).
## Пол y = 0, лицо в +z, начало — середина основания; зад корпуса на 0,36 м позади начала, до стены ещё 13 мм.

const SIZE: Vector3 = Vector3(0.86, 1.83, 0.72)
const WALL: float = -0.373         # стена за автоматом в его осях
const FLOOR: float = 0.415         # пол первого этажа АБК над землёй здания

## kind: "snack" или "drink". socket — точка розетки в осях автомата (лицо розетки на стене); own_socket — поставить розетку самим.
static func make(kind: String = "snack", socket: Vector3 = Vector3(-0.62, 0.30, WALL), own_socket: bool = true, shadow: bool = true) -> Node3D:
	var mat: ShaderMaterial = ShopKit.body_material("vend_atlas")
	mat.set_shader_parameter("strip", Vector4(-0.391, 0.167, 0.276, 1.0))
	mat.set_shader_parameter("strip_y", Vector2(0.645, 1.765))
	var root: Node3D = ShopKit.item("vend_" + kind, mat, SIZE)
	ShopKit.spill(root, Vector3(-0.112, 1.0, 0.62), Color(0.90, 0.95, 1.0), 0.24, 1.7)
	if shadow:
		ShopKit.ground_shadow(root, SIZE.x, SIZE.z)
	if own_socket:
		ShopKit.socket(root, socket)
	var way: PackedVector3Array = PackedVector3Array([Vector3(-0.375, 0.155, -0.362), Vector3(-0.378, 0.05, -0.3665), Vector3(-0.392, 0.0055, -0.352)])
	var side: float = signf(socket.x)
	if side > 0.0:
		way.append(Vector3(-0.10, 0.0055, -0.338))
		way.append(Vector3(0.20, 0.0055, -0.350))
	var x: float = 0.46 * side
	while absf(x) < absf(socket.x) - 0.10:
		way.append(Vector3(x, 0.0055, -0.345 + 0.012 * sin(x * 9.0)))
		x += 0.24 * side
	way.append(Vector3(socket.x + 0.03, 0.0055, WALL + 0.040))
	way.append(Vector3(socket.x + 0.004, 0.06, WALL + 0.036))
	way.append(Vector3(socket.x, socket.y, WALL + 0.009))
	ShopKit.cord(root, way, Vector3.BACK)
	return root

## Лестница АБК: убрать запечённые автоматы и поставить новые на те же места, вилки — в розетку у окна.
## abk — узел части «abk_c» (или любой её родитель), начало координат — центр здания на земле.
static func place_abk(abk: Node3D) -> void:
	var boxes: Array[AABB] = []
	for z: float in [3.3, 4.35]:
		boxes.append(AABB(Vector3(-2.449, FLOOR + 0.001, z - 0.445), Vector3(0.80, 1.86, 0.89)))
	var room: Node3D = part(abk, "room_abk_c")
	ShopKit.edit_room(room, boxes, [], PackedStringArray(["powder_black", "plastic_black", "alu_dark", "chrome", "signa_tv"]))
	for i: int in 2:
		var z: float = 3.3 if i == 0 else 4.35
		var plug: Vector3 = Vector3(z - (5.4355 if i == 0 else 5.3645), 0.32, WALL)
		var m: Node3D = make("snack" if i == 0 else "drink", plug, false, false)
		m.position = Vector3(-2.45 - WALL, FLOOR, z)
		m.rotation.y = PI * 0.5
		room.add_child(m)

## Часть большого здания среди соседей (RoomSet.make("abk", …) возвращает первую из пяти).
static func part(node: Node3D, name: String) -> Node3D:
	if node.name == name:
		return node
	for q: Node in ([node] + (node.get_parent().get_children() if node.get_parent() != null else [])):
		if q is Node3D and (q.name == name or q.has_node(name)):
			return (q if q.name == name else q.get_node(name)) as Node3D
	return node
