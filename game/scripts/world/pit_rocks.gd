class_name PitRocks
extends Node3D
## Осыпи карьера: крупные обломки и мелочь у подошвы уступов (скатываются с откоса, крупные — дальше от стены).
## Рабочие площадки забоев и дороги свободны. Камни стоят на рельефе, видны до 800 м (мелкие — до 330 и 150 м).

func setup(T: Terrain) -> void:
	name = "PitRocks"; PitTracks.lay(T); var side: RoadSide = G.world.roads.side; var B := Layout.PIT_BOX; var r := RandomNumberGenerator.new(); r.seed = 909; var D := {}
	var nz := FastNoiseLite.new(); nz.seed = 31; nz.frequency = 0.045; var F := []; for f: Dictionary in Layout.faces().values(): F.append(Vector2(f.E.x, f.E.z))
	var i0 := int((B.x0 - Layout.WORLD_MIN) * 0.5) + 4; var i1 := int((B.x1 - Layout.WORLD_MIN) * 0.5) - 4; var j0 := int((B.z0 - Layout.WORLD_MIN) * 0.5) + 4; var j1 := int((B.z1 - Layout.WORLD_MIN) * 0.5) - 4
	var H := T.h; var Z := T.zone; var N := T.n; var n1 := 0
	for j in range(j0, j1):
		for i in range(i0, i1):
			var k := j * N + i
			if Z[k] != 1: continue
			var y := H[k]; var gx := (H[k + 1] - H[k - 1]) * 0.25; var gz := (H[k + N] - H[k - N]) * 0.25; var g := sqrt(gx * gx + gz * gz)
			var up := maxf(maxf(H[k + 3], H[k - 3]), maxf(H[k + 3 * N], H[k - 3 * N])) - y                      # перепад на 6 м вверх
			var toe := g < 0.55 and up > 3.2
			if not toe: continue                                                           # на самих откосах обломки не держатся
			var fan := clampf(nz.get_noise_2d(i * 2.0, j * 2.0) * 1.6 + 0.45, 0.05, 1.0); var p := fan * 0.85
			if r.randf() > p: continue
			var x := Layout.WORLD_MIN + i * 2.0 + r.randf_range(-1.0, 1.0); var z := Layout.WORLD_MIN + j * 2.0 + r.randf_range(-1.0, 1.0)
			if side.sd_at(x, z) < 2.0: continue
			var busy := false; for f: Vector2 in F: if f.distance_squared_to(Vector2(x, z)) < 3000.0: busy = true
			if busy: continue
			var c := T.maps.color_at(x, z); var tint := Color.WHITE.lerp(Color(c.r, c.g, c.b) / maxf(c.get_luminance(), 0.1), 0.5)
			var sz := 0.35 + 1.5 * pow(r.randf(), 2.6)
			RoadSide.stone(self, D, r, Vector3(x, T.height_at(x, z) - sz * (0.10 + g * 0.35), z), sz, tint); n1 += 1
			if toe:
				for q in 3 + r.randi() % 4:
					var a := r.randf() * TAU; var d := r.randf_range(0.5, 2.2); var xx := x + cos(a) * d; var zz := z + sin(a) * d
					RoadSide.stone(self, D, r, Vector3(xx, T.height_at(xx, zz), zz), 0.08 + 0.34 * pow(r.randf(), 1.8), tint); n1 += 1
	PitTracks.heaps(self, T, D, r)
	var s := RoadSide.flush(self, D); print("карьер: обломков у подошвы уступов — ", n1, " в ", s.y, " участках")
