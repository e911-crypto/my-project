#ifndef SNOW_LAYER_INC
#define SNOW_LAYER_INC
// Снег слоем с толщиной (SnowField): карта толщины 4 м + мелкие заструги и рябь по ветру. Используют рельеф, дороги, валики.
global uniform sampler2D snow_map : filter_linear, repeat_disable;
global uniform vec4 snow_state;      // ровный снег, м; гололедица 0…1; позёмок 0…1; свежий снег, м

#include "res://shaders/wind_global.gdshaderinc"

float sw_h(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); vec4 s = vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1.0, 0.0), vec2(127.1, 311.7)), dot(i + vec2(0.0, 1.0), vec2(127.1, 311.7)), dot(i + 1.0, vec2(127.1, 311.7))); s = fract(sin(s) * 43758.5453); return mix(mix(s.x, s.y, f.x), mix(s.z, s.w, f.x), f.y); }
// толщина по карте, м (сглажено, без граней сетки)
float sw_base(vec2 p) {
	if (max(abs(p.x), abs(p.y)) > 998.0) return snow_state.x;
	vec2 g = (p + 1000.0) / 4.0, i = floor(g), f = g - i; f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); return textureLod(snow_map, (i + f + 0.5) / 501.0, 0.0).r;
}
// толщина, прикатанность, доля сдвинутого снега
vec3 sw_map(vec2 p) {
	if (max(abs(p.x), abs(p.y)) > 998.0) return vec3(snow_state.x, 0.0, 0.0);
	vec2 g = (p + 1000.0) / 4.0, i = floor(g), f = g - i; f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); return textureLod(snow_map, (i + f + 0.5) / 501.0, 0.0).rgb;
}
// заструги: гряды, вытянутые по ветру, и надувы в 5–8 м; доля толщины
float sw_wave(vec2 p) { vec2 q = vec2(p.x * 0.94 + p.y * 0.34, -p.x * 0.34 + p.y * 0.94); float a = sw_h(q * vec2(0.16, 0.42)), b = sw_h(q * vec2(0.55, 1.7) + a * 2.0), c = abs(sw_h(q * vec2(0.30, 1.1) + 7.0) * 2.0 - 1.0); return (a - 0.5) * 0.9 + (b - 0.5) * 0.35 + (0.35 - c) * 0.35; }
// полная толщина, м. k — уклон (тангенс): на крутом снег осыпается; trk — укатанность 0…1; soil — колея (отрицательная высота)
float sw_depth(vec2 p, float k, float trk) {
	vec3 m = sw_map(p); float b = m.x; if (b < 0.002) return 0.0; float lump = m.z * ((sw_h(p * 0.85) - 0.5) * 0.7 + (sw_h(p * 2.1 + 3.0) - 0.5) * 0.45 + (sw_h(p * 4.7) - 0.5) * 0.20);      // вал из-под ножа — комьями
	float d = lump + b * (1.0 + 0.40 * sw_wave(p) * smoothstep(0.03, 0.25, b) * (1.0 - 0.7 * m.y)) + sw_wave(p * 2.3 + 3.0) * 0.02 * smoothstep(0.02, 0.1, b);
	return max(d, 0.0) * (1.0 - smoothstep(0.75, 1.35, k)) * mix(1.0, 0.22, clamp(trk, 0.0, 1.0));
}
// Пыль дробилки на снегу: пятно вытянуто по ветру, пластами; свежий снег её прикрывает. Размер пятна — ОЦЕНКА
float sw_dust(vec2 p) { vec2 d = p - vec2(243.0, -165.0); d = vec2(d.x * 0.94 + d.y * 0.34, -d.x * 0.34 + d.y * 0.94); float r = length(vec2(d.x * (d.x > 0.0 ? 0.55 : 1.3), d.y * 1.25)); return exp(-r / 62.0) * (0.45 + 0.75 * sw_h(p * 0.13)) * (0.65 + 0.7 * sw_h(p * 1.1 + 5.0)) * (1.0 - 0.6 * smoothstep(0.01, 0.06, snow_state.w)); }
// Вид снега. cov — покрытие 0…1; alb, rgh, spc, nw (нормаль мира) меняются; dirt — запылённость у дороги и в карьере
void snow_look(vec2 p, float d, float cov, float px, float trk, float dirt, vec3 V, vec3 tex, inout vec3 alb, inout float rgh, inout float spc, inout vec3 nw, vec3 ng, float k) {
	if (cov < 0.003) return;
	float e = max(0.25, px * 1.5); vec2 g = vec2(sw_depth(p + vec2(e, 0.0), k, 0.0) - sw_depth(p - vec2(e, 0.0), k, 0.0), sw_depth(p + vec2(0.0, e), k, 0.0) - sw_depth(p - vec2(0.0, e), k, 0.0)) / (2.0 * e) * (1.0 - 0.7 * trk);
	float fn = (1.0 - smoothstep(0.02, 0.10, px)); vec2 q = vec2(p.x * 0.94 + p.y * 0.34, -p.x * 0.34 + p.y * 0.94); float r0 = sw_h(q * vec2(5.0, 9.0)), rx = sw_h((q + vec2(0.05, 0.0)) * vec2(5.0, 9.0)) - r0, ry = sw_h((q + vec2(0.0, 0.05)) * vec2(5.0, 9.0)) - r0;      // мелкая рябь
	g += vec2(rx * 0.94 - ry * 0.34, rx * 0.34 + ry * 0.94) * 0.32 * fn; float gm = 0.0;
	if (px < 0.05) {      // комки, корка и зерно снега: 6 см, 2 см, 7 мм — каждый слой гаснет раньше, чем станет рябью
		vec3 w = vec3(1.0 - smoothstep(0.012, 0.030, px), 1.0 - smoothstep(0.004, 0.010, px), 1.0 - smoothstep(0.0014, 0.0035, px)) * vec3(0.55, 0.60, 0.65); vec3 fr = vec3(17.0, 51.0, 143.0);
		for (int i = 0; i < 3; i++) { if (w[i] < 0.01) continue; vec2 u = (i == 1 ? q.yx : q) * fr[i]; float h0 = sw_h(u); g += (vec2(sw_h(u + vec2(0.25, 0.0)), sw_h(u + vec2(0.0, 0.25))) - h0) * w[i]; gm += (h0 - 0.5) * w[i] * 0.16; }
	}
	vec3 ns = normalize(vec3(ng.x - g.x * ng.y, ng.y, ng.z - g.y * ng.y));
	vec3 c = mix(vec3(0.80, 0.82, 0.85), vec3(0.87, 0.88, 0.90), sw_h(p * 0.35)) * mix(1.0, dot(tex, vec3(0.36)), 0.15 * fn) * (1.0 + gm); c = mix(c, vec3(0.70, 0.73, 0.77), trk * 0.45); c = mix(c, vec3(0.40, 0.355, 0.30), clamp(dirt, 0.0, 0.85));
	float gl = step(0.992, fract(sin(dot(floor(p / 0.012), vec2(12.9898, 78.233))) * 43758.5453)) * (1.0 - smoothstep(0.004, 0.012, px)) * step(0.82, fract(dot(V, vec3(37.0, 61.0, 43.0))));      // блёстки кристаллов
	alb = mix(alb, c, cov); rgh = mix(rgh, mix(mix(0.80, 0.55, trk), 0.15, gl), cov); spc = mix(spc, 0.22 + 0.5 * gl, cov); nw = normalize(mix(nw, ns, cov));
}
// Гололедица: прозрачная ледяная корка на дороге, камнях и траве — под ней тёмный мокрый грунт, местами белёсый лёд с пузырьками и иней
void ice_look(vec2 p, float open, float px, inout vec3 alb, inout float rgh, inout float spc, inout vec3 nw, vec3 ng) {
	float a = sw_h(p * 0.22) * 0.5 + sw_h(p * 0.9 + 4.0) * 0.3 + sw_h(p * 3.7) * 0.2, i = snow_state.y * open * smoothstep(0.62 - 0.55 * snow_state.y, 0.72 - 0.45 * snow_state.y, a + 0.12); if (i < 0.004) return;
	float w = smoothstep(0.50, 0.72, sw_h(p * 0.6 + 9.0) * 0.6 + sw_h(p * 2.9 + 2.0) * 0.4) * 0.55; alb = mix(alb, mix(alb * 0.52, vec3(0.42, 0.46, 0.50), w), i * 0.9); rgh = mix(rgh, mix(0.07, 0.28, w), i); spc = mix(spc, 0.36, i);
	vec2 g = vec2(sw_h(p * 1.6 + vec2(0.1, 0.0)) - sw_h(p * 1.6), sw_h(p * 1.6 + vec2(0.0, 0.1)) - sw_h(p * 1.6)) * 0.5; nw = normalize(mix(nw, normalize(ng + vec3(-g.x, 0.0, -g.y)), i * 0.85));
}
// Позёмок: струи снега бегут по земле вдоль ветра — доля белой пелены
float sw_stream(vec2 p, float t, float dist) {
	if (snow_state.z < 0.02) return 0.0; float s = max(length(wind_vec.xz), 0.1); vec2 d = wind_vec.xz / s, q = vec2(dot(p, d) - t * s * 0.75, dot(p, vec2(-d.y, d.x)) + sin(dot(p, d) * 0.05 + t * 0.3) * 1.5);
	float a = sw_h(q * vec2(0.05, 0.55)) * 0.55 + sw_h(q * vec2(0.13, 1.9) + 5.0) * 0.45; return snow_state.z * smoothstep(0.42, 0.78, a) * smoothstep(1.0, 25.0, dist) * 0.85;
}
#endif
