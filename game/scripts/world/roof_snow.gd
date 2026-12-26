class_name RoofSnow
extends Node3D
## Снег на крышах, козырьках, кондиционерах, лавках, заборах — на всём неподвижном под открытым небом. Сетки шапок строит разовый сценарий (assets/snowcap/town.res),
## толщина идёт за ровным снегом в степи: растёт со снегопадом, убывает в оттепель. С крыш часть снега сдувает (коэффициент 0,8 — ОЦЕНКА).

const SHARE: float = 0.8
static var me: RoofSnow
var _all: Array[MeshInstance3D] = []
var _sent: float = -1.0
var _t: float = 9.0

static func start(w: Node) -> void:
	me = RoofSnow.new()
	me.name = "RoofSnow"
	w.add_child(me)

func _build() -> void:
	const F: String = "res://assets/snowcap/town.res"
	if not ResourceLoader.exists(F):
		set_process(false)
		return
	var mt: ShaderMaterial = ShaderMaterial.new()
	mt.shader = load("res://shaders/machine_cap.gdshader")
	for m: ArrayMesh in (load(F) as SnowCapSet).meshes:
		var g: MeshInstance3D = MeshInstance3D.new()
		g.mesh = m
		g.material_override = mt
		g.visibility_range_end = 700.0
		g.set_meta("decal", true)
		add_child(g)
		_all.append(g)
	if not Kit.thin.is_empty():
		var t: MeshInstance3D = MeshInstance3D.new()
		t.name = "ThinSnow"
		t.mesh = ThinSnow.mesh(Kit.thin)
		t.material_override = mt
		t.visibility_range_end = 160.0
		t.set_meta("decal", true)
		add_child(t)
		_all.append(t)
		Kit.thin.clear()

func _process(dt: float) -> void:
	_t += dt
	if _t < 0.5 or SnowField.me == null:
		return
	_t = 0.0
	sync()

func sync() -> void:
	var h: float = SnowField.me.hs * SHARE
	if absf(h - _sent) < 0.001:
		return
	if _all.is_empty():      # летом сетки не грузятся вовсе
		if h < 0.012:
			return
		_build()
	_sent = h
	for g: MeshInstance3D in _all:
		g.visible = h >= 0.012
		g.set_instance_shader_parameter("snow_on", h)
