shader_type spatial;
// Вода вдоль бордюра: UV.x — метры от камня, UV.y — метры вдоль нитки, UV2.x — сколько метров лотка уже собрано (знак — куда течёт).
// Ширина потока ~√расхода, по нему бегут косые волны; сухой лоток держит серую полосу ила с рваным краем.
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;
#include "res://shaders/rain_film.gdshaderinc"
global uniform float anim_time;
global uniform float ground_wet;
global uniform float ground_freeze;
uniform float run = 0.0;
varying vec3 w; varying vec3 tv;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float x = UV.x, s = UV.y, q = abs(UV2.x), dir = sign(UV2.x), n1 = rf_n(vec2(s * 0.9, 3.0)) - 0.5, n2 = rf_n(vec2(s * 4.3, 9.0)) - 0.5;
	float ww = (0.05 + 0.115 * sqrt(q)) * sqrt(run) * (1.0 + 0.45 * n1 + 0.18 * n2), edge = 0.012 + 0.02 * run, px = fwidth(x) + 1e-4;
	float wt = run > 0.01 ? 1.0 - smoothstep(ww - edge - px, ww + px, x) : 0.0, dp = clamp(1.0 - x / max(ww, 0.01), 0.0, 1.0);
	float v = (0.30 + 0.09 * sqrt(q)) * mix(0.6, 1.0, run), t = anim_time; vec2 g = vec2(0.0); float crest = 0.0;
	float fd = 1.0 - smoothstep(0.01, 0.06, length(fwidth(w.xz)));
	for (int j = 0; j < 2; j++) {      // две фазы сноса; гребни косые: отражаются от камня
		float f = fract(t / 1.2 + 0.5 * float(j)), k = 1.0 - abs(2.0 * f - 1.0), sa = (s - dir * v * 1.2 * (f - 0.5)) + float(j) * 7.7; vec2 m = vec2(x * 30.0, sa * 5.2 - x * 9.0 * dir); const float e = 0.12;
		float n0 = rf_n(m) + 0.45 * rf_n(m * 2.3 + 5.0), na = rf_n(m + vec2(e, 0.0)) + 0.45 * rf_n((m + vec2(e, 0.0)) * 2.3 + 5.0), nb = rf_n(m + vec2(0.0, e)) + 0.45 * rf_n((m + vec2(0.0, e)) * 2.3 + 5.0); g += vec2(na - n0, nb - n0) / e * k; crest += n0 * k; }
	float wv = s * 26.0 + dir * x * 34.0 + 3.0 * (rf_n(vec2(s * 2.1, x * 9.0 + 1.7)) - 0.5) + dir * t * 1.6, sw = (0.35 + 0.65 * rf_n(vec2(s * 1.3, 31.0))) * dp * run;      // стоячие косые волны от неровностей камня: почти не сносятся
	g += vec2(dir * 0.8, 1.0) * cos(wv) * 0.55 * sw;
	g *= 0.44 * (0.35 + 0.65 * dp) * fd; g += rf_rings(w.xz, t, 0.5 * run) * fd;
	float silt = (1.0 - smoothstep(0.03, 0.10 + 0.13 * sqrt(q / 14.0), x + 0.10 * (rf_n(vec2(x * 9.0, s * 2.1)) - 0.5) + 0.05 * (rf_n(w.xz * 31.0) - 0.5))) * (0.30 + 0.35 * rf_n(vec2(s * 1.7, 21.0)));      // ил и песок у камня
	vec3 mud = mix(vec3(0.235, 0.205, 0.165), vec3(0.080, 0.068, 0.054), clamp(ground_wet, 0.0, 1.0)) * (0.75 + 0.5 * rf_n(w.xz * 47.0)); vec3 water = mix(vec3(0.050, 0.043, 0.034), vec3(0.092, 0.074, 0.052), dp * run);      // вода с дороги мутная
	float foam = smoothstep(1.12, 1.34, crest + 0.10 * sin(wv)) * dp * fd * 0.55 * run; float a = max(wt * (0.55 + 0.40 * dp), silt * 0.75);
	ALBEDO = mix(mud, water, wt) + vec3(0.30, 0.29, 0.27) * foam * wt; ALPHA = a * smoothstep(0.0, 0.006, x); ROUGHNESS = mix(mix(0.95, 0.5, ground_wet), mix(0.055, 0.02, ground_freeze) + foam * 0.5, wt); SPECULAR = mix(0.35, 0.5, wt);
	vec3 T = normalize(dFdx(w) * dFdy(UV.y) - dFdy(w) * dFdx(UV.y)), B = normalize(cross(vec3(0.0, 1.0, 0.0), T));      // T — поперёк лотка, B — вдоль
	vec3 nw = normalize(vec3(0.0, 1.0, 0.0) - (T * g.x + B * g.y) * wt * (1.0 - ground_freeze)); NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
}
