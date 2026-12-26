// Покрытия городка (TownGround): 0 — асфальт с трещинами, заплатами, масляными пятнами и пылью у кромок; 1 — тротуарная плитка; 2 — земля газона с дёрном;
// 3 — бетонный бортовой камень; 4 — брусчатка (pav_scl — размер снимка в метрах, pav_tone — тон, lum — яркость). Рисунок в осях мира — стыков между лентами дорог, узлами и площадками нет. Сырость, лужи, снег и лёд — те же, что на дорогах.
uniform int kind = 0;
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D snow_d : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
global uniform sampler2D dust_map : repeat_disable, filter_linear;
uniform float pav_scl = 2.4;
uniform vec3 pav_tone = vec3(1.0);
uniform float pav_ang = 0.0;
uniform float pav_red = 0.0;
uniform float pav_sat = 0.8;
uniform vec2 pav_unit = vec2(0.3, 0.3);
uniform float sun_k = 0.0;
uniform sampler2D curb_map : repeat_disable, filter_linear, hint_default_white;
uniform vec4 ends[8];             // концы асфальта у щебёночных дорог: точка и направление наружу
#ifdef PAINT
uniform vec3 paint : source_color = vec3(0.72);
uniform float worn = 0.0;
#endif
#ifdef FRINGE
varying float turf;               // 1 — сплошной газон, 0 — степь
#endif
uniform float green_k = 1.0;      // газон: 1 — живой, 0 — выгоревший осенью и зимой
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/ray_trace.gdshaderinc"
varying vec3 wpos;
varying vec3 wnrm;
varying float cy;
varying float cinst;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/land_ground.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
#include "res://shaders/road_rough.gdshaderinc"

void vertex() {
#ifdef FRINGE
	turf = COLOR.r;
#endif
	cy = VERTEX.y; cinst = fract(sin(dot(MODEL_MATRIX[3].xz, vec2(12.9898, 78.233))) * 43758.5453);
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (kind != 3 && snow_state.x > 0.001) VERTEX.y += sw_depth(wpos.xz, 0.0, kind == 0 ? sw_map(wpos.xz).y * 0.6 : 0.0);
}
void smp(vec2 uv, vec2 ux, vec2 uy, float ang, out vec3 c, out vec2 g, out vec3 a) {
	float s = sin(ang), k = cos(ang); mat2 R = mat2(vec2(k, s), vec2(-s, k)); uv = R * uv; ux = R * ux; uy = R * uy;
	c = textureGrad(tx_d, uv, ux, uy).rgb; vec3 n = textureGrad(tx_n, uv, ux, uy).rgb * 2.0 - 1.0; a = textureGrad(tx_a, uv, ux, uy).rgb; g = transpose(R) * vec2(n.x, -n.y);
}
// Случайная укладка снимка шестиугольниками (без повторов): три соседние ячейки со своим сдвигом и поворотом, вес — по яркости зёрен
void hexsmp(vec2 p, float scl, vec2 dx, vec2 dy, out vec3 c, out vec2 g, out vec3 a) {
	vec2 uv = p / scl, st = mat2(vec2(1.0, 0.0), vec2(-0.57735027, 1.15470054)) * uv * 1.15; ivec2 b = ivec2(floor(st)); vec3 t = vec3(fract(st), 0.0); t.z = 1.0 - t.x - t.y; ivec2 v1, v2, v3; vec3 w;
	if (t.z > 0.0) { w = t.zyx; v1 = b; v2 = b + ivec2(0, 1); v3 = b + ivec2(1, 0); } else { w = vec3(-t.z, 1.0 - t.y, 1.0 - t.x); v1 = b + ivec2(1); v2 = b + ivec2(1, 0); v3 = b + ivec2(0, 1); }
	vec3 c1, c2, c3, a1, a2, a3; vec2 g1, g2, g3, h1 = lf_hash2(vec2(v1) + 3.0), h2 = lf_hash2(vec2(v2) + 3.0), h3 = lf_hash2(vec2(v3) + 3.0);
	smp(uv + h1 * 7.0, dx / scl, dy / scl, h1.x * 6.28, c1, g1, a1); smp(uv + h2 * 7.0, dx / scl, dy / scl, h2.x * 6.28, c2, g2, a2); smp(uv + h3 * 7.0, dx / scl, dy / scl, h3.x * 6.28, c3, g3, a3);
	vec3 l = vec3(dot(c1, vec3(0.33)), dot(c2, vec3(0.33)), dot(c3, vec3(0.33))); w = pow(w, vec3(5.0)) * mix(vec3(0.6), vec3(1.4), clamp(l * 4.0, 0.0, 1.0)); w /= w.x + w.y + w.z; c = c1 * w.x + c2 * w.y + c3 * w.z; g = g1 * w.x + g2 * w.y + g3 * w.z; a = a1 * w.x + a2 * w.y + a3 * w.z;
}
// Трещины: граница искажённых ячеек Вороного, рвётся шумом — каждая своя; ширина в метрах
float crack(vec2 p, float cell, float wid, float keep, float pxm) {
	vec2 q = (p + (vec2(lf_noise(p / 0.9), lf_noise(p / 0.9 + 31.0)) - 0.5) * 0.9 + (vec2(lf_noise(p / 0.13), lf_noise(p / 0.13 + 17.0)) - 0.5) * 0.12 + (vec2(lf_noise(p / 0.034 + 7.0), lf_noise(p / 0.034 + 23.0)) - 0.5) * 0.045) / cell, i = floor(q), f = fract(q); float d1 = 9.0, d2 = 9.0;
	for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 o = vec2(float(x), float(y)); float d = length(o + lf_hash2(i + o + 71.0) - f); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
	float e = (d2 - d1) * cell * 0.5, m = smoothstep(keep, keep + 0.10, lf_noise(p / 6.0 + 91.0) * 0.7 + lf_noise(p / 1.7 + 13.0) * 0.3), hw = wid * (0.25 + 0.75 * lf_noise(p / 0.35 + 5.0) + 0.55 * (lf_noise(p / 0.022 + 51.0) - 0.5)); return (1.0 - smoothstep(hw, hw + max(0.003, pxm * 0.8), e)) * m * min(1.0, wid * 2.0 / max(pxm, 1e-4));
}
void fragment() {
	vec3 n = normalize(wnrm), dwx = dFdx(wpos), dwy = dFdy(wpos), c, a; vec2 p = wpos.xz, g; float pxm = max(length(dwx), length(dwy)), rgh = 0.9, spc = 0.35, por = 0.6, hol = 0.0, keep = 1.0;
	float n1 = lf_noise(p / 7.0 + 3.0), n2 = lf_noise(p / 1.9 + 11.0), n3 = lf_noise(p / 23.0 + 5.0);
	if (kind == 0) {
		vec3 rr = rr_asph(p, pxm); n = normalize(mix(n, vec3(0.0, 1.0, 0.0), 0.75)); n = normalize(vec3(-rr.x, 1.0, -rr.y) + n - vec3(0.0, 1.0, 0.0));      // волны, просадки у люков и над траншеями
		vec2 g2; vec3 c2, a2; hexsmp(p, 2.0, dwx.xz, dwy.xz, c, g, a); float fine = 1.0 - smoothstep(0.004, 0.030, pxm);
		float l = dot(c, vec3(0.33)); c = mix(vec3(l), c, 0.45); float mot = (lf_noise(p / 0.40 + 21.0) - 0.5) * 0.22 + (lf_noise(p / 0.11 + 47.0) - 0.5) * 0.30 + (lf_noise(p / 0.030 + 77.0) - 0.5) * 0.46 * (1.0 - smoothstep(0.010, 0.040, pxm)) + (lf_noise(p / 0.0095 + 9.0) - 0.5) * 0.60 * fine; c = vec3(0.046) + (c - vec3(0.046)) * mix(0.62, 0.95, fine); c = max(c * (1.0 + mot), vec3(0.006));
		float age = n3 * 0.6 + n1 * 0.4, sy = p.y + (lf_noise(p / 1.7 + 71.0) - 0.5) * 0.10 + (lf_noise(p / 0.16 + 33.0) - 0.5) * 0.035 + (lf_noise(p / 0.035 + 5.0) - 0.5) * 0.012, seam_x = abs(fract(sy / 3.75 + 0.27) - 0.5) * 3.75, sy_px = abs(dwx.z) + abs(dwy.z);                      // вяжущее выгорает пятнами; полосы укладчика 3,75 м
		c = c * mix(1.62, 2.05, smoothstep(0.25, 0.80, age)) + mix(0.004, 0.024, smoothstep(0.3, 0.8, age)); c *= vec3(1.165, 1.130, 1.070); c *= mix(0.90, 1.08, n2);
		float band = lf_hash2(vec2(floor(p.y / 3.75 + 0.77), 3.0)).x; c *= mix(0.93, 1.07, band); { float sd0 = abs(seam_x - 1.875), hw = 0.0045 * smoothstep(0.30, 0.75, lf_noise(p / 0.55 + 15.0)) + 0.0012; float sk = (1.0 - smoothstep(hw, hw + 0.006 + sy_px * 0.6, sd0)) * min(1.0, (hw * 2.0 + 0.006) / max(sy_px, 1e-4)); c *= 1.0 - 0.80 * sk; c *= 1.0 - 0.10 * (1.0 - smoothstep(0.0, 0.10, sd0)); }
		float trk = 0.0; if (p.y > 134.0 && p.y < 146.2) { float t1 = abs(abs(p.y - 140.0) - 2.9); trk = exp(-pow((t1 - 0.95) / 0.42, 2.0)); c *= 1.0 - 0.16 * trk * (0.6 + 0.4 * n2); }      // накат колёс
		vec2 q = p / vec2(17.0, 13.0), ci = floor(q), f = fract(q); vec2 h = lf_hash2(ci + 17.0), sz = 0.07 + 0.13 * lf_hash2(ci + 5.0), pc = 0.3 + 0.4 * lf_hash2(ci + 29.0);      // редкие карты ремонта: свежая смесь, залитый битумом шов
		if (h.x > 0.72) { vec2 d = abs(f - pc) - sz; float e = max(d.x * 17.0, d.y * 13.0) + (lf_noise(p * 5.0) - 0.5) * 0.03, in_k = 1.0 - smoothstep(-0.006, 0.006 + pxm, e), seam = 1.0 - smoothstep(0.014, 0.026 + pxm, abs(e)); vec3 cp = mix(vec3(0.030), c, 0.45) * mix(0.9, 1.6, h.y); c = mix(c, cp, in_k); c = mix(c, vec3(0.010), seam * 0.75 * smoothstep(0.25, 0.5, lf_noise(p / 0.4))); keep = 1.0 - in_k; rgh = 0.8; }
		float cr = max(crack(p, 5.2, 0.0055, 0.46, pxm), max(crack(p + 40.0, 0.75, 0.0024, 0.64, pxm) * 0.75, crack(p + 90.0, 2.1, 0.0032, 0.56, pxm) * 0.85)) * keep; float tar = crack(p + 113.0, 9.5, 0.010, 0.70, pxm) * keep * mix(0.30, 1.0, smoothstep(0.30, 0.62, lf_noise(p / 0.8 + 61.0)));      // трещины и залитые мастикой швы
		c = mix(c, mix(vec3(0.012, 0.010, 0.008), vec3(0.060, 0.048, 0.036), lf_noise(p / 0.21 + 3.0)), cr * 0.88); g *= 1.0 - 0.5 * cr; c = mix(c, vec3(0.012, 0.0115, 0.011), tar * 0.85); g *= 1.0 - 0.8 * tar;
		float stall = smoothstep(149.0, 150.5, p.y) * smoothstep(158.8, 157.4, p.y) * smoothstep(133.5, 132.0, p.x) + step(368.0, p.x) * (1.0 - smoothstep(0.5, 0.8, abs(p.y - 149.6)) + 1.0 - smoothstep(0.5, 0.8, abs(p.y - 165.4)));      // масло — только под моторами на местах стоянки
		vec2 oc = floor(p / 0.9), of = fract(p / 0.9) - 0.5 - (lf_hash2(oc + 63.0) - 0.5) * 0.5; float orr = lf_hash2(oc + 7.0).x, oil = step(0.86, orr) * (1.0 - smoothstep(0.05, 0.10 + 0.20 * (orr - 0.8) * 5.0, length(of) + (lf_noise(p / 0.09) - 0.5) * 0.10)) * clamp(stall, 0.0, 1.0); c *= 1.0 - 0.62 * oil;
		{ float dr = 0.0; for (int i = 0; i < 2; i++) { float cs = i == 0 ? 0.42 : 1.9; vec2 dc = floor(p / cs + float(i) * 7.3), df = fract(p / cs + float(i) * 7.3) - 0.5, dh = lf_hash2(dc + 131.0), dj = (lf_hash2(dc + 77.0) - 0.5) * 0.6; float cl = i == 0 ? mix(0.035, 0.62, clamp(stall, 0.0, 1.0) * smoothstep(0.45, 0.75, lf_noise(p / 1.1 + 87.0))) : 0.34, r = (i == 0 ? mix(0.010, 0.050, dh.y * dh.y) : mix(0.015, 0.085, dh.y * dh.y)); float dd = length((df - dj) * cs) + (lf_noise(p / 0.028 + 3.0) - 0.5) * r * 0.9; dr = max(dr, step(1.0 - cl, dh.x) * (1.0 - smoothstep(r * 0.7, r * 1.15 + pxm * 0.5, dd)) * mix(0.45, 1.0, fract(dh.x * 37.0))); } c *= 1.0 - 0.58 * dr; oil = max(oil, dr * 0.5); }
		float edge = 0.0; edge = smoothstep(0.9, 0.0, abs(p.y - 135.3)) * 0.8 + smoothstep(0.8, 0.0, abs(p.y - 146.1)) * 0.7 + smoothstep(0.7, 0.0, abs(p.y - 157.0)) * 0.5; float dst = clamp((smoothstep(118.0, 100.0, p.x) * 0.5 + edge * smoothstep(0.30, 0.65, lf_noise(p / vec2(2.6, 0.7) + 3.0)) + smoothstep(0.55, 0.85, n1) * 0.22) * (1.15 - a.r * 0.5), 0.0, 0.75) * (1.0 - 0.7 * ground_wet);
		c = mix(c, vec3(0.215, 0.196, 0.168), dst * 0.42); rgh = mix(mix(0.80, 0.93, smoothstep(0.02, 0.16, l)), 0.95, dst); rgh = mix(rgh, 0.42, max(oil, tar) * 0.7); spc = 0.42; por = 0.35;
		float gv = 0.0; for (int i = 0; i < 8; i++) { vec2 v = p - ends[i].xy; if (dot(v, v) > 2500.0) continue; float al = -dot(v, ends[i].zw), ac = dot(v, vec2(-ends[i].w, ends[i].z)), wh = exp(-pow((abs(abs(ac) - 2.9) - 0.95) / 0.55, 2.0));
			float rch = 5.0 + 6.0 * lf_noise(vec2(ac * 0.9, 3.7)) + 7.0 * wh + (lf_noise(p / 0.6) - 0.5) * 5.0; gv = max(gv, (1.0 - smoothstep(0.0, rch, al)) * step(abs(ac), 14.0)); }      // щебень и пыль с дороги вынесены колёсами языками
		float cb = texture(curb_map, (p - vec2(88.0, 82.0)) / vec2(330.0, 170.0)).r, sd = lf_road(p) + (lf_noise(p / 1.3 + 4.0) - 0.5) * 1.1 + (lf_noise(p / 0.34 + 9.0) - 0.5) * 0.5; gv = max(gv, smoothstep(-1.9, -0.15, sd) * (1.0 - smoothstep(0.05, 0.45, cb)));      // край без борта выкрошен и засыпан
		{ float gr = smoothstep(0.62, 1.0, cb) * (0.35 + 0.9 * lf_noise(p / vec2(1.1, 1.1) + 60.0)) * (1.0 - smoothstep(0.02, 0.2, pxm) * 0.4); c = mix(c, vec3(0.105, 0.092, 0.074), clamp(gr * 0.55, 0.0, 0.6)); }      // намытая грязь вдоль камня
		// кромка без бортового камня не бывает ровной: край выкрошен языками (под ним грунт), перед ним пыль и крошка того же тона, что у грунта, — переход плавный
		{ float er = lf_road(p), bare = 1.0 - smoothstep(0.05, 0.25, cb);
			if (bare > 0.5 && er > -1.35 && er < 0.55) { float tongue = smoothstep(0.34, 0.80, lf_noise(p / 1.15 + 31.0)), bite = 0.50 + 0.45 * tongue + 0.22 * lf_noise(p / 0.36 + 12.0) + 0.12 * lf_noise(p / 0.10 + 2.0); if (er > -bite) discard; }
			float dk = bare * smoothstep(-2.4, -0.75, er + (lf_noise(p / 0.9 + 44.0) - 0.5) * 1.3 + (lf_noise(p / 0.23 + 7.0) - 0.5) * 0.45) * (1.0 - smoothstep(0.55, 0.9, er));
			c = mix(c, vec3(0.330, 0.292, 0.238) * (0.78 + 0.44 * lf_noise(p / 0.055 + 3.0)) * (0.86 + 0.28 * lf_noise(p / 0.45 + 9.0)), dk * (0.45 + 0.45 * smoothstep(0.35, 0.65, lf_noise(p / 0.17 + 19.0)))); rgh = mix(rgh, 0.95, dk); g *= 1.0 - 0.35 * dk; }
		if (gv > 0.004) { DgS B = dg_sample(dg_pad_d, dg_pad_n, dg_pad_a, p / 2.3, dwx.xz / 2.3, dwy.xz / 2.3, vec2(0.0), 0.0); float gk = smoothstep(0.62, 0.80, gv * 1.25 + (B.a.b - 0.5) * 0.7 * fine + (n2 - 0.5) * 0.25); c = mix(c, vec3(0.262, 0.232, 0.190), clamp(gv * 0.75, 0.0, 0.7)); c = mix(c, B.c * vec3(1.02, 1.0, 0.95), gk); g = mix(g, B.g, gk); a = mix(a, B.a, gk); rgh = mix(rgh, 0.94, max(gk, gv)); } hol = max(smoothstep(0.62, 0.80, n1 * 0.7 + n2 * 0.3) * 0.35, smoothstep(0.0015, 0.0090, rr.z + (n2 - 0.5) * 0.002)); g *= 0.75 * fine;
#ifdef PAINT
		// Разметка: краска валиком по зерну. Колёса снимают её с вершин зёрен, она лопается по трещинам и отлетает чешуйками; UV — метры вдоль и поперёк, UV2 — размер полосы
		float t2 = p.y > 148.0 && p.y < 158.0 ? exp(-pow((abs(abs(p.y - 153.2) - 1.8) - 0.85) / 0.42, 2.0)) : 0.0, tk = max(trk, t2), hb = clamp((a.r - 0.45) * 2.2, 0.0, 1.0);
		float ed = min(min(UV.x, UV2.x - UV.x), min(UV.y, UV2.y - UV.y)) - 0.016 + (lf_noise(p / 0.42 + 61.0) - 0.5) * 0.030 + (lf_noise(p / 0.050 + 14.0) - 0.5) * 0.016 + (0.5 - hb) * 0.012 * fine;
		vec2 q1 = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80)) * p, q2 = mat2(vec2(0.42, 0.91), vec2(-0.91, 0.42)) * p; q1 += (vec2(lf_noise(q2 / 0.071), lf_noise(q2 / 0.071 + 40.0)) - 0.5) * 0.06; q2 += (vec2(lf_noise(q1 / 0.033 + 9.0), lf_noise(q1 / 0.033 + 71.0)) - 0.5) * 0.028;
		float wr = 0.20 + worn + 0.36 * tk * (0.55 + 0.9 * n2) + (lf_noise(q1 / 1.5 + 51.0) - 0.5) * 0.42 + (lf_noise(q2 / 0.41 + 23.0) - 0.5) * 0.34 + (lf_noise(q1 / 0.13 + 37.0) - 0.5) * 0.26, chip = lf_noise(q1 / 0.047 + 87.0) * 0.45 + lf_noise(q2 / 0.021 + 31.0) * 0.33 + lf_noise(q1 / 0.0095) * 0.22;
		float w = mix(0.42, 0.13, fine), k = smoothstep(-w, w, 0.66 - wr + ((0.5 - hb) * 0.95 + (chip - 0.5) * 0.75) * mix(0.45, 1.0, fine)); k *= (1.0 - cr * 0.95) * (1.0 - tar * 0.9) * (1.0 - clamp(gv * 1.5, 0.0, 1.0)) * keep;
		k *= smoothstep(-0.003 - pxm * 0.6, 0.004 + pxm * 0.6, ed); k *= mix(0.94, 0.74, smoothstep(0.15, 0.75, wr));      // истёртая плёнка просвечивает
		float smear = smoothstep(0.46, 0.80, lf_noise(vec2(p.x / 2.3, p.y / 0.045))) * tk, foot = smoothstep(0.55, 0.85, lf_noise(p / 0.24 + 133.0));
		vec3 pc2 = paint * mix(0.80, 1.06, lf_noise(p / 0.9 + 19.0)) * mix(0.90, 1.03, chip); pc2 = mix(pc2, vec3(0.255, 0.232, 0.195), clamp(dst * 0.55 + 0.24 + 0.16 * n2, 0.0, 0.62)); pc2 *= 1.0 - 0.50 * smear - 0.16 * foot; pc2 *= mix(0.72, 1.0, clamp(0.35 + hb, 0.0, 1.0));
		c = pc2; g *= 0.62; rgh = 0.68; ALPHA = clamp(k, 0.0, 1.0);
#endif
	} else if (kind == 1 || kind == 4) {
		float s0 = sin(pav_ang), k0 = cos(pav_ang); mat2 R = mat2(vec2(k0, s0), vec2(-s0, k0)); smp((R * p) / pav_scl, (R * dwx.xz) / pav_scl, (R * dwy.xz) / pav_scl, 0.0, c, g, a); g = transpose(R) * g; vec2 cell = floor(R * p / pav_unit); float tn = lf_hash2(cell + 9.0).x;
		if (kind == 4) { float red = smoothstep(0.03, 0.10, c.r - max(c.g, c.b) * 1.32); c = mix(c, vec3(dot(c, vec3(0.33))) * vec3(1.04, 1.0, 0.94) * 1.25, red * (1.0 - pav_red)); }      // цветная полоса снимка — только на площадках
		c = mix(vec3(dot(c, vec3(0.33))), c, pav_sat) * pav_tone; c *= mix(0.86, 1.13, tn) * mix(0.88, 1.08, n1) * mix(0.94, 1.05, n2); g *= 1.1; float joint = smoothstep(0.55, 0.25, a.r), sand = smoothstep(0.45, 0.8, n3 * 0.5 + n2 * 0.5);
		c = mix(c, vec3(0.250, 0.215, 0.165), clamp(joint * 0.55 + sand * 0.22, 0.0, 0.7)); c = mix(c, vec3(0.055, 0.075, 0.026), joint * smoothstep(0.62, 0.80, lf_noise(p / 1.4 + 77.0)) * 0.6); c *= 1.0 - 0.28 * smoothstep(0.60, 0.80, lf_noise(p / 0.55 + 41.0) * 0.55 + lf_noise(p / 2.7) * 0.45);
		rgh = clamp(a.g, 0.72, 0.95); por = 0.5; hol = smoothstep(0.72, 0.88, n1) * 0.4;
	} else if (kind == 2) {
		hexsmp(p, 2.5, dwx.xz, dwy.xz, c, g, a); float l = dot(c, vec3(0.33)), gk = smoothstep(-0.01, 0.06, c.g - c.r * 0.93); vec3 dirt = c * vec3(0.95, 0.80, 0.62) * 0.75, gr = mix(vec3(0.052, 0.068, 0.035), vec3(0.094, 0.106, 0.064), n2) * clamp(l / 0.11, 0.4, 1.9);
		c = mix(dirt, mix(c * vec3(0.36, 0.70, 0.30), gr, 0.75), clamp(0.80 + gk * 0.20, 0.0, 1.0) * mix(0.25, 1.0, green_k)); c = mix(c, dirt * 1.1, smoothstep(0.66, 0.84, n1 * 0.6 + n2 * 0.4) * 0.6); rgh = 0.96; por = 1.0; spc = 0.15;
#ifdef FRINGE
		c = mix(c * vec3(1.35, 1.08, 0.95), c, smoothstep(0.35, 0.95, turf));      // к краю трава суше и реже
#endif
	} else {
		vec3 aw = abs(n); vec2 uv = aw.y > 0.6 ? p : vec2(aw.x > aw.z ? p.y : p.x, wpos.y), ux = aw.y > 0.6 ? dwx.xz : vec2(aw.x > aw.z ? dwx.z : dwx.x, dwx.y), uy = aw.y > 0.6 ? dwy.xz : vec2(aw.x > aw.z ? dwy.z : dwy.x, dwy.y);
		smp(uv / 1.4 + cinst * 7.0, ux / 1.4, uy / 1.4, 0.0, c, g, a); if (aw.y <= 0.6) g *= 0.35; { float kl = dot(c, vec3(0.33)); c = mix(vec3(kl), c, 0.30); c = mix(vec3(0.27, 0.262, 0.245), c, 0.45) * mix(0.74, 1.0, cinst); c *= 0.80 + 0.36 * lf_noise(uv / 0.45 + cinst * 31.0) + 0.16 * (lf_noise(uv / 0.05 + 3.0) - 0.5); } { float wh = step(366.5, p.x) * step(146.6, p.y) * step(p.y, 169.0) * step(p.x, 412.0);      // стоянка: бортовой камень побелен известью; побелка стёрта подошвами и шинами, сбита с рёбер, снизу забрызгана
			if (wh > 0.5) { float wk = lf_noise(uv / 0.62 + cinst * 19.0) * 0.45 + lf_noise(uv / 0.13 + 41.0) * 0.33 + lf_noise(uv / 0.027 + 7.0) * 0.22; wk = smoothstep(0.30, 0.52, wk + 0.10 - 0.10 * aw.y - 0.18 * (1.0 - smoothstep(0.03, 0.12, cy))); c = mix(c, vec3(0.62, 0.605, 0.57) * mix(0.82, 1.05, lf_noise(uv / 0.31 + 5.0)), wk * 0.86); g *= 1.0 - 0.4 * wk; } }
		c = mix(c, vec3(0.20, 0.172, 0.135), (1.0 - smoothstep(0.02, 0.20, cy)) * 0.65 * (1.0 - aw.y)); rgh = 0.92; por = 0.7;
	}
	vec3 nd = normalize(n + (kind == 3 && abs(n.y) <= 0.6 ? vec3(g.x * abs(n.z), -g.y, g.x * abs(n.x)) : vec3(g.x, 0.0, g.y)) * 0.9);
	c = clamp(c, vec3(0.008), vec3(0.8)); float dfall = textureLod(dust_map, p / 2000.0 + 0.5, 0.0).r; c = mix(c, vec3(0.300, 0.262, 0.212), dfall * 0.55);
	float sn = 0.0, sdp = 0.0, up = smoothstep(0.55, 0.85, n.y);
	if (snow_state.x > 0.001) { sdp = sw_depth(p, 0.0, kind == 0 ? sw_map(p).y * 0.6 : 0.0); sn = smoothstep(0.0, 0.03, sdp * (1.0 + 0.5 * sw_wave(p * 1.7)) - 0.004) * up; }
	float nmk = 1.0;
#ifdef FRINGE
	{ float e = turf + (lf_noise(p / 1.7 + 3.0) - 0.5) * 0.62 + (lf_noise(p / 0.42 + 8.0) - 0.5) * 0.36 + (lf_noise(p / 0.11 + 5.0) - 0.5) * 0.30 * (1.0 - smoothstep(0.02, 0.08, pxm)); ALPHA = smoothstep(0.28, 0.62, e) * smoothstep(0.0, 0.12, turf) * (1.0 - 0.0 * sn); }
#endif
	if (snow_state.y > 0.01) ice_look(p, (1.0 - sn) * up, pxm, c, rgh, spc, nd, n);
	if (sn > 0.003) snow_look(p, sdp, sn, pxm, sw_map(p).y * 0.4, 0.12 * sw_map(p).y, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), texture(snow_d, p * 0.5).rgb, c, rgh, spc, nd, n, 0.0);
	{ float st = sw_stream(p, anim_time, length(VERTEX)) * up; c = mix(c, vec3(0.86, 0.88, 0.91), st); }
	vec3 nv = NORMAL, nd_v = normalize((VIEW_MATRIX * vec4(nd, 0.0)).xyz) - normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ground_water(c, rgh, spc, nmk, nv, wpos + vec3(0.0, (kind == 0 ? 0.0 : 0.15) + (a.r - 0.6) * 0.01 + sn * 0.3, 0.0), por, hol * (1.0 - sn) * up, 0.0, 0.0, VIEW_MATRIX);
	c = clamp(c, vec3(0.012), vec3(0.85)); float ao = mix(1.0, a.r, 0.8);
	EMISSION = cloud_light(wpos) * lg_bounce(c, nd, ao, sun_k * (1.0 - sn)); ALBEDO = min(c * cloud_light(wpos), vec3(1.0)); if (rgh < 0.30) { vec3 rn_ = normalize(mat3(INV_VIEW_MATRIX) * normalize(nv + nd_v * clamp(nmk, 0.0, 1.0))); EMISSION += rt_wet(wpos, rn_, CAMERA_POSITION_WORLD, rgh, spc); }
	ROUGHNESS = rgh; SPECULAR = spc; NORMAL = normalize(nv + nd_v * clamp(nmk, 0.0, 1.0)); AO = max(ao, 0.45); AO_LIGHT_AFFECT = 0.25;
}
