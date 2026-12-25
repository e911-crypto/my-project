class_name AirVolume
extends RefCounted
## Объёмный воздух (volumetric fog Forward+): в тумане, дожде, снеге и ночной пыли видны лучи фар, фонарей и прожекторов, а утром — солнца между постройками.
## Тени в луче — настоящие: туман берёт карты теней ламп. Общая дымка до горизонта остаётся за обычным туманом; здесь — только её доля в первых 150 м,
## чтобы воздух не считался дважды. В ясный день выключен: луч там не виден, а время кадра тратится. Доли и ночная запылённость — ОЦЕНКА.
const LEN := 150.0
static var _set := false
## total — плотность обычного тумана, 1/м; возвращает то, что остаётся ему после объёмной доли
static func step(env: Environment, F: WeatherFront, daylight: float, total: float) -> float:
	var hud = G.world.get("hud") if G.world != null else null; var q := 2 if hud == null else int(hud.settings.gfx); var shoot: bool = G.world != null and G.world.args.has("seasons")
	var haze := 0.45 * F.fog + F.rain * 0.000016 + F.snow * 0.00025 + 0.00055 * (1.0 - smoothstep(0.05, 0.5, daylight)); var on := q >= 1 and haze > 0.0004
	if env.volumetric_fog_enabled != on: env.volumetric_fog_enabled = on
	if not on: return total
	if not _set:
		_set = true; env.volumetric_fog_length = LEN; env.volumetric_fog_detail_spread = 1.8; env.volumetric_fog_anisotropy = 0.55; env.volumetric_fog_albedo = Color(0.93, 0.94, 0.95); env.volumetric_fog_emission_energy = 0.0
		env.volumetric_fog_gi_inject = 0.0; env.volumetric_fog_ambient_inject = 1.0; env.volumetric_fog_sky_affect = 0.0; env.volumetric_fog_temporal_reprojection_enabled = not shoot      # в одиночном снимке накапливать не из чего
	env.volumetric_fog_density = minf(haze, 0.03); return maxf(total - 0.45 * F.fog, 0.0001)
