// Поля местности: общие для грунта, подробного рельефа вблизи и травы, поэтому трава растёт ровно там, где её рисует грунт.
// Карты (GroundMaps, RoadSide) — узлы рельефа 1001 × 1001 через 2 м: высота, цвет зоны (альфа — природный грунт), отвал/рыхлость, расстояние до кромки полотна.
uniform sampler2D lf_hgt : filter_linear, repeat_disable, hint_default_black;      // высота рельефа, м
uniform sampler2D lf_col : filter_linear, repeat_disable, hint_default_white;      // цвет породы или зоны, альфа: 1 — степь
uniform sampler2D lf_aux : filter_linear, repeat_disable, hint_default_black;      // R — отвал, G — доля рыхлой породы
uniform sampler2D lf_sdf : filter_linear, repeat_disable, hint_default_white;      // расстояние до кромки дороги, м (внутри — меньше нуля)

vec2 lf_uv(vec2 p) { return ((p + 1000.0) * 0.5 + 0.5) / 1001.0; }
uniform sampler2D lf_geo : filter_linear, repeat_disable, hint_default_black;      // выход породы, наносы в балках (расчёт размыва)
// Городок и площадь перед АБК (TownGround): вместо степи — покрытия и газоны, поэтому кочек, бурьяна и щебня здесь нет
float lf_town(vec2 p) { vec2 a = abs(p - vec2(219.0, 188.5)) - vec2(121.0, 58.5), b = abs(p - vec2(376.0, 151.5)) - vec2(39.0, 21.0), c = abs(p - vec2(164.0, 112.0)) - vec2(11.0, 20.0); return 1.0 - smoothstep(-1.5, 0.5, min(min(max(a.x, a.y), max(b.x, b.y)), max(c.x, c.y))); }
vec2 lf_geol(vec2 p) { return max(abs(p.x), abs(p.y)) > 1000.0 ? vec2(0.0) : textureLod(lf_geo, lf_uv(p), 0.0).rg; }
float lf_height(vec2 p) { return textureLod(lf_hgt, lf_uv(p), 0.0).r; }
float lf_road(vec2 p) { return max(abs(p.x), abs(p.y)) > 1000.0 ? 40.0 : textureLod(lf_sdf, lf_uv(p), 0.0).r; }
// Постройки на природном грунте (x0, z0, x1, z1): цех РМУ со служебным блоком, склад. Под полом нет ни кочек, ни камней, ни травы. Меньше нуля — внутри, м
const vec4 LF_ROOF[2] = { vec4(127.0, 89.0, 153.0, 107.0), vec4(162.0, 92.0, 194.0, 108.0) };
float lf_roof(vec2 p) {
	float d = 1e3;
	for (int i = 0; i < 2; i++) { vec2 q = max(LF_ROOF[i].xy - p, p - LF_ROOF[i].zw); d = min(d, max(q.x, q.y)); }
	return d;
}
// уклон рельефа (dy/dx, dy/dz) — центральная разность через 2 м, как у нормалей сетки
vec2 lf_grad(vec2 p) {
	return vec2(lf_height(p + vec2(2.0, 0.0)) - lf_height(p - vec2(2.0, 0.0)), lf_height(p + vec2(0.0, 2.0)) - lf_height(p - vec2(0.0, 2.0))) * 0.25;
}

float lf_hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec2 lf_hash2(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }

// октавы повёрнуты друг относительно друга: у шума по решётке не видно полос вдоль осей карты
const mat2 LF_R1 = mat2(vec2(0.829, 0.559), vec2(-0.559, 0.829));
const mat2 LF_R2 = mat2(vec2(0.438, 0.899), vec2(-0.899, 0.438));

float lf_noise(vec2 p) {
	vec2 i = floor(p), f = p - i; vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	return mix(mix(lf_hash(i), lf_hash(i + vec2(1.0, 0.0)), u.x), mix(lf_hash(i + vec2(0.0, 1.0)), lf_hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
// шум с производной: x — значение, yz — уклон
vec3 lf_noised(vec2 p) {
	vec2 i = floor(p), f = p - i; vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
	float a = lf_hash(i), b = lf_hash(i + vec2(1.0, 0.0)), c = lf_hash(i + vec2(0.0, 1.0)), d = lf_hash(i + vec2(1.0, 1.0));
	return vec3(a + (b - a) * u.x + (c - a) * u.y + (a - b - c + d) * u.x * u.y, du * (vec2(b - a, c - a) + (a - b - c + d) * u.yx));
}

// Тропы и полевые колеи: линии уровня плавного шума — вьются по степи, не пересекаясь. x — расстояние до оси, м; y — накатанность 0…1
vec2 lf_trail(vec2 p) {
	vec3 a = lf_noised(p / 190.0 + vec2(3.7, 11.3)); float da = abs(a.x - 0.5) / max(length(a.yz) / 190.0, 1e-4);
	float ka = smoothstep(0.36, 0.56, lf_noise(p / 260.0 + vec2(41.0, 5.0)));
	return vec2(da, ka);
}
// доля голого грунта на полевой дороге (две колеи через 1,9 м)
// px — размер пикселя на местности, м: вдали две колеи сливаются в одну бледную полосу, без пунктира
float lf_trail_bare(vec2 p, float px) {
	vec2 t = lf_trail(p); float m = smoothstep(0.35, 1.2, px); float r = mix(abs(abs(t.x) - 0.95), max(abs(t.x) - 0.95, 0.0), m), e = px * 0.8;
	return (1.0 - smoothstep(0.24, 0.62 + e, r + (lf_noise(p * 1.3) - 0.5) * 0.34 * (1.0 - m))) * t.y * mix(1.0, 0.55, m) / (1.0 + max(px - 1.2, 0.0) * 0.5);
}

// Сезонный оттенок травы: veg_color (EnvironmentCtrl) относительно начала июня — весной зеленее, в июле — август солома, осенью рыжее
vec3 lf_season(vec3 vegc) { float x = vegc.r / max(vegc.g, 0.01) / 0.751; return vec3(pow(x, x < 1.0 ? 0.9 : 0.22), pow(x, -0.06), pow(x, x < 1.0 ? 0.3 : 0.1)); }

// Травостой 0…1: увалы и низины, пятна в десятки метров, кочки; у дороги выбит и запылён
float lf_cover(vec2 p, float road) {
	vec2 q = LF_R1 * p, r = LF_R2 * p;
	float c = lf_noise(q / 87.0) * 0.26 + lf_noise(r / 24.0 + 7.1) * 0.28 + lf_noise(p / 6.3 + 3.3) * 0.26 + lf_noise(q / 1.7 + 1.9) * 0.20;
	vec2 geo = lf_geol(p); c += geo.y * 0.20 - geo.x * 0.17;      // в балках гуще, на щебнистых гребнях реже
	return max(smoothstep(0.17, 0.52, c), 0.10) * smoothstep(0.8, 5.5, road + (lf_noise(p / 3.1) - 0.5) * 4.0);
}
// Зелень (низины, влажнее) и полынь — пятнами
float lf_green(vec2 p) { return smoothstep(0.44, 0.80, lf_geol(p).y * 0.30 + lf_noise(LF_R2 * p / 143.0 + 9.7) * 0.5 + lf_noise(LF_R1 * p / 37.0 + 2.2) * 0.32 + lf_noise(p / 9.0 + 6.4) * 0.18); }
float lf_sage(vec2 p) { return smoothstep(0.50, 0.74, lf_noise(LF_R1 * p / 47.0 + 21.0) * 0.55 + lf_noise(LF_R2 * p / 9.0 + 4.0) * 0.45); }

// кочки степи, м (подробный рельеф вблизи; трава стоит на них же)
float lf_hummock(vec2 p) { return (lf_noise(p * 0.9) - 0.5) * 0.13 + (lf_noise(p * 2.7) - 0.5) * 0.07 - lf_trail_bare(p, 0.0) * 0.05; }

// Борозды размыва: полосы вдоль линии падения, у каждой ячейки своя точка отсчёта (C. John, «Eroded terrain noise») — рисунок не рвётся на изгибах откоса.
// p — координаты в ячейках, dir — поперёк падения (длина — частота). x — высота −1…1, yz — уклон по p
vec3 lf_rill(vec2 p, vec2 dir) {
	vec2 ip = floor(p), fp = fract(p); vec3 va = vec3(0.0); float wt = 0.0;
	for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
		vec2 o = vec2(float(i), float(j)); vec2 h = lf_hash2(ip + o); vec2 pp = fp - o - h; float d = dot(pp, pp);
		float w = exp(-d * 2.6); wt += w; float m = dot(pp, dir) * 6.2831853;
		va += vec3(cos(m), -sin(m) * dir * 6.2831853) * w;
	}
	return va / wt;
}
