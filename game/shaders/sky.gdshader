shader_type sky;
// Небо степи: градиент (как у процедурного неба, цвета задаёт EnvironmentCtrl по времени суток и погоде), солнце с ореолом,
// облачный слой и звёзды. Облака — проекция шумовой «кучевки» на плоскость на высоте ~2 км: плотность по погоде
// (ясно — редкие кучевые, снег — сплошная серая пелена), сторона к солнцу освещена, основания темнее, по краям —
// просвет. Смещение облаков ветром задаётся из скрипта (cloud_offset) — небо не пересчитывается каждый кадр без нужды.
render_mode use_debanding;

uniform vec3 top_color : source_color = vec3(0.3, 0.45, 0.72);
uniform vec3 horizon_color : source_color = vec3(0.66, 0.72, 0.8);
uniform vec3 ground_color : source_color = vec3(0.2, 0.2, 0.22);
uniform float curve = 0.12;
uniform float coverage = 0.25;          // 0 — ясно, 1 — сплошная облачность
uniform float daylight = 1.0;
uniform float cloud_dark = 0.0;         // осадки: облака темнее и тяжелее
uniform vec2 cloud_offset = vec2(0.0);

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p, int oct) {
	float v = 0.0; float a = 0.5;
	for (int i = 0; i < 7; i++) {
		if (i >= oct) break;
		v += a * vnoise(p); p = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * p * 2.07 + vec2(1.7, 9.2); a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float el = d.y;
	vec3 col;
	if (el >= 0.0) {
		float c = 1.0 - acos(clamp(el, 0.0, 1.0)) / (PI * 0.5);               // угол над горизонтом 0..1 (как у процедурного неба)
		col = mix(horizon_color, top_color, clamp(1.0 - pow(1.0 - c, 1.0 / max(curve, 0.02)), 0.0, 1.0));
	} else {
		col = mix(horizon_color * 0.85, ground_color, clamp(-el * 6.0, 0.0, 1.0));
	}
	vec3 sun_dir = LIGHT0_ENABLED ? LIGHT0_DIRECTION : vec3(0.0, 1.0, 0.0);
	vec3 sun_col = LIGHT0_ENABLED ? LIGHT0_COLOR : vec3(1.0);
	float sd = dot(d, sun_dir);
	// рассеяние у солнца и подсветка горизонта на восходе/закате
	float low = 1.0 - smoothstep(0.0, 0.35, sun_dir.y);
	col += sun_col * pow(max(sd, 0.0), 8.0) * 0.25 * daylight;
	col += sun_col * vec3(1.0, 0.55, 0.3) * pow(max(sd, 0.0), 3.0) * low * 0.35 * smoothstep(-0.05, 0.1, el) * (1.0 - smoothstep(0.0, 0.35, el));
	float dens = 0.0;
	if (el > 0.0) {
		// облачный слой: проекция на плоскость (у горизонта — мельче и плотнее, как в перспективе)
		vec2 uv = d.xz / (el + 0.06) * 0.55 + cloud_offset;
		int oct = AT_CUBEMAP_PASS ? 4 : 6;
		float n = fbm(uv, oct);
		float cov = clamp(coverage, 0.0, 1.0);
		dens = smoothstep(1.0 - cov * 0.95 - 0.22, 1.0 - cov * 0.95 + 0.18, n + cov * 0.18);
		dens *= smoothstep(0.0, 0.10, el);
		// освещение облака: выборка в сторону солнца — чем плотнее облако по пути к солнцу, тем темнее основание
		float n2 = fbm(uv + sun_dir.xz * 0.22, oct);
		float shade = clamp(0.62 + (n - n2) * 2.4, 0.25, 1.15);
		vec3 bright = mix(vec3(1.0), sun_col, 0.35 + 0.4 * low) * (0.18 + 0.95 * daylight);
		vec3 dark = mix(horizon_color * 0.62, vec3(0.32, 0.34, 0.38) * (0.3 + daylight), cloud_dark);
		vec3 ccol = mix(dark, bright, shade * (1.0 - cloud_dark * 0.45));
		ccol += sun_col * pow(max(sd, 0.0), 12.0) * (1.0 - dens) * 0.6 * daylight;      // «серебряная кайма» на просвет
		col = mix(col, ccol, dens * 0.96);
	}
	// звёзды ночью (не в кубической карте отражений)
	if (!AT_CUBEMAP_PASS && daylight < 0.35 && el > 0.02) {
		vec2 sp = d.xz / (el + 0.25) * 260.0;
		float st = step(0.9975, hash(floor(sp))) * (0.35 - daylight) * 2.4 * (1.0 - dens);
		col += vec3(st);
	}
	// солнечный диск
	if (LIGHT0_ENABLED) {
		float disk = smoothstep(0.99985, 0.99995, sd) * (1.0 - dens * 0.9);
		col += sun_col * disk * LIGHT0_ENERGY * 6.0;
	}
	COLOR = col;
}
