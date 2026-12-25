class_name Atm
extends RefCounted
## Банкоматы Halyk Bank, Bereke Bank, Kaspi (≈0,6 × 1,6 × 0,8 м): сетки assets/shop/atm_*.res (tools/interiors/make_atm.py).
## Экраны показывают игровое меню, ввода данных карт нет. Пол y = 0, лицо в +z, зад корпуса — 0,40 м позади начала.

const BANKS: PackedStringArray = ["halyk", "bereke", "kaspi"]
const SIZE: Vector3 = Vector3(0.61, 1.60, 0.80)
const WALL: float = -0.42          # стена за банкоматом в его осях
const FLOOR: float = 0.415         # пол первого этажа АБК над землёй здания
const STEP: float = 0.635          # шаг в ряду
const GLOW: Dictionary = {"halyk": Color(0.55, 1.0, 0.70), "bereke": Color(0.85, 0.96, 1.0), "kaspi": Color(1.0, 0.62, 0.55)}

## bank: "halyk", "bereke" или "kaspi". socket — розетка в осях банкомата (точка на стене); own_socket — поставить её самим.
static func make(bank: String = "halyk", socket: Vector3 = Vector3(-0.17, 0.42, WALL), own_socket: bool = true, shadow: bool = true) -> Node3D:
	var mat: ShaderMaterial = ShopKit.body_material("atm_atlas")
	mat.set_shader_parameter("led", 1.7)
	mat.set_shader_parameter("led_col", Vector3.ONE)
	mat.set_shader_parameter("glow", 1.7)
	mat.set_shader_parameter("wear_lim", 1.2)
	var root: Node3D = ShopKit.item("atm_" + bank, mat, SIZE)
	ShopKit.spill(root, Vector3(0.0, 1.25, 0.62), GLOW[bank], 0.10, 1.3)
	if shadow:
		ShopKit.ground_shadow(root, SIZE.x, SIZE.z)
	if own_socket:
		ShopKit.socket(root, socket)
	ShopKit.cord(root, PackedVector3Array([Vector3(-0.17, 0.13, -0.404), Vector3(-0.172, 0.03, -0.412), Vector3(-0.12, 0.006, -0.408), Vector3(socket.x + 0.05, 0.008, WALL + 0.012), Vector3(socket.x + 0.01, 0.08, WALL + 0.012), Vector3(socket.x, socket.y, WALL)]), Vector3.BACK, 0.0036)
	return root

## Ряд банкоматов: середина ряда — в начале узла. gap — шаг между осями.
static func make_row(banks: PackedStringArray = BANKS, gap: float = STEP, shadow: bool = true) -> Node3D:
	var root: Node3D = Node3D.new()
	root.name = "atm_row"
	for i: int in banks.size():
		var m: Node3D = make(banks[i], Vector3(-0.17, 0.42, WALL), true, shadow)
		m.position.x = (i - (banks.size() - 1) * 0.5) * gap
		root.add_child(m)
	return root

## Вестибюль АБК: ряд у восточной стены на месте дивана; доска «Информация» переезжает по той же стене к коридору.
## abk — узел части «abk_c» (или любой её сосед), начало координат — центр здания на земле.
static func place_abk(abk: Node3D) -> void:
	var room: Node3D = VendingMachine.part(abk, "room_abk_c")
	var sofa: Array[AABB] = [AABB(Vector3(1.55, FLOOR + 0.001, -4.30), Vector3(0.899, 0.80, 1.90))]
	ShopKit.edit_room(room, sofa, [], PackedStringArray(["scan_sofa_02_0"]))
	var board: AABB = AABB(Vector3(2.36, 1.70, -4.00), Vector3(0.0895, 0.90, 1.30))
	var none: Array[AABB] = []
	ShopKit.edit_room(room, none, [[board, Vector3(0.0, 0.0, 1.70)]], PackedStringArray(["signa", "alu"]))
	var row: Node3D = make_row(BANKS, STEP, false)
	row.position = Vector3(2.45 + WALL, FLOOR, -3.31)
	row.rotation.y = -PI * 0.5
	room.add_child(row)
