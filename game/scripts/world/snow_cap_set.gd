class_name SnowCapSet
extends Resource
## Шапки снега одного вида техники: к какому узлу какая сетка (строит scripts/dev/snow_cap_bake.gd)
@export var paths: PackedStringArray = PackedStringArray()
@export var meshes: Array[ArrayMesh] = []
