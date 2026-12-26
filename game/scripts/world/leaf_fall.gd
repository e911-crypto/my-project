class_name LeafFall
extends Node3D
## Листопад: лист желтеет, сохнет, отрывается — и остаётся лежать. Сколько листьев ушло из крон, столько прибавилось на земле; ветер переносит их, у бордюров, стен, изгороди и ограды
## они скапливаются, мокрые прилипают, на проезжей части сдвигаются к краям и мнутся. Зимой лежат под снегом, к весне истлевают — после таяния их нет.

const X0 := 88.0; const Z0 := 82.0; const NX := 165; const NZ := 85; const C := 2.0      # сетка 2 м
const LEAVES := 60000.0                                                                    # листьев на дереве масштаба 1 (как в модели)
static var me: LeafFall = null
var T: Terrain; var tg: TownGround; var lay := PackedFloat32Array(); var stop := PackedFloat32Array(); var road := PackedByteArray(); var tex: ImageTexture; var share := 0.0; var doy := -1.0; var drift := Vector2.ZERO; var mats: Array[ShaderMaterial] = []; var _min := -1.0; var _acc := 0.0; var _dirty := true; var _tr: Array = []; var _air_n := 0.0
var rng := RandomNumberGenerator.new()

static func ensure(t: Terrain, g: TownGround) -> void:
	if me != null and is_instance_valid(me): return
	me = LeafFall.new(); me.name = "LeafFall"; G.world.add_child(me); me._setup(t, g)

## Доля опавших листьев по дню года: с конца сентября по середину ноября, в середине — быстрее
static func fallen(d: float) -> float:
	if d < 262.0: return 0.0
	return smoothstep(262.0, 318.0, d)
static func yellow(d: float) -> float: return smoothstep(238.0, 290.0, d)

func _setup(t: Terrain, g: TownGround) -> void:
	T = t; tg = g; rng.seed = 911; var t0 := Time.get_ticks_msec(); lay.resize(NX * NZ); stop.resize(NX * NZ); road.resize(NX * NZ)
	for j in NZ: for i in NX:
		var x := X0 + (i + 0.5) * C; var z := Z0 + (j + 0.5) * C; var k := TownGround.kind_at(x, z); stop[j * NX + i] = 1.0 if k == TownGround.HOUSE else 0.0; road[j * NX + i] = 1 if (k == 0 and tg.R.lift_at(x, z) > 0.0) else 0
	for h: Array in TownGreen.me.hedges: var i := int((h[0] - X0) / C); var j := int((h[1] - Z0) / C); if i >= 0 and j >= 0 and i < NX and j < NZ: stop[j * NX + i] = maxf(stop[j * NX + i], 0.85)
	for q: Array in TownGreen.me.trees: _tr.append([Vector2(q[0], q[1]), float(q[3]) * (1.0 if q[2] == 0 else 0.82)])
	var im := Image.create(NX, NZ, false, Image.FORMAT_L8); tex = ImageTexture.create_from_image(im); _maps()
	var L := TownGreen.lib("litter.glb"); var card := _card(L["leaf_0"])
	for r: Array in [[24.0, 60000, Vector2(-5.0, 11.0), 1.0, L["leaf_1"]], [72.0, 60000, Vector2(9.0, 34.0), 1.9, card], [200.0, 60000, Vector2(31.0, 98.0), 4.2, card]]:
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/leaf_carpet.gdshader"); T.maps.bind(m); m.set_shader_parameter("tx_d", load("res://assets/textures/plants/leaf_a_d.png")); m.set_shader_parameter("tx_n", load("res://assets/textures/plants/leaf_a_n.jpg"))
		for q: Array in [["lay_map", tex], ["near_map", _near], ["hgt_map", _hgt], ["size", r[0]], ["total", float(r[1])], ["ring", r[2]], ["grow", r[3]], ["mesh_h", (r[4] as Mesh).get_aabb().size.y], ["win", Vector4(X0, Z0, NX * C, NZ * C)]]: m.set_shader_parameter(q[0], q[1])
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = r[4]; mm.instance_count = int(r[1]); var bf := PackedFloat32Array(); bf.resize(int(r[1]) * 12)
		for i in int(r[1]): bf[i * 12] = 1.0; bf[i * 12 + 5] = 1.0; bf[i * 12 + 10] = 1.0
		mm.buffer = bf; var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = m; mi.custom_aabb = AABB(Vector3(X0, -80, Z0), Vector3(NX * C, 160, NZ * C)); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if r[0] < 30.0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.visible = false; add_child(mi); mats.append(m)
		if r[0] < 30.0: _leaf_shadow(mi, m)
	jump(_day()); print("листопад: деревьев ", _tr.size(), ", на земле ", int(total()), " листьев, ", Time.get_ticks_msec() - t0, " мс")
## Своя тень у листьев ближнего кольца: тот же шейдер ковра, ветка PSHADOW (проекция на покрытие вдоль солнца)
func _leaf_shadow(mi: MultiMeshInstance3D, src: ShaderMaterial) -> void:
	var sh := Shader.new(); sh.code = "#define PSHADOW\n" + src.shader.code
	var sm := ShaderMaterial.new(); sm.shader = sh; T.maps.bind(sm)
	for u: Dictionary in src.shader.get_shader_uniform_list():
		var val: Variant = src.get_shader_parameter(u.name)
		if val != null: sm.set_shader_parameter(u.name, val)
	var s := MultiMeshInstance3D.new(); s.multimesh = mi.multimesh; s.material_override = sm; s.custom_aabb = mi.custom_aabb
	s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; s.set_meta("rt", false); mi.add_child(s)
	mats.append(sm); ParticleShadows.register(sm, s)

func _card(src: Mesh) -> ArrayMesh:      # дальний лист — та же вырезка листа двумя треугольниками
	var A := src.surface_get_arrays(0); var v: PackedVector3Array = A[Mesh.ARRAY_VERTEX]; var u: PackedVector2Array = A[Mesh.ARRAY_TEX_UV]; var bb := AABB(v[0], Vector3.ZERO); for p in v: bb = bb.expand(p)
	var o := [Vector3(bb.position.x, 0, bb.position.z), Vector3(bb.end.x, 0, bb.position.z), Vector3(bb.end.x, 0, bb.end.z), Vector3(bb.position.x, 0, bb.end.z)]; var uv := PackedVector2Array(); for c: Vector3 in o:
		var bi := 0; var bd := 1e9; for i in v.size(): var d := Vector2(v[i].x - c.x, v[i].z - c.z).length_squared(); if d < bd: bd = d; bi = i
		uv.append(u[bi])
	var M := []; M.resize(Mesh.ARRAY_MAX); M[Mesh.ARRAY_VERTEX] = PackedVector3Array(o); M[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP]); M[Mesh.ARRAY_TANGENT] = PackedFloat32Array([1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1]); M[Mesh.ARRAY_TEX_UV] = uv; M[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3]); var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, M); return am

var _near: ImageTexture; var _hgt: ImageTexture
func _maps() -> void:
	var w := 660; var h := 340; var cb: Image = (tg.mt[0].get_shader_parameter("curb_map") as Texture2D).get_image(); var nb := PackedByteArray(); nb.resize(w * h * 2); var hb := PackedFloat32Array(); hb.resize(w * h); var wall := PackedByteArray(); wall.resize(w * h)
	for j in h: for i in w: if TownGround.kind_at(X0 + (i + 0.5) * 0.5, Z0 + (j + 0.5) * 0.5) == TownGround.HOUSE: wall[j * w + i] = 1
	for q: Array in TownGreen.me.hedges: var i := int((q[0] - X0) * 2.0); var j := int((q[1] - Z0) * 2.0); if i >= 0 and j >= 0 and i < w and j < h: wall[j * w + i] = 1
	for j in h: for i in w:
		var x := X0 + (i + 0.5) * 0.5; var z := Z0 + (j + 0.5) * 0.5; var o := j * w + i; hb[o] = tg.road_y(x, z); nb[o * 2] = int(255.0 * cb.get_pixel(mini(int((x - 88.0) / 0.3125), 1055), mini(int((z - 82.0) / 0.3125), 543)).r); if wall[o] == 1: continue
		var g := 0.0
		for d: Array in [[1, 1.0], [2, 0.7], [3, 0.4]]: var s: int = d[0]; if wall[mini(j + s, h - 1) * w + i] or wall[maxi(j - s, 0) * w + i] or wall[j * w + mini(i + s, w - 1)] or wall[j * w + maxi(i - s, 0)]: g = d[1]; break
		nb[o * 2 + 1] = int(255.0 * g)
	_near = ImageTexture.create_from_image(Image.create_from_data(w, h, false, Image.FORMAT_RG8, nb)); _hgt = ImageTexture.create_from_image(Image.create_from_data(w, h, false, Image.FORMAT_RF, hb.to_byte_array()))

func _day() -> float: var d := G.date(); return d.month * 30.4 + d.day + G.hour_f() / 24.0
func total() -> float:
	var s := 0.0
	for v in lay: s += v
	return s * C * C
## Листья одного отрезка времени: опали под кронами и по ветру от них
func _drop(ds: float, w: Vector2) -> void:
	if ds <= 0.0: return
	for q: Array in _tr:
		var n: float = LEAVES * q[1] * q[1] * ds; var p: Vector2 = q[0] + w * 0.55; var R: float = 3.2 * q[1] + w.length() * 0.35; var ii := []; var sm := 0.0
		for j in range(int((p.y - R - Z0) / C), int((p.y + R - Z0) / C) + 1): for i in range(int((p.x - R - X0) / C), int((p.x + R - X0) / C) + 1):
			if i < 0 or j < 0 or i >= NX or j >= NZ or stop[j * NX + i] > 0.9: continue
			var d := Vector2(X0 + (i + 0.5) * C, Z0 + (j + 0.5) * C).distance_to(p) / R; if d < 1.15: var k := exp(-d * d * 1.8); ii.append([j * NX + i, k]); sm += k
		for e: Array in ii: lay[e[0]] += n * e[1] / sm / (C * C)
## Перенос ветром: w — скорость, м/с; wet — сырость; h — часы
func _blow(w: Vector2, wet: float, h: float) -> void:
	var U := w.length(); var k := clampf(pow(maxf(U - 2.6, 0.0), 1.5) * 0.035 * h * (1.0 - 0.93 * wet), 0.0, 0.42); var fx := k * absf(w.x) / maxf(U, 0.01); var fz := k * absf(w.y) / maxf(U, 0.01); var sx := 1 if w.x > 0.0 else -1; var sz := 1 if w.y > 0.0 else -1; var o := lay.duplicate()
	for j in NZ: for i in NX:
		var c := j * NX + i; var v := o[c]; if v < 0.05: continue
		if fx > 0.0: var i2 := i + sx; if i2 < 0 or i2 >= NX: lay[c] -= v * fx * 0.5
		if fx > 0.0 and i + sx >= 0 and i + sx < NX: var t := c + sx; var q := v * fx * (1.0 - stop[t]) * (0.35 if road[c] and not road[t] else 1.0) * clampf(1.0 - o[t] / 420.0, 0.0, 1.0); lay[c] -= q; lay[t] += q
		if fz > 0.0 and j + sz >= 0 and j + sz < NZ: var t := c + sz * NX; var q := v * fz * (1.0 - stop[t]) * (0.35 if road[c] and not road[t] else 1.0) * clampf(1.0 - o[t] / 420.0, 0.0, 1.0); lay[c] -= q; lay[t] += q
		if road[c]:      # колёса сгоняют к краю и мнут
			var out_ := v * minf(0.02 * h, 0.3); for s: int in [-NX, NX, -1, 1]: var t := c + s; if t >= 0 and t < lay.size() and not road[t]: lay[c] -= out_ * 0.4; lay[t] += out_ * 0.35
func _rot(h: float, d: float) -> void:
	var k := exp(-h / 24.0 * (0.12 if d > 40.0 and d < 200.0 else 0.0025)); if d > 78.0 and d < 200.0: k = 0.0      # под снегом слёживаются и тлеют; к апрелю чисто
	for i in lay.size(): lay[i] *= k
## Сразу к дате: осень проходит шагами по три дня с ветром своего дня
func jump(d: float) -> void:
	lay.fill(0.0); doy = d; share = fallen(d) if d >= 262.0 else (1.0 if d < 105.0 else 0.0)
	if d >= 262.0 or d < 78.0:
		var r := RandomNumberGenerator.new(); r.seed = 7; var a := 262.0; var e := d if d >= 262.0 else 335.0
		while a < e:
			var b := minf(a + 3.0, e); var w := Vector2.from_angle(r.randfn(0.4, 0.9)) * r.randf_range(2.0, 8.5); _drop(fallen(b) - fallen(a), w); for q in 2: _blow(w, r.randf() * 0.6, 3.0)
			a = b
		if d < 78.0: _rot((d + 30.0) * 24.0 * 0.5, 50.0)
	_push()
## Листьев на квадратном метре в точке
func amount(x: float, z: float) -> float:
	var i: int = int((x - X0) / C)
	var j: int = int((z - Z0) / C)
	if i < 0 or j < 0 or i >= NX or j >= NZ:
		return 0.0
	return lay[j * NX + i] / 400.0
func _push() -> void:
	var b := PackedByteArray(); b.resize(NX * NZ); for i in lay.size(): b[i] = int(clampf(lay[i] / 400.0, 0.0, 1.0) * 255.0)
	tex.update(Image.create_from_data(NX, NZ, false, Image.FORMAT_L8, b)); _dirty = false; var on := total() > 50.0; for c in get_children(): if c is MultiMeshInstance3D: c.visible = on

func _process(dt: float) -> void:
	var env = G.world.env_ctrl; if env == null: return
	var w := Vector2(env.wind_now.x, env.wind_now.z); var U := w.length(); if U > 2.6: drift += w * dt * 0.10 * pow(clampf((U - 2.6) / 6.0, 0.0, 1.0), 1.5) * (1.0 - 0.95 * env.ground_wet); for m in mats: m.set_shader_parameter("drift", drift)
	var now := _day()      # дату сменили сразу на другое время года (съёмка, загрузка): ковёр пересчитать, не дожидаясь часа
	if absf(now - doy) > 20.0 and absf(now - doy) < 345.0: jump(now); _min = G.minutes; return
	if _min < 0.0: _min = G.minutes
	var h := (G.minutes - _min) / 60.0; if h < 1.0: return
	_min = G.minutes; var d := _day(); if absf(d - doy) > 20.0: jump(d); return
	if d > 200.0: var s := fallen(d); _drop(s - share, w); share = maxf(share, s)
	if total() > 1.0: _blow(w, env.ground_wet, minf(h, 6.0)) if env.snow_cover < 0.03 else null; _rot(h, d)
	doy = d; _push()
func state() -> Dictionary: return {"lay": Marshalls.raw_to_base64(lay.to_byte_array().compress(FileAccess.COMPRESSION_ZSTD)), "share": share, "doy": doy}
func restore(s: Dictionary) -> void:
	var b := Marshalls.base64_to_raw(str(s.get("lay", ""))).decompress(NX * NZ * 4, FileAccess.COMPRESSION_ZSTD).to_float32_array(); if b.size() == lay.size(): lay = b; share = float(s.get("share", 0.0)); doy = float(s.get("doy", _day())); _min = G.minutes; _push()
