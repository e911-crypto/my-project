shader_type spatial;
// Бельё на верёвке. Угол отклонения — из равновесия полотна в потоке: q·cos²θ = m·g·sinθ (q — напор ветра поперёк полотна, m — масса метра ткани с водой);
// мокрое тяжелее и темнее, на морозе схватывается льдом и стоит колом. Верёвка провисает под грузом и ходит вместе с бельём.
// UV — место на вещи: x вдоль верёвки от середины вещи, y вниз, м. UV2 — до кромки и до ближайшей прищепки, м. CUSTOM0 — середина вещи на верёвке, длина, фаза, вид
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/wind_global.gdshaderinc"
#include "res://shaders/cloud_shadow.gdshaderinc"
uniform float wet = 0.0;          // 1 — только что повесили
uniform float ice = 0.0;          // 1 — схватилось
uniform float high = 1.98;
uniform float half_len = 3.0;
varying vec3 wp; varying vec3 vcol; varying flat float kind; varying vec2 un;
const float ROPE = 7.0, PEG = 6.0;

vec3 rope(float x, float load) { float k = 1.0 - (x / half_len) * (x / half_len); return vec3(x, high - (0.10 + 0.07 * wet) * k, load * 0.10 * k); }
float lean(vec3 w, float gu) { float v = w.z * 0.65 * mix(0.55, 1.2, gu), r = 0.72 * v * abs(v) / ((0.19 + 0.30 * wet) * 9.81); return abs(r) < 1e-3 ? r : asin((sqrt(1.0 + 4.0 * r * r) - 1.0) / (2.0 * r)); }
// Точка полотна: x — на вещи, s — вниз от верёвки
vec3 cloth(vec2 p, vec4 it, vec3 w, float th, float off) {
	float L = it.y, ws = length(w.xz) * 0.65, soft = 1.0 - ice, a = (0.05 + 0.42 * smoothstep(1.0, 9.0, ws)) * soft * mix(1.0, 0.55, wet), t = wind_run.z * 0.55 + it.z * 6.3; vec3 o = rope(it.x + p.x, th); float h = p.y / 8.0; vec2 c = vec2(0.0); float an = th;
	for (int i = 0; i < 8; i++) { float s = (float(i) + 0.5) * h, k = s / L; an = th * mix(1.0, 0.35, ice) * (0.82 + 0.25 * k) + a * k * sin(5.2 * k - t * 2.6 + p.x * 2.4 + it.z * 9.0) + a * 0.45 * k * k * sin(11.0 * k - t * 5.1 - p.x * 5.0); c += vec2(sin(an), -cos(an)) * h; }
	float f = (0.010 + 0.006 * wet) * smoothstep(0.0, 0.25, p.y) * (0.5 + 0.8 * p.y / L), fold = f * (sin(p.x * 31.0 + it.z * 40.0 + sin(p.y * 5.0 + it.z * 17.0) * 0.9) + 0.5 * sin(p.x * 67.0 + it.z * 11.0 - p.y * 3.0)) + off;      // продольные складки от прищепок
	return o + vec3(clamp(w.x * 0.010 / (0.4 + wet), -0.22, 0.22) * p.y * soft, c.y, c.x) + vec3(0.0, sin(an), cos(an)) * fold;
}
void vertex() {
	vec4 it = CUSTOM0; kind = it.w; vcol = COLOR.rgb; un = UV; vec3 w = inverse(mat3(MODEL_MATRIX)) * wind_vec; vec3 at = (MODEL_MATRIX * vec4(it.x, 1.5, 0.0, 1.0)).xyz; float th = lean(w, wd_gust(at.xz));
	if (kind > 5.5) { float a = kind > 6.5 ? 0.0 : th * 0.7, ca = cos(a), sa = sin(a); vec3 v = VERTEX, n = NORMAL; v = vec3(v.x, v.y * ca + v.z * sa, -v.y * sa + v.z * ca); NORMAL = vec3(n.x, n.y * ca + n.z * sa, -n.y * sa + n.z * ca); VERTEX = rope(it.x + UV.x, th) + v; }
	else {
		float dr = 0.16 * min(UV2.y, 0.30) * exp(-UV.y * 2.5) * (0.6 + 0.4 * wet); vec2 p = UV; float o = VERTEX.z; const float e = 0.012; vec3 a = cloth(p, it, w, th, o), b = cloth(p + vec2(e, 0.0), it, w, th, o), c = cloth(p + vec2(0.0, e), it, w, th, o);
		VERTEX = a - vec3(0.0, dr, 0.0); NORMAL = normalize(cross(c - a, b - a)) * (o < -1e-5 ? -1.0 : 1.0); TANGENT = normalize(b - a); BINORMAL = normalize(cross(NORMAL, TANGENT));
	}
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
float hs(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float ns(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hs(i), hs(i + vec2(1.0, 0.0)), f.x), mix(hs(i + vec2(0.0, 1.0)), hs(i + vec2(1.0, 1.0)), f.x), f.y); }
void fragment() {
	vec3 c = vcol; float r = 0.92, back = 0.0, sp = 0.2; vec2 p = un; float px = length(fwidth(p));
	if (kind < 5.5) {
		if (kind > 0.5 && kind < 1.5) { float s = abs(fract(p.x / 0.055) - 0.5) * 2.0; c = mix(c, vec3(0.80, 0.80, 0.78), smoothstep(0.45 - px * 20.0, 0.55 + px * 20.0, s)); }      // полосатый тик
		else if (kind > 1.5 && kind < 2.5) { float a = step(0.5, fract(p.x / 0.09)), b = step(0.5, fract(p.y / 0.09)); c *= mix(0.55, 1.25, (a + b) * 0.5); }      // клетка
		else if (kind > 2.5 && kind < 3.5) { float b = max(1.0 - smoothstep(0.024, 0.026, abs(p.y - 0.30)), 1.0 - smoothstep(0.024, 0.026, abs(p.y - 0.80))); c = mix(c, vec3(0.62, 0.63, 0.62), b); r = mix(r, 0.35, b); }      // спецовка: световозвращающие полосы
		else if (kind > 3.5 && kind < 4.5) { float b = 1.0 - smoothstep(0.030, 0.034, abs(p.y - 0.10)); c = mix(c, c * 0.62 + 0.18, b); c *= 0.86 + 0.28 * ns(p * 420.0) * (1.0 - smoothstep(0.0008, 0.003, px)); }      // махровое
		float fine = 1.0 - smoothstep(0.0004, 0.0016, px); c *= 1.0 + (0.5 * (sin(p.x * 5200.0) * sin(p.y * 5200.0))) * 0.10 * fine;      // переплетение нитей видно только вплотную
		float hem = smoothstep(0.024, 0.021, UV2.x) , st = smoothstep(0.0022, 0.0010, abs(UV2.x - 0.021)); c *= 1.0 - 0.10 * hem - 0.22 * st * (1.0 - smoothstep(0.001, 0.004, px));
		vec2 q = p * vec2(9.0, 4.0) + kind; float e = 0.05, n0 = ns(q) + 0.5 * ns(q * 2.7), nx = ns(q + vec2(e, 0.0)) + 0.5 * ns((q + vec2(e, 0.0)) * 2.7), ny = ns(q + vec2(0.0, e)) + 0.5 * ns((q + vec2(0.0, e)) * 2.7); vec2 g = vec2(nx - n0, ny - n0) / e * 0.16;      // помятость
		NORMAL = normalize(NORMAL - TANGENT * g.x + BINORMAL * g.y);
		float w = clamp(wet * 1.35 - 0.35 * (1.0 - smoothstep(0.0, 1.0, p.y)) + (ns(p * 6.0) - 0.5) * 0.35 * wet * (1.0 - wet) * 4.0, 0.0, 1.0);      // сохнет сверху вниз
		c *= mix(1.0, 0.52, w); r = mix(r, 0.62, w); back = mix(0.42, 0.55, w) * (1.0 - 0.5 * hem); c = mix(c, vec3(0.78, 0.80, 0.83), ice * w * 0.22);
	} else if (kind < 6.5) { r = 0.75; c *= 0.85 + 0.3 * ns(p * 300.0); } else { c *= 0.75 + 0.5 * step(0.5, fract(p.x * 55.0 + p.y)); }
	ALBEDO = c * cloud_light(wp); ROUGHNESS = r; SPECULAR = sp; BACKLIGHT = c * back; if (!FRONT_FACING) NORMAL = -NORMAL;
}
