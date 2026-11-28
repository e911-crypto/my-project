class_name TerrainTextures
## Процедурные бесшовные текстуры рельефа (генерируются движком): скала с трещинами, грунт/щебень,
## карты нормалей для объёмного освещения.

static func _nt(noise: FastNoiseLite, size: int, normal := false, strength := 4.0) -> NoiseTexture2D:
	var t := NoiseTexture2D.new()
	t.width = size; t.height = size; t.seamless = true; t.noise = noise
	t.generate_mipmaps = true
	if normal:
		t.as_normal_map = true; t.bump_strength = strength
	return t

static func make() -> Dictionary:
	var rock := FastNoiseLite.new()
	rock.noise_type = FastNoiseLite.TYPE_CELLULAR; rock.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	rock.frequency = 0.02; rock.fractal_type = FastNoiseLite.FRACTAL_FBM; rock.fractal_octaves = 3; rock.seed = 3
	var grain := FastNoiseLite.new()
	grain.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH; grain.frequency = 0.03; grain.fractal_octaves = 5; grain.seed = 11
	var pebbles := FastNoiseLite.new()
	pebbles.noise_type = FastNoiseLite.TYPE_CELLULAR; pebbles.cellular_return_type = FastNoiseLite.RETURN_CELL_VALUE
	pebbles.frequency = 0.09; pebbles.seed = 5
	return {
		"tex_rock": _nt(rock, 512), "tex_rock_n": _nt(rock, 512, true, 8.0),
		"tex_grain": _nt(grain, 512), "tex_ground_n": _nt(pebbles, 512, true, 3.0),
		"tex_pebble": _nt(pebbles, 512),
	}
