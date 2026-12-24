class_name ScatterLayer
extends RefCounted
## Слой растений или камней вокруг камеры: участки MultiMesh переставляются вслед за ней. Экземпляры идут равномерной последовательностью (R2), порядковый номер —
## порог густоты: растёт тот, чей порог ниже густоты места. Поэтому на участке достаточно нарисовать первые «густота × число» — остальные не тратят видеокарту.
const STEPS := 12
var cell: float
var n: int
var rad: float
var K: int
var mat: ShaderMaterial
var chan := 0               # канал VegMap
var extra := -1             # добавочный канал (мелкие камни на голом грунте)
var extra_k := 0.0
var base := 0.0              # наименьшая густота: слой есть и там, где карта пуста (дорога)
var mms := []               # [вариант сетки][ступень]
var mi: Array[MultiMeshInstance3D] = []
var at := Vector2i(99999, 0)
var tris := 0
var _lv := {}

func _init(host: Node3D, A: Dictionary, meshes: Array, m: ShaderMaterial, ch: int, shadow := false) -> void:
	cell = A.cell; n = A.n; rad = A.ring.w; K = int(ceil(2.0 * rad / cell)) + 1; mat = m; chan = ch; m.set_shader_parameter("ring", A.ring); m.set_shader_parameter("inv_n", 1.0 / n); var buf := PackedFloat32Array(); buf.resize(n * 12); var r := RandomNumberGenerator.new(); r.seed = 9001 + n
	for k in n: var o := k * 12; buf[o] = 1.0; buf[o + 5] = 1.0; buf[o + 10] = 1.0; buf[o + 3] = lerpf(fposmod(0.5 + (k + 1) * 0.7548776662466927, 1.0), r.randf(), 0.5 if k % 3 > 0 else 1.0) * cell; buf[o + 11] = lerpf(fposmod(0.5 + (k + 1) * 0.5698402909980532, 1.0), r.randf(), 0.5 if k % 3 > 0 else 1.0) * cell
	for q: Mesh in meshes:
		var L := []
		for s in STEPS:
			var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = q; var c := ceili(n * (s + 1.0) / STEPS); mm.instance_count = c; mm.buffer = buf.slice(0, c * 12); L.append(mm)
		mms.append(L); tris = maxi(q.surface_get_array_index_len(0), q.surface_get_array_len(0)) / 3 * int(PI * rad * rad / (cell * cell) * n)
	for k in K * K:
		var o := MultiMeshInstance3D.new(); o.material_override = m; o.visible = false; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		o.custom_aabb = AABB(Vector3(-2.0, -cell * 0.8 - 3.0, -2.0), Vector3(cell + 4.0, cell * 1.6 + 8.0, cell + 4.0)); host.add_child(o); mi.append(o)

func tick(T: Terrain, c: Vector3, on: bool) -> void:
	var V := VegMap.get_me(); if V == null or not V.ready_: return
	var to := Vector2i(int(floor(c.x / (cell * 0.5))), int(floor(c.z / (cell * 0.5)))) if on else Vector2i(88888, 0)
	if to == at: return
	at = to; var bx := int(floor((c.x - rad) / cell)); var bz := int(floor((c.z - rad) / cell)); if _lv.size() > 6000: _lv.clear()
	for j in K:
		for i in K:
			var o := mi[j * K + i]; if not on: o.visible = false; continue
			var ix := bx + posmod(i - bx, K); var iz := bz + posmod(j - bz, K); var x := ix * cell; var z := iz * cell; var dx := maxf(maxf(x - c.x, c.x - x - cell), 0.0); var dz := maxf(maxf(z - c.z, c.z - z - cell), 0.0)
			var see: bool = dx * dx + dz * dz < (rad + 2.0) * (rad + 2.0) and maxf(absf(x + cell * 0.5), absf(z + cell * 0.5)) < 1000.0 + cell * 0.5; if not see: o.visible = false; continue
			var key := Vector2i(ix, iz)
			if not _lv.has(key): var d := V.most(chan, x, z, cell); d += V.most(extra, x, z, cell) * extra_k if extra >= 0 else 0.0; d = maxf(d, base); _lv[key] = 0 if d < 0.012 else clampi(ceili(d * STEPS), 1, STEPS)
			var lv: int = _lv[key]; o.visible = lv > 0
			if lv > 0: o.multimesh = mms[posmod(ix + iz * 2, mms.size())][lv - 1]; o.position = Vector3(x, T.height_at(x + cell * 0.5, z + cell * 0.5), z)
