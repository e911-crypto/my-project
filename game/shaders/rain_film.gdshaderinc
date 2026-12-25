#ifndef RAIN_FILM_INC
#define RAIN_FILM_INC
// Дождевая вода на поверхностях: сток плёнкой по уклону (формула Маннинга), потёки по стенам и стёклам, капли на полках. Общее для земли, зданий, машин и предметов.
#include "res://shaders/wind_global.gdshaderinc"
global uniform float rain_mm;         // дождь, мм/ч
float rf_h(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float rf_n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(rf_h(i), rf_h(i + vec2(1.0, 0.0)), f.x), mix(rf_h(i + vec2(0.0, 1.0)), rf_h(i + vec2(1.0, 1.0)), f.x), f.y); }
// Сток по уклону. sl — вниз по склону (тангенс), len — длина склона выше точки, м. xy — наклон поверхности воды, z — толщина плёнки, м
vec3 rf_flow(vec2 p, vec2 sl, float len, float t, float px) {
	float s = length(sl); if (rain_mm < 0.02 || s < 0.0015) return vec3(0.0);
	float q = rain_mm / 3.6e6 * len, h = pow(q * 0.018 / sqrt(s), 0.6), v = 1.67 * q / max(h, 1e-5); vec2 d = sl / s; vec2 g = vec2(0.0); float fd = 1.0 - smoothstep(0.012, 0.05, px); if (fd <= 0.0) return vec3(0.0, 0.0, h);
	for (int k = 0; k < 2; k++) {                                       // две фазы сноса, перетекают одна в другую — рисунок бежит, а не растягивается
		float f = fract(t / 1.4 + 0.5 * float(k)), w = 1.0 - abs(2.0 * f - 1.0); vec2 u = p - d * v * 1.4 * (f - 0.5) + float(k) * 5.3; const float e = 0.006;
		float a = rf_n(u * 13.0) + 0.5 * rf_n(u * 31.0), b = rf_n((u + vec2(e, 0.0)) * 13.0) + 0.5 * rf_n((u + vec2(e, 0.0)) * 31.0), c = rf_n((u + vec2(0.0, e)) * 13.0) + 0.5 * rf_n((u + vec2(0.0, e)) * 31.0); g += vec2(b - a, c - a) / e * w;
	}
	return vec3(g * h * 2.2 * fd, h);
}
// Ручейки по уклону. Русла стоят на месте (рисунок вытянут вдоль стока), а по ним бегут волны — видно, что вода движется. sl — вниз по склону (тангенс).
// xy — наклон поверхности воды, z — есть вода в русле 0…1, w — гребень бегущей волны
vec4 rf_streams(vec2 p, vec2 sl, float t, float px) {
	float s = length(sl), rn = clamp(rain_mm / 10.0, 0.0, 1.0); if (rn < 0.02 || s < 0.006 || px > 0.35) return vec4(0.0);
	vec2 d = sl / s, c = vec2(-d.y, d.x); float a = 0.0, b = 0.0;
	for (int j = -2; j <= 2; j++) { vec2 q = p + d * float(j) * 0.17; a += rf_n(q * 2.9 + 0.35 * vec2(rf_n(q * 1.3), rf_n(q.yx * 1.3 + 9.0))); b += rf_n(p * 11.0 + d * float(j) * 0.62); }
	a = (a * 0.2 - 0.5) * 1.9 + 0.5; b = (b * 0.2 - 0.5) * 1.9 + 0.5; float k = smoothstep(0.006, 0.05, s), th = 0.74 - 0.20 * rn, w = 0.05 + px * 0.6;
	float ch = max(smoothstep(th - w, th + w, a), 0.75 * smoothstep(th + 0.03 - w, th + 0.05 + w, b) * (1.0 - smoothstep(0.03, 0.10, px))) * k; if (ch < 0.01) return vec4(0.0);
	float v = clamp(1.05 * sqrt(s), 0.10, 1.4), wv = 0.0; vec2 g = vec2(0.0); float fd = 1.0 - smoothstep(0.03, 0.14, px);
	if (fd > 0.0) for (int j = 0; j < 2; j++) {      // две фазы сноса, перетекают одна в другую
		float f = fract(t / 1.3 + 0.5 * float(j)), ww = 1.0 - abs(2.0 * f - 1.0); vec2 u = p - d * v * 1.3 * (f - 0.5) + float(j) * 5.3; vec2 m = vec2(dot(u, c) * 7.0, dot(u, d) * 19.0); const float e = 0.10;      // гребни поперёк течения
		float n0 = rf_n(m) + 0.5 * rf_n(m * 2.7), nc = rf_n(m + vec2(e, 0.0)) + 0.5 * rf_n((m + vec2(e, 0.0)) * 2.7), nd = rf_n(m + vec2(0.0, e)) + 0.5 * rf_n((m + vec2(0.0, e)) * 2.7); g += (c * (nc - n0) * 7.0 + d * (nd - n0) * 19.0) / e * 0.012 * ww; wv += n0 * ww; }
	return vec4(g * fd * ch, ch, smoothstep(0.95, 1.20, wv) * ch * fd);
}
// Круги от капель на залитой водой полке, палубе, крыше: xy — наклон
vec2 rf_rings(vec2 p, float t, float k) {
	vec2 o = vec2(0.0);
	for (int l = 0; l < 2; l++) { float c = l == 0 ? 0.11 : 0.067; vec2 g = p / c + float(l) * 3.7, i = floor(g); float h = rf_h(i + 5.0), q = t * 1.6 + h * 7.0, e = floor(q), f = q - e; if (rf_h(i + e * 1.7 + 13.0) > k) continue;
		vec2 v = (g - i - 0.35 - 0.3 * vec2(rf_h(i + e), rf_h(i + e + 7.0))) * c; float r = length(v), R = f * c * 0.5, z = (r - R) / 0.0045; if (abs(z) < 3.0) o += v / max(r, 1e-4) * sin(z * 2.1) * exp(-z * z * 0.6) * (1.0 - f) * 0.42; }
	return o;
}
// Потёки по отвесной поверхности: u — метры (x вдоль стены, y вверх), k — доля занятых дорожек, cell — шаг дорожек. xy — наклон поверхности, z — вода
vec3 rf_rivulet(vec2 u, float t, float k, float cell) {
	vec3 o = vec3(0.0); float cx = floor(u.x / cell);
	for (int i = -1; i <= 1; i++) {
		float c = cx + float(i), h = rf_h(vec2(c, 2.0)); if (h > k) continue;
		float h2 = rf_h(vec2(c, 9.0)), len = mix(0.6, 1.7, h2), sp = mix(0.10, 0.34, rf_h(vec2(c, 15.0))), x = (c + 0.5 + 0.5 * (h2 - 0.5) + 0.42 * (rf_n(vec2(u.y * 2.1, c * 7.0)) - 0.5) + 0.12 * (rf_n(vec2(u.y * 13.0, c * 3.0)) - 0.5)) * cell;
		float f = fract((u.y + t * sp + 0.05 * sin(t * 1.7 + h * 40.0)) / len + h * 7.0) * len;      // расстояние от головки капли вверх, м
		float w = mix(0.0044, 0.0016, smoothstep(0.0, 0.05, f)) * mix(1.0, 0.55, smoothstep(0.1, len, f)), br = step(0.30 * smoothstep(0.35 * len, len, f), rf_n(vec2(u.y * 55.0, c * 11.0)) * 0.9); float dx = (u.x - x) / w; if (abs(dx) > 1.0 || br < 0.5) continue;
		o = vec3(dx * 0.75, f < 0.006 ? -0.6 : 0.0, sqrt(1.0 - dx * dx));
	}
	return o;
}
// Капли на полке, капоте, крыше: лежат и вздрагивают от ударов
vec3 rf_beads(vec2 p, float t, float k) {
	vec3 o = vec3(0.0);
	for (int l = 0; l < 2; l++) { float s = l == 0 ? 0.015 : 0.008; vec2 g = p / s + float(l) * 7.7, i = floor(g), f = fract(g) - 0.3 - 0.4 * vec2(rf_h(i + 3.0), rf_h(i + 9.0)); float r = 0.13 + 0.25 * rf_h(i + 19.0), d = length(f * vec2(1.0, 0.9)); if (rf_h(i + floor(t * 0.4 + rf_h(i) * 9.0)) < k && d < r) o = vec3(f / r * 0.7, 1.0); }
	return o;
}
// Мокрая поверхность предмета. n — нормаль мира, por — впитывает (1 — дерево, бетон; 0 — краска, металл, стекло); меняет цвет, блеск и нормаль мира
void rain_on(vec3 w, vec3 n, float por, float wetness, float t, float px, inout vec3 c, inout float r, inout vec3 nw) {
	if (wetness < 0.01) return;
	float up = smoothstep(0.10, 0.75, n.y), wall = 1.0 - smoothstep(0.35, 0.75, abs(n.y)), rn = clamp(rain_mm / 5.0, 0.0, 1.0), ws = length(wind_vec.xz), face = ws > 0.2 ? clamp(-dot(n.xz, wind_vec.xz) / ws, 0.0, 1.0) * clamp(ws / 5.0, 0.0, 1.0) : 0.0;
	float wt = wetness * clamp(up + wall * mix(0.45, 1.0, max(face, 1.0 - smoothstep(0.0, 0.5, rf_n(w.xz * 0.7 + w.y * 0.4)))), 0.0, 1.0) * step(-0.55, n.y);      // наветренная стена мокнет сильнее, низ козырька сухой
	c *= mix(1.0, 0.52, wt * por); c = mix(c, c * c / max(dot(c, vec3(0.333)), 0.02), wt * por * 0.3); r = mix(r, mix(0.10, 0.38, por), wt * 0.85);
	if (rn < 0.01) return; float nr = 1.0 - smoothstep(0.003, 0.012, px), md = 1.0 - smoothstep(0.010, 0.045, px);
	if (wall > 0.05 && md > 0.0) {      // по стенке: сбегающие полосы воды, вблизи — отдельные струйки с каплей на конце
		vec3 tg = normalize(cross(vec3(0.0, 1.0, 0.0), n)); vec2 u = vec2(dot(w, tg), w.y); float wn = 0.6 * rf_n(vec2(u.y * 2.3, floor(u.x * 9.0))), x1 = u.x * 34.0 + wn; const float e = 0.25;
		float q0 = rf_n(vec2(x1, u.y * 1.3 + t * 0.62)) * 0.62 + rf_n(vec2(x1 * 2.6, u.y * 3.1 + t * 1.10)) * 0.38, q1 = rf_n(vec2(x1 + e, u.y * 1.3 + t * 0.62)) * 0.62 + rf_n(vec2((x1 + e) * 2.6, u.y * 3.1 + t * 1.10)) * 0.38;
		float sh = smoothstep(0.66 - 0.16 * rn, 0.78 - 0.12 * rn, q0) * wall * md * mix(0.45, 1.0, face); c *= 1.0 - (0.02 + 0.16 * por) * sh; r = mix(r, 0.09, sh * 0.85); nw = normalize(nw + tg * (q0 - q1) / e * 0.14 * sh);
		if (nr > 0.0) { vec3 v = rf_rivulet(u, t, (0.25 + 0.6 * rn) * mix(0.55, 1.0, face), 0.045); v *= wall * nr * (1.0 - 0.35 * por); nw = normalize(nw + tg * v.x + vec3(0.0, v.y, 0.0)); r = mix(r, 0.07, v.z); }
	}
	if (up > 0.05) {      // сверху: на наклонном — ручейки по уклону, на ровном — лужицы с кругами от капель, между ними бусины
		vec2 sl = n.xz / max(n.y, 0.2); float flat_ = smoothstep(0.985, 0.998, n.y), pl = smoothstep(0.40, 0.58, rf_n(w.xz * 2.3) * 0.62 + rf_n(w.xz * 7.9) * 0.38 + 0.18 * rn) * mix(0.35, 1.0, flat_) * up * (1.0 - 0.7 * por);
		vec4 f = rf_streams(w.xz, sl, t, px) * up; r = mix(r, 0.08, f.z * 0.9); c *= 1.0 - 0.20 * f.z; nw = normalize(nw + vec3(f.x, 0.0, f.y));
		r = mix(r, 0.075, pl * 0.9); if (md > 0.0) { vec2 g = rf_rings(w.xz, t, 0.25 + 0.65 * rn) * pl * md; nw = normalize(mix(nw, vec3(0.0, 1.0, 0.0), pl * flat_ * 0.7) + vec3(g.x, 0.0, g.y)); }
		if (nr > 0.0) { vec3 v = rf_beads(w.xz, t, 0.35 + 0.5 * rn) * up * nr * (1.0 - por) * (1.0 - pl); nw = normalize(nw + vec3(v.x, 0.0, v.y)); r = mix(r, 0.07, v.z); }
	}
}
#endif
