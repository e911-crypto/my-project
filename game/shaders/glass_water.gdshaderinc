#ifndef GLASS_WATER_INC
#define GLASS_WATER_INC
// Вода на стекле: сидячие капли трёх размеров, ручьи (головка бежит рывками, за ней плёнка рвётся на бусины), сплошная рябь в ливень и мокрый след после щётки.
// Возвращает: xy — наклон поверхности воды (вправо, вверх по стеклу), z — есть вода 0…1. Место u — в метрах, y — вверх по стеклу; px — размер точки кадра, м.
float gw_h(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec2 gw_h2(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
float gw_n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(gw_h(i), gw_h(i + vec2(1.0, 0.0)), f.x), mix(gw_h(i + vec2(0.0, 1.0)), gw_h(i + vec2(1.0, 1.0)), f.x), f.y); }

vec3 gw_beads(vec2 u, float t, float k, float px) {
	vec3 o = vec3(0.0);
	for (int l = 0; l < 3; l++) {
		float s = l == 0 ? 0.0052 : (l == 1 ? 0.0096 : 0.0185); if (px > s * 0.6) continue;
		vec2 g = u / s + float(l) * vec2(7.7, 3.1), i = floor(g), h = gw_h2(i + 3.0), h3 = gw_h2(i + 41.0); if (h3.x > k * (l == 2 ? 0.42 : 0.72)) continue;
		vec2 f = g - i - 0.28 - 0.44 * h; float ph = fract(t * (0.02 + 0.05 * h.y) + h.x * 9.0), r = (0.10 + 0.24 * h3.y * h3.y + 0.05 * h.y) * smoothstep(0.0, 0.35, ph) * smoothstep(1.0, 0.94, ph);
		float a = atan(f.y, f.x); r *= 1.0 + 0.16 * sin(a * 2.0 + h.x * 40.0) + 0.09 * sin(a * 3.0 + h.y * 60.0); f.y *= f.y > 0.0 ? 0.82 : 1.06;      // натёкшая капля: сверху вытянута, снизу круче
		float d = length(f) / max(r, 1e-3); if (d < 1.0) o = vec3(f / max(r, 1e-3) * (0.35 + 0.65 * d), smoothstep(1.0, 0.86, d));
	}
	return o;
}
// Ручьи. cell — шаг дорожек, м
vec3 gw_runs(vec2 u, float t, float k, float cell, float sd, float px) {
	vec3 o = vec3(0.0); float cx = floor(u.x / cell);
	for (int i = -1; i <= 1; i++) {
		float c = cx + float(i); vec2 h = gw_h2(vec2(c, sd + 2.0)), h3 = gw_h2(vec2(c, sd + 9.0)); if (h.x > k) continue;
		float x = (c + 0.5 + 1.15 * (gw_n(vec2(u.y * 3.1, c * 7.0 + sd)) - 0.5) + 0.34 * (gw_n(vec2(u.y * 17.0, c * 3.0 + sd)) - 0.5) + 0.10 * (gw_n(vec2(u.y * 61.0, c * 5.0)) - 0.5)) * cell;      // извилистая дорожка
		float len = mix(0.32, 0.95, h3.x), q = t * mix(0.05, 0.26, h3.y * h3.y) / len + h.x * 17.0; q += 0.30 / 6.2832 * sin(q * 18.8496 + h.y * 6.0) * 1.0;      // головка замирает и срывается
		float f = fract(u.y / len + q) * len;                              // расстояние от головки вверх, м
		float hd = 0.0042 + 0.0018 * h.y, w = f < 0.012 ? hd * sqrt(max(1.0 - pow((f - 0.0055) / 0.0066, 2.0), 0.02)) : mix(0.0021, 0.0007, smoothstep(0.012, len, f)) * (0.75 + 0.5 * gw_n(vec2(u.y * 90.0, c)));
		float br = smoothstep(0.0, 0.10, gw_n(vec2(u.y * 140.0, c * 11.0 + sd)) + 0.62 - 1.05 * smoothstep(0.10 * len, 0.8 * len, f));      // хвост рвётся на бусины
		w = max(w, px * 0.55); float dx = (u.x - x) / w; if (abs(dx) >= 1.0 || br < 0.02) continue;
		o = vec3(dx * 0.85, f < 0.012 ? clamp((f - 0.0055) / 0.0066, -1.0, 1.0) * 0.8 : 0.0, sqrt(1.0 - dx * dx) * br);
	}
	return o;
}
// k — сколько воды набралось 0…1; rain — сила дождя 0…1; age — секунд после щётки (1000 — щётка не достаёт); ra — радиус и угол от оси щётки
vec3 gw_glass(vec2 u, float t, float k, float rain, float age, vec2 ra, float px) {
	float near = 1.0 - smoothstep(0.0022, 0.0075, px), mid = 1.0 - smoothstep(0.006, 0.022, px), fill = age > 900.0 ? 1.0 : smoothstep(0.02, mix(6.0, 0.95, rain), age); vec3 o = vec3(0.0);
	if (mid > 0.0) {      // плёнка ливня: стекающая рябь
		float a = (0.10 + 0.55 * rain) * k * fill; vec2 q = vec2(u.x * 46.0 + 1.6 * gw_n(u * 9.0), (u.y + t * 0.22) * 8.5); const float e = 0.12;
		float n0 = gw_n(q), nx = gw_n(q + vec2(e, 0.0)), ny = gw_n(q + vec2(0.0, e)); o = vec3((n0 - nx) / e * 0.42 * a, (n0 - ny) / e * 0.10 * a, 0.30 * a) * mid;
	}
	if (age < 3.0 && ra.x > 0.0) {      // сразу за щёткой: тонкая плёнка бороздками по дуге, через полсекунды подсыхает
		float w = exp(-age / 0.42) * near, r1 = ra.x * 520.0, s0 = gw_n(vec2(r1, ra.y * 3.0)), s1 = gw_n(vec2(r1 + 0.35, ra.y * 3.0)); o += vec3(vec2(cos(ra.y), sin(ra.y)) * (s0 - s1) * 1.1, 0.5) * w; }
	if (near > 0.0) { vec3 b = gw_beads(u, t, k * fill, px); if (b.z > 0.02) o = mix(o, b, b.z * near); }
	if (mid > 0.0) { vec3 v = gw_runs(u, t, (0.16 + 0.62 * rain) * k * fill, 0.031, 0.0, px); if (v.z > 0.02) o = mix(o, v, clamp(v.z * 1.4, 0.0, 1.0) * mid); v = gw_runs(u, t * 0.8, (0.10 + 0.50 * rain) * k * fill, 0.017, 60.0, px); if (v.z > 0.02) o = mix(o, v * vec3(0.8, 0.8, 1.0), clamp(v.z * 1.4, 0.0, 1.0) * mid); }
	return o;
}
// Полосы от щербин резинки и грязь: x — плёнка в протёртом секторе, y — за его пределами
vec2 gw_dirt(vec2 u, vec2 ra, float px) {
	float fk = 1.0 - smoothstep(0.0012, 0.006, px);
	float st = pow(gw_n(vec2(ra.x * 95.0, 3.0 + ra.y * 0.8)), 3.0) * 0.55 + pow(gw_n(vec2(ra.x * 430.0, 7.0 + ra.y * 1.5)), 4.0) * 0.75 * fk + smoothstep(0.78, 0.86, gw_n(vec2(ra.x * 38.0, 1.0))) * 0.45;
	float wash = gw_n(vec2(u.x * 44.0 + gw_n(u * 7.0) * 1.4, u.y * 1.7)); return vec2(st, (0.55 + 0.45 * gw_n(u * 5.0)) * (0.45 + 0.55 * smoothstep(0.25, 0.75, wash)));
}
#endif
