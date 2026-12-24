class_name LandData
extends Resource
## Рельеф природной части карты и округи, рассчитанный размывом водой (tools/terrain/bake_land.py): сопки, балки, промоины, конусы выноса.
@export var delta := PackedFloat32Array()    # добавка к базовой высоте в узлах карты, м; у дорог, площадок, карьера и отвала — 0
@export var rock := PackedByteArray()        # выход коренной породы и щебня, 0…255
@export var silt := PackedByteArray()        # наносы в балках и на шлейфах, 0…255 (мягче, зеленее, влажнее)
@export var xs := PackedFloat32Array()       # узлы сетки степи за картой по X и Z, м
@export var skirt := PackedFloat32Array()    # её высоты, м
@export var pit_h := PackedFloat32Array()    # борта и дно карьера в узлах Layout.PIT_BOX, м
@export var pit_b := PackedFloat32Array()    # доля природного рельефа у бровки карьера: 0 — карьер, 1 — степь
const PATH := "res://assets/terrain/land.res"
static var _me: LandData
static func read() -> LandData: 
	if OS.get_cmdline_user_args().has("--oldland"): return null      # прежний рельеф — для кадров «было»
	if _me == null and ResourceLoader.exists(PATH): _me = load(PATH) as LandData
	return _me
