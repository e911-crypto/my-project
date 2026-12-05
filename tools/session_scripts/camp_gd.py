p='world/infrastructure.gd'; s=open(p).read()
def R(a,b):
    global s
    assert s.count(a)==1, a[:70]; s=s.replace(a,b)
# 1) перекладина: комнаты санитарного блока по образцу (М/Ж раздельно), без накладных окон
R('''	for i in CAMP_N_BAR:
		var x: float = o.x - half_bar + CAMP_W * 0.5 + i * CAMP_W
		_module(k, Vector3(x, 0, bz), PI / 2.0, blue if i % 9 != 4 else yel, "", -1.0, "module_sanitary")
		k.box(M.glass, Vector3(0.6, 0.45, 0.05), Vector3(x, y0 + 2.0, bz - MOD_L * 0.5 - 0.03))          # окно санузла (матовое)
		k.box(M.steel_light, Vector3(0.25, 0.25, 0.08), Vector3(x + 0.7, y0 + 2.3, bz - MOD_L * 0.5 - 0.05))  # вентрешётка
	k.box(corr, Vector3(CAMP_N_BAR * CAMP_W, MOD_H, CAMP_W), Vector3(o.x, y0 + MOD_H * 0.5, (cz0 + cz1) * 0.5))
	for i in int(CAMP_N_BAR / 3): k.box(M.glass, Vector3(1.0, 0.8, 0.05), Vector3(o.x - half_bar + 4.0 + i * 3.0 * CAMP_W, y0 + 1.6, cz1 + 0.02))''',
'''	for i in CAMP_N_BAR:
		var x: float = o.x - half_bar + CAMP_W * 0.5 + i * CAMP_W
		_room(BAR_ROOMS[i % BAR_ROOMS.size()], Vector3(x, _gy(x, bz), bz), PI / 2.0)       # вход из коридора с севера
	var wing_x := [o.x - CAMP_WING_DX, o.x, o.x + CAMP_WING_DX]
	var bar_open := []
	for wx in wing_x: bar_open.append([wx - CAMP_W * 0.5, wx + CAMP_W * 0.5])
	_corridor(Vector3(o.x, y0, (cz0 + cz1) * 0.5), CAMP_N_BAR * CAMP_W, CAMP_W, false, bar_open)''')
# 2) крылья: комнаты дверью в коридор, коридор полый
R('''	var wing_x := [o.x - CAMP_WING_DX, o.x, o.x + CAMP_WING_DX]
	var off := CAMP_W * 0.5 + MOD_L * 0.5''','''	var off := CAMP_W * 0.5 + MOD_L * 0.5''')
R('''				_module(k, Vector3(wx + sx * off, 0, z), 0.0, white, "", 1.0, "module_living")
				var ex: float = wx + sx * (off + MOD_L * 0.5 + 0.03)
				# окно комнаты (одно в каждой комнате, обязательно): рама с переплётом, стеклопакет, подоконник-отлив
				k.box(M.white, Vector3(0.07, 1.12, 1.22), Vector3(ex, y0 + 1.55, z))
				k.box(M.glass, Vector3(0.08, 0.98, 0.5), Vector3(ex + sx * 0.005, y0 + 1.55, z - 0.27))
				k.box(M.glass, Vector3(0.08, 0.98, 0.5), Vector3(ex + sx * 0.005, y0 + 1.55, z + 0.27))
				k.box(M.steel_light, Vector3(0.22, 0.04, 1.3), Vector3(ex + sx * 0.1, y0 + 0.98, z))
				kl.box(lit, Vector3(0.02, 0.9, 1.0), Vector3(ex + sx * 0.05, y0 + 1.55, z))                    # тёплый свет в окне ночью
				k.box(M.white, Vector3(0.28, 0.45, 0.7), Vector3(ex + sx * 0.16, y0 + 2.25, z + 0.55))      # наружный блок кондиционера
		k.box(corr, Vector3(CAMP_W, MOD_H, wl), Vector3(wx, y0 + MOD_H * 0.5, cz1 + wl * 0.5))''','''				var rx: float = wx + sx * off
				_room("room_living", Vector3(rx, _gy(rx, z), z), PI if sx < 0.0 else 0.0)        # дверь — в коридор крыла, окно — наружу
				var ex: float = wx + sx * (off + MOD_L * 0.5 + 0.03)
				k.box(M.white, Vector3(0.28, 0.45, 0.7), Vector3(ex + sx * 0.16, y0 + 2.25, z + 0.55))      # наружный блок кондиционера
		_corridor(Vector3(wx, y0, cz1 + wl * 0.5), wl, CAMP_W, true, [])''')
R('''	k.build(self); _flush_mm()''','''	k.build(self); _flush_mm(); _flush_rooms()''')
# 3) выход: проём в торце коридора, дверь на петлях, крыльцо
R('''	var c := p + dir * 1.2
	k.box(_mat(Color(0.85, 0.86, 0.88), 0.6), Vector3(3.0, MOD_H, 2.4), c + Vector3(0, MOD_H * 0.5, 0), rot)               # тамбур
	k.box(M.dark_grey, Vector3(1.2, 2.1, 0.06), c + dir * 1.22 + Vector3(0, 1.05, 0), rot)                                    # дверь
	k.box(M.glass, Vector3(0.5, 0.7, 0.07), c + dir * 1.23 + Vector3(0, 1.5, 0), rot)''','''	var c := p - dir * 1.2
	_exit_door(p + Vector3(0, 0.01, 0), dir)                                                                                    # дверь выхода (открывается)''')
# 4) новые функции
R('''## Городок «Ш» — единое модульное здание''','''## Санитарный блок (перекладина «Ш»): чередование модулей — туалеты и душевые раздельно для мужчин и женщин, прачечная
const BAR_ROOMS := ["room_wc_m", "room_shower_m", "room_shower_m", "room_wc_m", "room_wc_f", "room_shower_f", "room_laundry"]
var _rooms := []          # [модель, Transform3D] — для коллизий, обстановки, дверей и света
static var _shape_cache := {}
static var _int_cache := {}

## Комната-модуль городка: оболочка — в общий MultiMesh; обстановка, двери, свет и коллизия — отдельно (см. _flush_rooms)
func _room(model: String, gpos: Vector3, rot_y: float) -> void:
	if not ResourceLoader.exists(BLD + model + ".glb"): return
	if not _mm.has(model): _mm[model] = []
	var xf := Transform3D(Basis(Vector3.UP, rot_y), gpos)
	_mm[model].append(xf); _rooms.append([model, xf])

func _flush_rooms() -> void:
	var sb := StaticBody3D.new(); sb.name = "CampRooms"; add_child(sb)
	for r in _rooms:
		var model: String = r[0]; var xf: Transform3D = r[1]
		if not _shape_cache.has(model):
			_shape_cache[model] = GlbModel.load_merged(BLD + model + ".glb").mesh.create_trimesh_shape()
			var ip := BLD + model + "_int.glb"
			_int_cache[model] = GlbModel.load_merged(ip).mesh if ResourceLoader.exists(ip) else null
			if _int_cache[model] != null:
				TexLib.apply_mesh(_int_cache[model]); _shape_cache[model + "_int"] = _int_cache[model].create_trimesh_shape()
		var cs := CollisionShape3D.new(); cs.shape = _shape_cache[model]; cs.transform = xf; sb.add_child(cs)
		if _int_cache[model] != null:
			var mi := MeshInstance3D.new(); mi.mesh = _int_cache[model]; mi.transform = xf
			mi.visibility_range_end = 30.0; mi.visibility_range_end_margin = 3.0      # обстановку видно только вблизи
			add_child(mi)
			var ci := CollisionShape3D.new(); ci.shape = _shape_cache[model + "_int"]; ci.transform = xf; sb.add_child(ci)
		_doors(model, xf.origin, xf.basis.get_euler().y)
		_lights(model, xf.origin, xf.basis.get_euler().y, 22.0)
	_rooms.clear()

## Полый коридор городка: пол (линолеум), потолок, светильники; продольные стены — торцы комнат с дверями.
## along_z — коридор вдоль z (крыло) или вдоль x (перекладина: северная стена с окнами и проёмами в крылья opens=[[x0,x1],…])
func _corridor(c: Vector3, length: float, width: float, along_z: bool, opens: Array) -> void:
	var k := Kit.new()
	var fl: Material = TexLib.mat("lino_old"); var wl: Material = TexLib.mat("plaster_paint"); var ce: Material = TexLib.mat("plaster")
	var sz := Vector3(width, 0.04, length) if along_z else Vector3(length, 0.04, width)
	var y0 := c.y
	k.box(fl, sz, Vector3(c.x, y0 - 0.01, c.z)); k.box(ce, sz, Vector3(c.x, y0 + 2.22, c.z))
	var cb := StaticBody3D.new(); add_child(cb)
	var col := func(size: Vector3, pos: Vector3) -> void:
		var s2 := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = size; s2.shape = b; s2.position = pos; cb.add_child(s2)
	col.call(Vector3(sz.x, 0.1, sz.z), Vector3(c.x, y0 - 0.06, c.z))
	if not along_z:
		# северная стена перекладины: окна между крыльями, проёмы в коридоры крыльев
		var zn := c.z + width * 0.5
		var x0 := c.x - length * 0.5; var segs := []; var a := x0
		var srt := opens.duplicate(); srt.sort_custom(func(p, q): return p[0] < q[0])
		for op in srt: segs.append([a, op[0]]); a = op[1]
		segs.append([a, c.x + length * 0.5])
		for sgm in segs:
			var L2: float = sgm[1] - sgm[0]; var xm: float = (sgm[0] + sgm[1]) * 0.5
			k.box(wl, Vector3(L2, 2.22, 0.1), Vector3(xm, y0 + 1.1, zn + 0.05)); col.call(Vector3(L2, 2.3, 0.12), Vector3(xm, y0 + 1.15, zn + 0.05))
			var nwin := int(L2 / 6.0)
			for i in nwin:
				var wx2 := sgm[0] + L2 * (i + 0.5) / nwin
				k.box(M.glass, Vector3(1.0, 0.8, 0.02), Vector3(wx2, y0 + 1.45, zn + 0.11)); k.box(M.white, Vector3(1.1, 0.05, 0.16), Vector3(wx2, y0 + 1.03, zn + 0.03))
		for sx in [-1.0, 1.0]:      # торцы перекладины — с проёмом выхода
			var xe := c.x + sx * length * 0.5
			for zz in [[c.z - width * 0.5, c.z - 0.65], [c.z + 0.65, c.z + width * 0.5]]:
				var w2: float = zz[1] - zz[0]
				k.box(wl, Vector3(0.1, 2.22, w2), Vector3(xe, y0 + 1.1, (zz[0] + zz[1]) * 0.5)); col.call(Vector3(0.12, 2.3, w2), Vector3(xe, y0 + 1.15, (zz[0] + zz[1]) * 0.5))
			k.box(wl, Vector3(0.1, 0.12, 1.3), Vector3(xe, y0 + 2.16, c.z))
	else:
		var ze := c.z + length * 0.5     # дальний торец крыла — проём выхода
		for xx in [[c.x - width * 0.5, c.x - 0.65], [c.x + 0.65, c.x + width * 0.5]]:
			var w3: float = xx[1] - xx[0]
			k.box(wl, Vector3(w3, 2.22, 0.1), Vector3((xx[0] + xx[1]) * 0.5, y0 + 1.1, ze)); col.call(Vector3(w3, 2.3, 0.12), Vector3((xx[0] + xx[1]) * 0.5, y0 + 1.15, ze))
		k.box(wl, Vector3(1.3, 0.12, 0.1), Vector3(c.x, y0 + 2.16, ze))
	# светильники (панели) и точечный свет — группами по 12 м, включаются вблизи
	var n := int(length / 4.0)
	var groups := {}
	for i in n:
		var t := -length * 0.5 + length * (i + 0.5) / n
		var lp := Vector3(c.x, y0 + 2.19, c.z + t) if along_z else Vector3(c.x + t, y0 + 2.19, c.z)
		k.box(M.light, Vector3(0.6, 0.03, 0.6), lp)
		var gk := int((t + length * 0.5) / 12.0)
		if not groups.has(gk):
			var il := InteriorLights.new(); il.radius = 25.0; il.position = lp; add_child(il); groups[gk] = il
		var o := OmniLight3D.new(); o.position = lp - (groups[gk] as Node3D).position - Vector3(0, 0.08, 0)
		o.light_color = Color(1.0, 0.96, 0.88); o.light_energy = 0.8; o.omni_range = 4.5; o.shadow_enabled = false
		groups[gk].add_child(o)
	k.build(self)

## Дверь выхода из коридора городка (полотно с остеклением на петлях, открывается от подошедшего)
func _exit_door(p: Vector3, dir: Vector3) -> void:
	var side := Vector3(-dir.z, 0, dir.x)
	var leaf := MeshInstance3D.new(); var am := ArrayMesh.new()
	var kk := Kit.new()
	kk.box(M.dark_grey, Vector3(1.18, 2.08, 0.05), Vector3(0.6, 1.04, 0)); kk.box(M.glass, Vector3(0.5, 0.7, 0.06), Vector3(0.6, 1.5, 0))
	kk.box(M.steel_light, Vector3(0.03, 0.3, 0.1), Vector3(1.05, 1.0, 0))
	var holder := Node3D.new(); kk.build(holder)
	var d := AutoDoor.new()
	d.transform = Transform3D(Basis(Vector3.UP, atan2(side.x, side.z) - PI / 2.0), p - side * 0.6)
	add_child(d)
	for ch in holder.get_children():
		if ch is MeshInstance3D:
			holder.remove_child(ch); d.add_child(ch); d.setup(ch); break
	holder.queue_free()

## Городок «Ш» — единое модульное здание''')
# 5) свет: радиус включения
R('''func _lights(name: String, pos: Vector3, rot_y: float) -> void:''','''func _lights(name: String, pos: Vector3, rot_y: float, radius := 60.0) -> void:''')
R('''	var il := InteriorLights.new(); il.name = name + "_lights"; il.position = pos; il.rotation.y = rot_y; add_child(il)''','''	var il := InteriorLights.new(); il.radius = radius; il.position = pos; il.rotation.y = rot_y; add_child(il)''')
open(p,'w').write(s); print("OK")
