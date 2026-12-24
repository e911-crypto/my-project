class_name SteppeRocks
extends Node3D
## Скальные выходы на сопках: плиты и глыбы коренной породы по гребням и крутым склонам — там, где размыв снял почву (LandData.rock).
func setup(T: Terrain) -> void:
	name = "SteppeRocks"; if T.land == null or T.land.rock.is_empty(): return
	var r := RandomNumberGenerator.new(); r.seed = 4117; var D := {}; var nz := FastNoiseLite.new(); nz.seed = 77; nz.frequency = 0.03; var N := T.n; var H := T.h; var K := T.land.rock; var cnt := 0
	for j in range(4, N - 4, 2):
		for i in range(4, N - 4, 2):
			var k := j * N + i; if T.zone[k] != 0 or K[k] < 95 or TownGround.zone(Layout.WORLD_MIN + i * 2.0, Layout.WORLD_MIN + j * 2.0): continue
			var g := K[k] / 255.0; var cl := nz.get_noise_2d(i * 2.0, j * 2.0) * 1.5 + 0.1                              # выходы — гнёздами, а не ровным слоем
			if r.randf() > g * g * clampf(cl, 0.012, 0.8) * 0.75: continue
			var x := Layout.WORLD_MIN + i * 2.0 + r.randf_range(-2, 2); var z := Layout.WORLD_MIN + j * 2.0 + r.randf_range(-2, 2); var tint := Color(0.86, 0.84, 0.80).lerp(Color(0.72, 0.70, 0.66), r.randf())
			var sz := 0.5 + 2.3 * pow(r.randf(), 2.2) * clampf(cl + 0.5, 0.4, 1.0); RoadSide.stone(self, D, r, Vector3(x, T.height_at(x, z) - sz * 0.32, z), sz, tint); cnt += 1
			for q in r.randi() % 4:
				var a := r.randf() * TAU; var d := r.randf_range(0.6, 3.2); var xx := x + cos(a) * d; var zz := z + sin(a) * d; var s2 := 0.15 + 0.7 * pow(r.randf(), 1.8); RoadSide.stone(self, D, r, Vector3(xx, T.height_at(xx, zz) - s2 * 0.2, zz), s2, tint); cnt += 1
	var s := RoadSide.flush(self, D); print("степь: скальных выходов ", cnt, " в ", s.y, " участках")
