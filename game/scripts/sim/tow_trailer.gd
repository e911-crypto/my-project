class_name TowTrailer
extends Node3D
## Одноосный буксируемый прицеп (ПМУ, ПСП): сцепка с погрузчиком, опорное колесо дышла,
## кинематика следования за тягачом по рельефу. Начало координат — центр оси на грунте, +z — к дышлу.

## Сцепное устройство тягача (локальные координаты): погрузчик ZL50 — задний противовес, УАЗ «Фермер» и ПРМ — фаркоп
const HITCH_BY_KIND := {"loader": Vector3(0, 0.75, -3.75), "uaz": Vector3(0, 0.5, -2.75), "ural_prm": Vector3(0, 0.85, -4.25)}
var eye_h := 0.75                         # высота сцепной петли
static func hitch_of(t) -> Vector3: return HITCH_BY_KIND.get(t.kind, Vector3(0, 0.7, -t.dims.z * 0.5 - 0.2))
var L := 4.6                              # от оси до сцепной петли
var number := ""
var dims := Vector3(2.5, 3.0, 7.6)
var tow = null
var jack: Node3D
var status_text := "На площадке РМУ"
var home := Vector3.ZERO
var home_yaw := 0.0

func _m(c: Color, r := 0.6, met := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = r; m.metallic = met; return m

## Дышло-«треугольник», сцепная петля, страховочная цепь, опорное колесо
func _drawbar(k: Kit, steel: Material, chrome: Material, rubber: Material, y := 0.74) -> void:
	for sx in [-1.0, 1.0]: k.box(steel, Vector3(0.12, 0.14, 1.9), Vector3(sx * 0.3, y, L - 0.85), Vector3(0, sx * 0.28, 0))
	k.box(steel, Vector3(0.16, 0.16, 0.9), Vector3(0, y, L - 0.35))
	k.cyl(chrome, 0.12, 0.12, 0.05, Vector3(0, 0.75, L), Vector3(PI / 2, 0, 0), 14)
	k.tube(chrome, [Vector3(-0.25, 0.7, L - 0.3), Vector3(-0.15, 0.55, L - 0.05), Vector3(0.15, 0.55, L - 0.05), Vector3(0.25, 0.7, L - 0.3)], 0.015)
	jack = Node3D.new(); jack.position = Vector3(0, 0.7, L - 0.7); add_child(jack)
	var kj := Kit.new(); kj.cyl(steel, 0.05, 0.05, 0.6, Vector3.ZERO); kj.cyl(rubber, 0.12, 0.12, 0.08, Vector3(0, -0.4, 0), Vector3(0, 0, PI / 2), 12); kj.build(jack)

func _collider(size: Vector3, pos: Vector3) -> void:
	var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = size; cs.shape = bs; cs.position = pos; sb.add_child(cs); add_child(sb)

func place(p: Vector3, yaw: float) -> void:
	var y: float = G.world.terrain.height_at(p.x, p.z)
	global_transform = Transform3D(Basis(Vector3.UP, yaw), Vector3(p.x, y, p.z))

func eye() -> Vector3: return global_transform * Vector3(0, eye_h, L)
func axis() -> Vector3: return global_transform.basis.z

func follow_tow(t) -> void:
	var H: Vector3 = t.global_transform * hitch_of(t)
	var A := global_position
	var d := Vector2(H.x - A.x, H.z - A.z)
	if d.length() < 0.01: return
	d = d.normalized()
	var a2 := Vector2(H.x, H.z) - d * L
	var y: float = G.world.terrain.height_at(a2.x, a2.y)
	var pitch := atan2(H.y - eye_h - y, L)
	global_transform = Transform3D(Basis(Vector3.UP, atan2(d.x, d.y)) * Basis(Vector3.RIGHT, -pitch), Vector3(a2.x, y, a2.y))

func hitch(t) -> void:
	tow = t; t.trailer = self
	create_tween().tween_property(jack, "position:y", 1.05, 2.0)
	follow_tow(t)

func unhitch() -> void:
	if tow: tow.trailer = null
	tow = null
	create_tween().tween_property(jack, "position:y", 0.7, 2.0)
