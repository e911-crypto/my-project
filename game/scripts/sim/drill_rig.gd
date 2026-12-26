class_name DrillRig
extends AuxVehicle
## Буровой станок Epiroc DML HP (обслуживание и бурение — подрядчик ТОО «Ken Group»): вращательно-ударное бурение взрывных скважин, дизель CAT C27, компрессор высокого давления.
## Наружная модель и кабина — DmlHp (docs/measure/dml_hp.md). Здесь — работа: опоры до грунта, подъём мачты двумя цилиндрами, бурение в два прохода с наращиванием штанги из кассеты, буровая мелочь у устья.

var mast: Node3D
var head: Node3D
var rod: Node3D
var stub: Node3D            # нижняя штанга, оставленная в скважине при наращивании
var carousel: Node3D        # кассета со штангами
var curtain: Node3D
var hoses: MeshInstance3D
var eye: Marker3D           # глаза бурильщика — для вида от первого лица
var jacks: Array = []; var lifts: Array = []; var spare: Array = []; var lamps: Array = []
var lens: StandardMaterial3D; var beacon: StandardMaterial3D
var holes_done := 0
var drilling := false
var plan: float = 13.5       # проектная глубина текущей скважины, м
const FEED := 2.3 / 60.0    # подача при бурении, м/с (ОЦЕНКА: 2,3 м/мин для Ø 250 мм в породе средней крепости)
var _hy := 1e9; var _mx := 1e9; var _p0 := Vector3.INF; var _yaw0 := 0.0; var _bt := 0.0; var _cc := Vector3.ZERO

static func make(no: String) -> DrillRig:
	var d := DrillRig.new()
	d.number = no; d.model_name = "Epiroc DML HP"; d.kind = "drill"; d.kind_name = "Буровой станок"
	d.fuel_cap = 1500.0; d.fuel = 1200.0; d.dims = Vector3(5.4, 4.5, 11.0); d.wheelbase = 4.1; d.priority = 3
	d._build()
	return d

func _build() -> void:
	DmlHp.build(self); _cc = carousel.position; mast.rotation.x = -PI / 2.0; _follow_parts(true)
	_col(Vector3(3.8, 3.4, 9.0), Vector3(0, 1.95, 0.25)); _col(Vector3(0.95, 2.4, 3.4), Vector3(2.95, 2.5, 3.3))
	for q: Array in [[Vector3(1.10, 3.80, 5.25), Vector3(-0.10, -0.55, 1.0), 9.0], [Vector3(2.52, 3.76, 5.25), Vector3(0.20, -0.45, 1.0), 9.0], [Vector3(2.75, 3.70, 3.25), Vector3(1.0, -0.8, -0.1), 6.0]]:
		var s := SpotLight3D.new(); s.position = q[0]; s.basis = Basis.looking_at((q[1] as Vector3).normalized()); s.spot_range = 45.0; s.spot_angle = 48.0; s.light_energy = q[2]; s.light_color = Color(1.0, 0.95, 0.86); s.visible = false; s.distance_fade_enabled = true; s.distance_fade_begin = 260.0; add_child(s); lamps.append(s)
	for q: Array in [[Vector3(0.62, 10.80, 0.30), Vector3(-0.05, -1.0, 0.12), 14.0]]:      # фонарь на верху мачты светит на стол
		var s := SpotLight3D.new(); s.position = q[0]; s.basis = Basis.looking_at((q[1] as Vector3).normalized(), Vector3.BACK); s.spot_range = 30.0; s.spot_angle = 32.0; s.light_energy = q[2]; s.light_color = Color(1.0, 0.95, 0.86); s.visible = false; s.distance_fade_enabled = true; s.distance_fade_begin = 260.0; mast.add_child(s); lamps.append(s)

func _process(dt: float) -> void:
	super(dt); if drilling: rod.rotate_y(-dt * 8.0)      # 76 об/мин
	_follow_parts(); _bt -= dt
	if is_inside_tree() and _bt <= 0.0:
		_bt = 0.5; var e = G.world.env_ctrl if G.world != null else null; var on: bool = e != null and float(e.daylight) < 0.30 and (moving or status != "idle" or drilling or mast.rotation.x > -1.5 or not parked)
		for s: SpotLight3D in lamps: s.visible = on
		lens.emission_energy_multiplier = 6.0 if on else 0.0
	beacon.emission_energy_multiplier = 5.0 if (moving or drilling) and fmod(Time.get_ticks_msec() * 0.001, 1.0) < 0.18 else 0.0

## Гусеницы по пути машины, цилиндры за мачтой, рукава за вращателем
func _follow_parts(force := false) -> void:
	if is_inside_tree():
		var p := global_position; var f := global_transform.basis.z; var y := atan2(f.x, f.z)
		if _p0 != Vector3.INF:
			var d := (p - _p0).dot(f); var w := wrapf(y - _yaw0, -PI, PI)
			if absf(d) < 3.0 and (absf(d) > 1e-4 or absf(w) > 1e-4):
				for i in 2: var q := d - w * (-1.4545 if i == 0 else 1.4545); (tracks[i] as MachineKit.Track).roll(q); (sprockets[i] as Node3D).rotate_x(q / 0.40)
		_p0 = p; _yaw0 = y
	if force or absf(mast.rotation.x - _mx) > 1e-4:
		_mx = mast.rotation.x; curtain.scale.y = lerpf(0.12, 1.0, smoothstep(-0.25, 0.0, _mx))
		for q: Array in lifts:
			var a: Node3D = q[0]; var b: Node3D = q[1]; var bp := mast.transform * b.position; var v := (bp - a.position).normalized(); a.basis = _aim(v); b.basis = mast.basis.inverse() * _aim(-v)
	if force or absf(head.position.y - _hy) > 0.03: _hy = head.position.y; _drape()
static func _aim(z: Vector3) -> Basis: var x := Vector3.RIGHT; var y := z.cross(x).normalized(); return Basis(x, y, z)
## Петля рукавов: от скобы на мачте вниз и вверх к вращателю, длина постоянная
func _drape() -> void:
	var V := PackedVector3Array(); var N := PackedVector3Array(); var I := PackedInt32Array()
	for i in 5:
		var a := Vector3(0.40 - i * 0.027, 4.40, 0.42); var b := Vector3(0.31 - i * 0.030, head.position.y + 0.95, 0.70); var L := 6.55 + i * 0.05; var yb := (a.y + b.y - L) * 0.5; var u := Vector3(b.x - a.x, 0, b.z - a.z); var r := u.length() * 0.5; u = u.normalized(); var c := Vector3((a.x + b.x) * 0.5, yb + r, (a.z + b.z) * 0.5); var P := [a, Vector3(a.x, lerpf(a.y, c.y, 0.5), a.z)]
		for j in 9: var t := PI * j / 8.0; P.append(c - u * r * cos(t) - Vector3(0, r * sin(t), 0))
		P.append(Vector3(b.x, lerpf(c.y, b.y, 0.5), b.z)); P.append(b); var A := MachineKit.tube(P, 0.015 + 0.004 * (i % 3), 7, false); var o := V.size(); V.append_array(A[Mesh.ARRAY_VERTEX]); N.append_array(A[Mesh.ARRAY_NORMAL]); for q: int in A[Mesh.ARRAY_INDEX]: I.append(o + q)
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_INDEX] = I; var m: ArrayMesh = hoses.mesh if hoses.mesh != null else ArrayMesh.new(); m.clear_surfaces(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); hoses.mesh = m

## Опоры: каждая до своего грунта (плита 0,47 м в поднятом положении) или вверх
func _jacks_to(down: bool, t := 7.0) -> void:
	var tw := create_tween().set_parallel(true)
	for j: Node3D in jacks:
		var y := 0.0
		if down: var g := global_transform * Vector3(j.position.x, 0.47, j.position.z); y = clampf(-(g.y - G.world.terrain.height_at(g.x, g.z)), -1.15, 0.0)
		tw.tween_property(j, "position:y", y, t)
	await tw.finished
func _mast_to(a: float, t := 45.0) -> void:
	var tw := create_tween(); tw.tween_property(mast, "rotation:x", a, t).set_trans(Tween.TRANS_SINE); await tw.finished
func _head_to(y: float, v: float) -> void:
	var tw := create_tween(); tw.tween_property(head, "position:y", y, maxf(absf(y - head.position.y) / v, 0.05)); await tw.finished

## Установка на блок: станок на опорах, мачта вверх; между скважинами опоры подняты, мачта стоит
func set_up() -> void:
	status_text = "Подъём мачты"; await _jacks_to(true); await _mast_to(0.0); await _jacks_to(false)
## Перевод в транспортное положение
func stow() -> void:
	await _jacks_to(true); await _mast_to(-PI / 2.0); await _jacks_to(false)

## Одна скважина: опоры, забуривание, первый проход, наращивание штанги, второй проход, подъём и разборка става. Пыль собирает укрытие; часть уходит по ветру, у устья остаётся вал буровой мелочи
func drill_hole(depth_ := 13.5) -> void:
	plan = depth_; status_text = "Бурение скважины №%d (Ø 250 мм, %.1f м)" % [holes_done + 1, depth_]; var depth: float = depth_
	await _jacks_to(true); var y0 := _collar_y(); var touch := y0 + DmlHp.ROD - DmlHp.PIV.y; await _head_to(touch, 0.5); var one := minf(depth, touch - DmlHp.LOW)
	await _bore(touch - one); var rest := depth - one
	if rest > 0.05:
		await _swap(true); await _bore(DmlHp.LOW + DmlHp.ROD - rest); await _head_to(DmlHp.LOW + DmlHp.ROD, 0.45); await _swap(false)
	await _head_to(DmlHp.TOP, 0.45); holes_done += 1
	var c := global_transform * Vector3(0, 0, DmlHp.PIV.z + DmlHp.HOLE); var W := SpillWorld.get_me()
	if W != null: W.pour(Vector3(c.x, 0, c.z), PI * 0.125 * 0.125 * depth * 2650.0, 1.1)
	await _jacks_to(false)
## Глубина забоя: на сколько долото ниже устья, м (вторая штанга добавляет свою длину)
func depth() -> float:
	if absf(mast.rotation.x) > 0.1:
		return 0.0
	var touch: float = _collar_y() + DmlHp.ROD - DmlHp.PIV.y
	if stub.visible:
		return maxf(touch - (head.position.y - DmlHp.ROD), 0.0) if stub.get_parent() == rod else maxf(touch - DmlHp.LOW, 0.0)
	return maxf(touch - head.position.y, 0.0)
func _collar_y() -> float:      # грунт у устья в осях станка
	var c := global_transform * Vector3(0, 0, DmlHp.PIV.z + DmlHp.HOLE); return clampf(G.world.terrain.height_at(c.x, c.z) - c.y, -1.2, 0.6)
func _bore(y: float) -> void:
	drilling = true; var dur := maxf(head.position.y - y, 0.0) / FEED; var tw := create_tween(); tw.tween_property(head, "position:y", y, maxf(dur, 0.05)); var t := 0.0
	while t < dur:
		var c := global_transform * Vector3(0, 0.5, DmlHp.PIV.z + DmlHp.HOLE); G.world.fx.dust(c, 2, 0.8); await get_tree().create_timer(3.0, false).timeout; t += 3.0
	if tw.is_running(): await tw.finished
	drilling = false
## Наращивание (add) или разборка: ключ держит нижнюю штангу, кассета подводит верхнюю
func _swap(add: bool) -> void:
	var tc := _cc + (Vector3(0, 0, DmlHp.HOLE) - Vector3(_cc.x, 0, _cc.z)).normalized() * (Vector2(_cc.x, _cc.z - DmlHp.HOLE).length() - 0.21); var r0: Node3D = spare[0]
	stub.visible = true; rod.visible = false if add else true
	if add:
		await _head_to(DmlHp.TOP, 0.45); await _car(tc); rod.visible = true; r0.visible = false; await _car(_cc); await _head_to(DmlHp.LOW + DmlHp.ROD, 0.25); stub.reparent(rod, false); stub.position = Vector3(0, -DmlHp.ROD, 0); (stub.get_child(0) as Node3D).position = Vector3.ZERO
	else:
		stub.reparent(mast, false); stub.position = Vector3(0, DmlHp.LOW, DmlHp.HOLE); await _head_to(DmlHp.TOP, 0.25); await _car(tc); rod.visible = false; r0.visible = true; await _car(_cc); await _head_to(DmlHp.LOW, 0.45); stub.visible = false; rod.visible = true
func _car(p: Vector3) -> void:
	var tw := create_tween(); tw.tween_property(carousel, "position", p, 9.0).set_trans(Tween.TRANS_SINE); await tw.finished
