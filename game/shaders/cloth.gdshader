shader_type spatial;
// Спецодежда: фото саржи по развёртке (UV в метрах) + вторичная динамика ткани.
// Цвет вершины (запекается в Blender, body.py): R — подвижность (подол, низ брючин, манжеты), G — заломы у локтя,
// B — у колена, A — в паху/на поясе. Ткань колышется на ветру (общий параметр wind_vec, порывы и бегущая рябь),
// отстаёт по инерции от корпуса (sway — пружина в Worker) и мнётся гармошкой на сгибах (bend — углы суставов).
render_mode diffuse_burley, specular_schlick_ggx;
global uniform float anim_time;   // время анимации (в пошаговой съёмке — ровный шаг)

uniform vec3 cloth_color : source_color = vec3(0.1, 0.4, 0.3);
uniform sampler2D fab_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fab_arm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float uv_k = 10.0;
uniform float nscale = 0.9;
uniform float metal = 0.0;
uniform float rough_mul = 1.0;
uniform float rough_add = 0.0;
uniform float rough_fixed = -1.0;          // ≥0 — шероховатость задана (световозвращающая лента)
global uniform vec3 wind_vec;
instance uniform vec3 sway = vec3(0.0);     // инерция корпуса, м (в координатах модели)
instance uniform float wind_k = 1.0;        // 0 — в помещении
instance uniform float phase = 0.0;
instance uniform vec4 bend = vec4(0.0);     // сгиб 0..1: локоть L, локоть R, колено L, колено R
instance uniform float hip_bend = 0.0;
instance uniform float dirt = 0.0;           // рудничная пыль на спецодежде 0..1 (карьер, РМУ — больше, ИТР — меньше)
uniform vec3 dust_color : source_color = vec3(0.64, 0.58, 0.47);   // светлая серо-бежевая пыль карьера
varying vec3 mpos;                           // точка ткани в осях модели (высота над подошвой)
float hash12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vnoise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), f.x), mix(hash12(i + vec2(0.0, 1.0)), hash12(i + vec2(1.0, 1.0)), f.x), f.y);
}
instance uniform vec2 hip_flex = vec2(0.0);  // сгиб в тазобедренных 0..1 (левый, правый) — подол куртки ложится на бёдра      // сгиб в тазобедренных (сидя)
varying float crease;

void vertex() {
	mpos = VERTEX;
	float fl = COLOR.r;
	vec3 wl = inverse(mat3(MODEL_MATRIX)) * wind_vec * wind_k;
	float ws = length(wl);
	float t = anim_time;
	// порыв: медленная огибающая + бегущая по ткани волна (от наветренной стороны)
	float gust = 0.6 + 0.4 * sin(t * 0.7 + phase) * sin(t * 1.9 + phase * 1.3);
	float wave = sin(t * (2.6 + ws * 0.3) - dot(VERTEX, normalize(wl + vec3(0.0001))) * 9.0 + VERTEX.y * 6.0 + phase);
	vec3 d = wl * 0.0011 * fl * gust * (0.75 + 0.25 * wave);
	// трепет полотна по нормали (мелкая рябь, растёт с ветром)
	d += NORMAL * sin(t * (6.0 + ws * 0.45) + dot(VERTEX, vec3(23.0, 31.0, 17.0)) + phase) * 0.00012 * ws * fl;
	// инерция: подол и брючины отстают при разгоне, остановке, повороте
	d += sway * fl;
	// заломы на сгибах: гармошка поперёк рукава/штанины (V развёртки идёт вдоль)
	float side = step(0.0, VERTEX.x);
	float eb = mix(bend.y, bend.x, side) * COLOR.g;
	float kb = mix(bend.w, bend.z, side) * COLOR.b;
	float groin = min(COLOR.a, 0.5) * 2.0;           // A ≤ 0,5 — заломы в паху
	float flare = max(COLOR.a - 0.5, 0.0) * 2.0;     // A > 0,5 — передний низ куртки
	float hb = hip_bend * groin;
	float w = eb + kb + hb * 0.8;
	float rid = sin(UV.y * 260.0 + UV.x * 25.0) * 0.6 + sin(UV.y * 150.0 - UV.x * 40.0) * 0.4;
	d += NORMAL * rid * 0.0022 * clamp(w, 0.0, 1.0);
	crease = clamp(w, 0.0, 1.0) * (rid * 0.5 + 0.5);
	// ткань не уходит внутрь тела: инерция сдвигает подол целиком, и спереди он заходил бы в живот (брюки проступали
	// сквозь куртку) — смещение против нормали ограничено 3 мм
	// (только для боковых поверхностей: у кромки подола нормали смотрят вниз — её не стопорим, иначе кромка отставала
	// от ткани и рвалась «бахромой»)
	float side_k = 1.0 - smoothstep(0.45, 0.75, abs(NORMAL.y));
	float into = dot(d, -NORMAL);
	if (into > 0.003) d += NORMAL * (into - 0.003) * side_k;
	// корректирующая деформация (как в больших играх): при сгибе бедра передний низ куртки поднимается и выходит вперёд, ложится
	// на бёдра, а не прорезается брюками
	float hf = mix(hip_flex.y, hip_flex.x, smoothstep(-0.03, 0.03, VERTEX.x));
	d += vec3(0.0, 1.0, 0.45) * hf * flare * 0.09;          // бедро поднимается выше подола — подол приподнимается (9 см) и выходит вперёд (4 см)
	VERTEX += d;
}

void fragment() {
	vec2 uv = UV * uv_k;
	vec3 arm = texture(fab_arm, uv).rgb;
	ALBEDO = cloth_color * mix(0.86, 1.0, arm.r) * (1.0 - crease * 0.12);
	// хлопковая саржа матовая: шероховатость 0,85–0,97, слабое зеркальное отражение; лента — гладкая, но не «мокрая»
	ROUGHNESS = rough_fixed >= 0.0 ? rough_fixed : clamp(0.85 + arm.g * 0.12, 0.0, 1.0);
	SPECULAR = rough_fixed >= 0.0 ? 0.4 : 0.22;
	METALLIC = metal;
	NORMAL_MAP = texture(fab_n, uv).rgb;
	NORMAL_MAP_DEPTH = nscale;
	AO = arm.r; AO_LIGHT_AFFECT = 0.3;
	// пыль: у ботинок гуще, выше — пятнами и брызгами (шум по развёртке ткани — пятна не «плывут» при ходьбе);
	// на световозвращающей ленте почти не держится
	if (dirt > 0.0) {
		float n1 = vnoise(UV * 7.0 + vec2(phase * 3.1, 0.0)) * 0.65 + vnoise(UV * 23.0 + vec2(0.0, phase)) * 0.35;
		float edge = 0.12 + 0.16 * dirt + (n1 - 0.5) * 0.12;                     // неровная граница налёта
		float low = 1.0 - smoothstep(edge - 0.10, edge + 0.04, mpos.y);
		float specks = smoothstep(0.82, 0.93, vnoise(UV * 23.0 + vec2(phase, 2.3))) * (1.0 - smoothstep(0.15, 0.4, mpos.y));   // крапины крупнее — без мерцания вдали
		float m = clamp(dirt * (low * (0.55 + 0.45 * n1) * 1.25 + specks * 0.6), 0.0, 0.75);
		if (rough_fixed >= 0.0) m *= 0.3;
		vec3 dc = dust_color * (0.85 + 0.25 * arm.r);
		ALBEDO = mix(ALBEDO, dc, m);
		ROUGHNESS = mix(ROUGHNESS, 0.98, m);
		SPECULAR = mix(SPECULAR, 0.1, m);
	}
}
