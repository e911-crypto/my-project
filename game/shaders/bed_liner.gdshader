shader_type spatial;
// Обшивка кузова изнутри: листы днища и бортов под ударами породы. w_floor, w_side — износ 0…1 (WearSystem: остаток листа 16 → 8 мм).
// Лист между рёбрами жёсткости прогибается, от крупных кусков остаются вмятины — их число и глубина растут с износом; краска стирается, по ходу ссыпания порода полирует сталь до блеска,
// в затишье — ржавчина и присохший грунт, в дождь во вмятинах стоит вода. Размеры вмятин и ход истирания — ОЦЕНКА.
render_mode diffuse_burley;
#include "res://shaders/ground_water.gdshaderinc"
instance uniform float w_floor = 0.0;
instance uniform float w_side = 0.0;
const float LIFT = 0.046;      // новый лист стоит на столько выше корпуса — запас на прогиб и вмятины
varying vec2 q; varying float ed; varying float up; varying float flr; varying vec3 wq;
float hs(vec2 p) { return rf_h(p + 13.7); }
// глубина прогиба и вмятин, м
float dent(vec2 p, float f, float w) {
	float s = sin(3.14159 * (p.y + 0.35) / 0.69), d = s * s * 0.017 * smoothstep(0.05, 1.0, w) * (0.35 + 1.1 * rf_n(p * vec2(0.9, 1.4) + 7.0));
	p += (vec2(rf_n(p * 1.3 + 31.0), rf_n(p * 1.3 + 57.0)) - 0.5) * 0.60 + (vec2(rf_n(p * 5.0 + 3.0), rf_n(p * 5.0 + 19.0)) - 0.5) * 0.10;      // вмятины не круглые: кусок бьёт ребром, лист тянет соседние места
	for (int k = 0; k < 3; k++) { float c = k == 0 ? 1.25 : (k == 1 ? 0.66 : 0.34), dp = k == 0 ? 0.027 : (k == 1 ? 0.012 : 0.0032); vec2 g = p / c + float(k) * 3.1, i = floor(g); for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) {
		vec2 n = i + vec2(float(a), float(b)); float h = hs(n), on = smoothstep(h * 0.92, h * 0.92 + 0.16, w * mix(0.55, 1.0, f) + 0.03); if (on <= 0.0) continue; vec2 o = g - n - 0.25 - 0.5 * vec2(hs(n + 5.0), hs(n + 11.0)); float an = hs(n + 3.0) * 6.283; o = mat2(vec2(cos(an), sin(an)), vec2(-sin(an), cos(an))) * o; o.x *= 1.0 + 1.3 * hs(n + 21.0);
		float r = 0.34 + 0.40 * hs(n + 17.0), e = clamp(1.0 - dot(o, o) / (r * r), 0.0, 1.0); d += dp * on * (0.25 + 0.95 * hs(n + 9.0) * hs(n + 27.0) * 1.6) * e * e * (3.0 - 2.0 * e); } }
	return clamp(d, -0.004, LIFT - 0.004);
}
void vertex() {
	q = UV; ed = UV2.x; up = UV2.y; flr = step(UV.x, 5.0) * step(-5.0, UV.x); float w = mix(w_side * mix(1.0, 0.35, smoothstep(0.5, 1.8, up)), w_floor, flr), k = smoothstep(0.05, 0.22, ed); VERTEX += NORMAL * k * (LIFT - dent(q, flr, w)); wq = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	float w = mix(w_side * mix(1.0, 0.35, smoothstep(0.5, 1.8, up)), w_floor, flr), px = length(fwidth(q)), k = smoothstep(0.05, 0.22, ed), d = dent(q, flr, w), h = max(0.012, px); float dx = dent(q + vec2(h, 0.0), flr, w) - d, dy = dent(q + vec2(0.0, h), flr, w) - d;
	if (ed < 0.052 + 0.060 * rf_n(q * 5.0 + 41.0) + 0.028 * rf_n(q * 17.0)) discard;      // истирание кончается рваной кромкой, дальше — краска в углу
	vec3 X = dFdx(VERTEX), Y = dFdy(VERTEX); vec2 ux = dFdx(q), uy = dFdy(q); float det = ux.x * uy.y - ux.y * uy.x; vec3 n = NORMAL; vec3 ng = normalize(cross(Y, X)); if (dot(ng, n) < 0.0) ng = -ng;
	vec3 tu = normalize(X * uy.y - Y * ux.y) * sign(det + 1e-12), tv = normalize(Y * ux.x - X * uy.x) * sign(det + 1e-12);
	// царапины вдоль ссыпания: у днища — к хвосту, у бортов — косо вниз и к хвосту
	vec2 s = flr > 0.5 ? q : mat2(vec2(0.93, 0.37), vec2(-0.37, 0.93)) * q; float fn = 1.0 - smoothstep(0.004, 0.02, px); float g1 = rf_n(vec2(s.x * 38.0, s.y * 0.9)), g2 = rf_n(vec2(s.x * 150.0, s.y * 2.6 + 5.0)), g3 = rf_n(vec2(s.x * 420.0, s.y * 7.0)); float scr = (g1 - 0.5) * 0.5 + ((g2 - 0.5) * 0.6 + (g3 - 0.5) * 0.4) * fn;
	n = normalize(n + (tu * dx + tv * dy) / h * k + tu * (g2 - 0.5) * 0.10 * fn);
	float low = smoothstep(0.004, 0.030, d) , pat = rf_n(q * 1.7) * 0.5 + rf_n(q * 6.3 + 4.0) * 0.3 + rf_n(q * 23.0) * 0.2;
	float exp_ = flr > 0.5 ? mix(0.75, 1.0, smoothstep(2.0, 0.3, abs(q.x))) : smoothstep(1.9, 0.3, up + (pat - 0.5) * 0.9);      // где порода трётся
	float bare = smoothstep(0.42, 0.58, pat * 0.55 + scr * 0.35 + exp_ * (0.22 + 1.4 * smoothstep(0.0, 0.22, w)) * 0.55 - 0.10);
	float pol = bare * smoothstep(0.35, 0.85, exp_ * (0.6 + 0.6 * smoothstep(0.0, 0.3, w)) + scr * 0.8) * (1.0 - 0.65 * low);
	vec3 paint = vec3(0.60, 0.355, 0.035) * (0.80 + 0.35 * pat), steel = mix(vec3(0.125, 0.112, 0.100), vec3(0.315, 0.300, 0.280), pol) * (0.84 + 0.42 * (g1 - 0.5)), rust = mix(vec3(0.115, 0.050, 0.022), vec3(0.235, 0.105, 0.040), rf_n(q * 31.0));
	float ru = bare * (1.0 - pol) * smoothstep(0.40, 0.62, rf_n(q * 3.1 + 9.0) * 0.6 + rf_n(q * 14.0) * 0.4); vec3 c = mix(paint, steel, bare); c = mix(c, rust, ru * 0.8);
	float mud = clamp(smoothstep(0.42, 0.10, ed) * 0.9 + low * 0.45 + smoothstep(0.55, 0.78, rf_n(q * 2.3 + 17.0) * 0.6 + rf_n(q * 9.0 + 2.0) * 0.4) * 0.55, 0.0, 1.0) * smoothstep(0.30, 0.62, rf_n(q * 11.0 + 3.0) * 0.5 + rf_n(q * 47.0) * 0.3 + 0.28); c = mix(c, vec3(0.200, 0.165, 0.125) * (0.75 + 0.5 * rf_n(q * 60.0)), mud * 0.85);
	float dst = (0.20 + 0.45 * smoothstep(0.35, 0.75, rf_n(q * 0.8 + 77.0) * 0.6 + rf_n(q * 3.7 + 13.0) * 0.4) + 0.25 * low) * (0.75 + 0.5 * (g2 - 0.5)); c = mix(c, vec3(0.245, 0.212, 0.168), dst * (1.0 - 0.8 * clamp(max(ground_wet, rain_mm * 0.4), 0.0, 1.0)) * bare);      // каменная мука поверх стали: блеск виден только на натёртых гребнях
	float met = bare * (1.0 - ru * 0.8) * (1.0 - mud) * (1.0 - dst) * 0.62, ro = mix(mix(0.62, mix(0.66, 0.44, pol), bare), 0.92, max(mud, ru * 0.7)) + (g2 - 0.5) * 0.12 * fn;
	float wet = clamp(max(ground_wet, rain_mm * 0.4), 0.0, 1.0) * (1.0 - ground_freeze); c *= 1.0 - 0.42 * wet * (1.0 - met); ro = mix(ro, ro * 0.45 + 0.05, wet); float flat_ = smoothstep(0.93, 0.985, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y), pud = flr * flat_ * wet * smoothstep(0.016, 0.022, d) * smoothstep(0.35, 0.75, wet);
	if (pud > 0.0) { vec2 rp = gw_ripples(q * 1.6, anim_time) * ground_rain; n = normalize(mix(n, normalize((VIEW_MATRIX * vec4(-rp.x, 1.0, -rp.y, 0.0)).xyz), pud)); c = mix(c, c * 0.45, pud); ro = mix(ro, 0.04, pud); met *= 1.0 - pud; }
	ALBEDO = c; METALLIC = met; ROUGHNESS = clamp(ro, 0.03, 1.0); SPECULAR = 0.4; NORMAL = n; AO = mix(1.0, 0.72, low * 0.6);
}
