class_name Psp
extends TowTrailer
## ПСП — передвижной сварочный пост: утеплённый вагон-бытовка на одноосном шасси.
## Внутри: инверторный сварочный аппарат, верстак с тисками, стол, лавки, печь-обогреватель, чайник —
## при длительном ремонте в карьере остаётся на месте, сварщики греются, обедают и пьют чай внутри.
## Снаружи: клеть баллонов (кислород, пропан) на дышле, барабан сварочных кабелей, дымоход печи.

var occupants := 0
var smoke: CPUParticles3D
var lamp: OmniLight3D
var inside_k := 0.0

func _ready() -> void:
	number = "ПСП-1"; L = 4.9; dims = Vector3(2.6, 3.2, 7.8)
	var k := Kit.new()
	var steel := _m(Color(0.22, 0.23, 0.25), 0.6, 0.5); var chrome := _m(Color(0.8, 0.8, 0.82), 0.2, 0.9)
	var rubber := _m(Color(0.06, 0.06, 0.06), 0.9); var wall := _m(Color(0.93, 0.94, 0.95), 0.55)
	var blue := _m(Color(0.13, 0.32, 0.62), 0.5); var dark := _m(Color(0.15, 0.16, 0.17), 0.6)
	var glass := _m(Color(0.35, 0.5, 0.6), 0.1, 0.3); var wood := _m(Color(0.55, 0.38, 0.22), 0.85)
	var red := _m(Color(0.75, 0.08, 0.06), 0.5); var o2 := _m(Color(0.2, 0.45, 0.85), 0.45)
	# шасси, ось, колёса, крылья, дышло
	for sx in [-0.6, 0.6]: k.box(steel, Vector3(0.14, 0.2, 5.4), Vector3(sx, 0.78, 0.2))
	for z in [-2.4, -1.2, 0.0, 1.2, 2.4]: k.box(steel, Vector3(1.34, 0.12, 0.12), Vector3(0, 0.78, z))
	_drawbar(k, steel, chrome, rubber)
	k.cyl(steel, 0.07, 0.07, 2.1, Vector3(0, 0.45, -0.2), Vector3(0, 0, PI / 2))
	for sx in [-1.0, 1.0]:
		k.cyl(rubber, 0.45, 0.45, 0.3, Vector3(sx * 1.05, 0.45, -0.2), Vector3(0, 0, PI / 2), 22)
		k.cyl(chrome, 0.24, 0.24, 0.31, Vector3(sx * 1.05, 0.45, -0.2), Vector3(0, 0, PI / 2), 16)
	# кузов-бытовка из профлиста: стены, рёбра, крыша с уклоном, окна с решётками, дверь со ступенями
	k.box(wall, Vector3(2.45, 2.35, 4.9), Vector3(0, 2.07, 0.0))
	for i in 13: k.box(wall, Vector3(2.5, 2.3, 0.04), Vector3(0, 2.07, -2.4 + i * 0.4))
	k.box(dark, Vector3(2.55, 0.1, 5.05), Vector3(0, 3.27, 0.0)); k.box(dark, Vector3(2.5, 0.12, 4.95), Vector3(0, 3.36, 0.0), Vector3(0.0, 0, 0.03))
	k.box(blue, Vector3(2.47, 0.3, 4.92), Vector3(0, 1.1, 0.0))
	for z in [-1.2, 1.2]:
		k.box(glass, Vector3(0.04, 0.7, 0.9), Vector3(1.24, 2.35, z)); k.box(glass, Vector3(0.04, 0.7, 0.9), Vector3(-1.24, 2.35, z))
		for d in [-0.3, 0.0, 0.3]:
			k.box(steel, Vector3(0.03, 0.72, 0.03), Vector3(1.27, 2.35, z + d)); k.box(steel, Vector3(0.03, 0.72, 0.03), Vector3(-1.27, 2.35, z + d))
	k.box(dark, Vector3(0.9, 1.95, 0.05), Vector3(0.45, 1.98, -2.47))                                # дверь (торец)
	k.box(chrome, Vector3(0.05, 0.05, 0.14), Vector3(0.8, 1.95, -2.52))
	for i in 3: k.box(steel, Vector3(0.9, 0.04, 0.3), Vector3(0.45, 0.3 + i * 0.27, -2.75 - (2 - i) * 0.22))   # ступени
	k.box(_m(Color(1, 0.9, 0.6), 0.3), Vector3(0.25, 0.12, 0.15), Vector3(0.45, 3.1, -2.55))           # светильник над дверью
	# дымоход печи-обогревателя
	k.cyl(steel, 0.08, 0.08, 1.1, Vector3(-0.8, 3.85, 1.6)); k.cyl(steel, 0.16, 0.1, 0.12, Vector3(-0.8, 4.45, 1.6))
	# клеть баллонов на дышле: 2 кислорода (синие), 1 пропан (красный), цепи
	k.box(steel, Vector3(1.3, 0.05, 0.6), Vector3(0, 0.95, 2.85))
	for sx in [-0.62, 0.62]: k.box(steel, Vector3(0.04, 1.5, 0.04), Vector3(sx, 1.7, 2.6)); k.box(steel, Vector3(0.04, 1.5, 0.04), Vector3(sx, 1.7, 3.1))
	for c in [[-0.38, o2], [0.0, o2], [0.4, red]]:
		k.cyl(c[1], 0.11, 0.11, 1.35, Vector3(c[0], 1.65, 2.85), Vector3.ZERO, 14); k.sphere(c[1], 0.11, Vector3(c[0], 2.33, 2.85))
		k.cyl(chrome, 0.03, 0.03, 0.12, Vector3(c[0], 2.47, 2.85))
	k.box(steel, Vector3(1.3, 0.04, 0.04), Vector3(0, 2.0, 3.12))
	# барабан сварочных кабелей и огнетушитель
	k.cyl(dark, 0.32, 0.32, 0.36, Vector3(1.32, 1.25, 1.9), Vector3(0, 0, PI / 2), 20)
	for d in [-0.19, 0.19]: k.cyl(steel, 0.38, 0.38, 0.03, Vector3(1.32 + d, 1.25, 1.9), Vector3(0, 0, PI / 2), 20)
	k.cyl(red, 0.08, 0.08, 0.5, Vector3(-1.33, 1.6, -2.0))
	k.build(self)
	# интерьер (виден в окна и при открытой двери): стол, лавки, печь, чайник, сварочный аппарат, верстак
	var ki := Kit.new()
	ki.box(wood, Vector3(0.7, 0.05, 1.1), Vector3(-0.75, 1.92, 1.0)); ki.box(steel, Vector3(0.05, 0.75, 0.05), Vector3(-0.75, 1.55, 1.0))
	for z in [0.25, 1.75]: ki.box(wood, Vector3(0.8, 0.05, 0.4), Vector3(-0.75, 1.6, z))
	ki.box(dark, Vector3(0.45, 0.6, 0.45), Vector3(-0.85, 1.55, 1.95)); ki.cyl(chrome, 0.09, 0.08, 0.18, Vector3(-0.85, 1.95, 1.95))   # печь и чайник
	ki.box(_m(Color(0.95, 0.45, 0.08), 0.5), Vector3(0.5, 0.4, 0.6), Vector3(0.75, 1.5, -1.6))                                    # инверторный аппарат
	ki.box(steel, Vector3(0.7, 0.05, 1.6), Vector3(0.8, 1.92, 0.4)); ki.box(dark, Vector3(0.15, 0.15, 0.25), Vector3(0.8, 2.02, 1.0))  # верстак с тисками
	ki.build(self, false)
	lamp = OmniLight3D.new(); lamp.position = Vector3(0, 2.8, 0.3); lamp.light_color = Color(1, 0.82, 0.55); lamp.omni_range = 6.0; lamp.light_energy = 0.0; add_child(lamp)
	smoke = CPUParticles3D.new(); smoke.emitting = false; smoke.amount = 40; smoke.lifetime = 5.0; smoke.position = Vector3(-0.8, 4.6, 1.6)
	var qm := QuadMesh.new(); qm.size = Vector2(0.6, 0.6); var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.6, 0.6, 0.62, 0.35)
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; sm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	qm.material = sm; smoke.mesh = qm; smoke.direction = Vector3.UP; smoke.initial_velocity_min = 0.6; smoke.initial_velocity_max = 1.0
	smoke.gravity = Vector3(0.4, 0.3, 0); smoke.scale_amount_min = 0.8; smoke.scale_amount_max = 2.2; add_child(smoke)
	for side in [1.0, -1.0]:
		var lab := Label3D.new(); lab.text = "ПСП-1  ПЕРЕДВИЖНОЙ СВАРОЧНЫЙ ПОСТ"; lab.font_size = 64; lab.pixel_size = 0.0026
		lab.position = Vector3(side * 1.27, 2.95, 0.0); lab.rotation.y = side * PI / 2; lab.modulate = Color(0.1, 0.25, 0.55); add_child(lab)
	_collider(Vector3(2.5, 3.0, 5.2), Vector3(0, 1.8, 0.0))

## Печь топится, пока в вагоне есть люди (дым из трубы, свет в окнах)
func set_occupied(n: int) -> void:
	occupants = maxi(0, n)
	smoke.emitting = occupants > 0
	lamp.light_energy = 1.4 if occupants > 0 else 0.0
	status_text = ("Внутри %d чел. (обогрев, приём пищи)" % occupants) if occupants > 0 else "Пост на месте работ"

func door_pos() -> Vector3: return global_transform * Vector3(0.45, 0.0, -3.4)
