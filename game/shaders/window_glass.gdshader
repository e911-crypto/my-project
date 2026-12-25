shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_back, specular_schlick_ggx, diffuse_lambert, shadows_disabled;
// Стекло окон, дверей и витрин: прозрачность по закону Френеля в обе стороны, отражение неба и помещения, лёгкий зеленоватый тон,
// пыль у нижнего края, в дождь — капли и потёки на уличной стороне (видны и изнутри).
uniform vec3 tint : source_color = vec3(0.93, 0.965, 0.95);   // пропускание
uniform float panes = 2.0;                                     // число отражающих стёкол (стеклопакет — 2)
uniform float dust = 0.35;
uniform bool outdoor = true;
uniform float refl = 1.0;
uniform vec3 smoke : source_color = vec3(0.0);                 // собственный цвет (тонировка, поликарбонат)
uniform float smoke_a = 0.0;
global uniform float ground_rain;
global uniform float ground_wet;
global uniform float rain_mm;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap;
global uniform float ground_freeze;
global uniform float anim_time;
global uniform float room_dim;                                  // 1 — глаз привык к комнате; с дневной улицы внутри темно (EnvironmentCtrl)
#include "res://shaders/ray_trace.gdshaderinc"
#include "res://shaders/glass_water.gdshaderinc"
varying vec3 wp; varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
float h2(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n2(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
// Вода на окне здания: ливневые полосы во всю высоту (их видно и с тридцати метров), вблизи — капли и извилистые ручьи (glass_water.gdshaderinc)
vec3 rain_pane(vec2 u, float t, float k, float rn, float px) {
	vec3 o = gw_glass(u, t, k, rn, 1000.0, vec2(-1.0, 0.0), px); float fr = 1.0 - smoothstep(0.03, 0.14, px); if (fr <= 0.0) return o;
	vec2 q = vec2(u.x * 9.5 + 1.1 * n2(u * vec2(3.0, 2.1)), (u.y + t * 0.34) * 1.9), q2 = vec2(u.x * 21.0 + 0.9 * n2(u * 5.0 + 4.0), (u.y + t * 0.52) * 3.7); const float e = 0.15; float a = k * (0.25 + 0.75 * rn) * fr;
	float s0 = n2(q) * 0.65 + n2(q2) * 0.35, sx = n2(q + vec2(e, 0.0)) * 0.65 + n2(q2 + vec2(e, 0.0)) * 0.35, sy = n2(q + vec2(0.0, e)) * 0.65 + n2(q2 + vec2(0.0, e)) * 0.35;
	o.xy += vec2(s0 - sx, (s0 - sy) * 0.35) / e * 0.30 * a * (1.0 - 0.6 * o.z); o.z = max(o.z, smoothstep(0.52, 0.80, s0) * 0.45 * a); return o;
}
void fragment() {
	vec3 n = normalize(wn); bool wx = abs(n.x) > abs(n.z); vec2 uv = vec2(wx ? wp.z : wp.x, wp.y); vec3 T = wx ? vec3(0, 0, 1) : vec3(1, 0, 0);
	// лист чуть волнистый — отражения живые
	vec2 wv = vec2(n2(uv * 1.7 + 3.0) - 0.5, n2(uv * 1.7 + 17.0) - 0.5) * 0.006; float wet = outdoor ? ground_rain * (1.0 - ground_freeze) : 0.0; vec3 D = vec3(0.0);
	float left_ = outdoor ? smoothstep(0.45, 0.9, ground_wet) * 0.45 * (1.0 - ground_freeze) : 0.0, kw = wet > 0.004 ? clamp(0.40 + wet, 0.0, 1.0) * (1.0 - ground_freeze) : left_;      // после дождя капли остаются, пока сохнет
	if (kw > 0.02) D = rain_pane(uv, anim_time, kw, clamp(rain_mm / 12.0, 0.0, 1.0), length(fwidth(uv)));
	vec3 nn = normalize(n + T * (wv.x + D.x * 0.55 * D.z) + vec3(0, 1, 0) * (wv.y + D.y * 0.55 * D.z)); vec3 vn = normalize((VIEW_MATRIX * vec4(nn, 0.0)).xyz);
	float c = clamp(dot(vn, VIEW), 0.0, 1.0); float F = 0.04 + 0.96 * pow(1.0 - c, 5.0); float R = 1.0 - pow(1.0 - F, 2.0 * panes);
	float dz = dust * (0.030 * n2(uv * 6.0) * n2(uv * 41.0 + 9.0) + 0.018 * smoothstep(0.55, 0.9, n2(uv * vec2(9.0, 1.3) + 31.0)));
	vec3 tr = tint * (1.0 - R) * (1.0 - smoke_a) * (1.0 - dz) * mix(1.0, 0.86, D.z);
	ALBEDO = mix(vec3(0.55, 0.50, 0.42) * dz, smoke * smoke_a, step(0.001, smoke_a)); NORMAL = vn; ROUGHNESS = 0.065;      // зеркальнее нельзя: блик лампы выходит за разрядность буфера
	 METALLIC = 0.0;
	// зеркальная составляющая: R / F — вклад всех граней стеклопакета
	SPECULAR = clamp(refl * sqrt((1.0 - pow(0.96, 2.0 * panes)) / 0.16), 0.0, 1.0);
	bool near_ = length(VERTEX) < 220.0; vec4 rf = near_ ? rt_reflect(wp, nn, mat3(INV_VIEW_MATRIX) * reflect(-VIEW, vn)) : vec4(0.0);
	// сглаживание отражения: где соседние точки видят разное (перила, края), — ещё четыре луча внутри точки; на ровных местах хватает одного
	vec3 px_ = dFdx(wp), py_ = dFdy(wp); vec4 fw_ = fwidth(rf); float ed_ = max(max(fw_.r, fw_.g), max(fw_.b, fw_.a * 0.2)) / (0.03 + max(max(rf.r, rf.g), rf.b));
	if (near_ && ed_ > 0.08) {
		const vec2 J[4] = vec2[4](vec2(-0.125, -0.375), vec2(0.375, -0.125), vec2(0.125, 0.375), vec2(-0.375, 0.125));
		vec4 q_ = vec4(0.0); for (int i = 0; i < 4; i++) { vec3 w_ = wp + px_ * J[i].x + py_ * J[i].y; q_ += rt_reflect(w_, nn, reflect(normalize(w_ - CAMERA_POSITION_WORLD), nn)); }
		rf = q_ * 0.25;
	}
	EMISSION = rf.rgb * R * rf.a * refl; SPECULAR *= 1.0 - rf.a;
	float dim = outdoor ? room_dim : 1.0; ALPHA = 1.0 - dot(tr, vec3(0.3333)) * dim;
	if (D.z > 0.01) {      // вода преломляет: в капле — перевёрнутый вид за стеклом, под струёй картинка плывёт; одинаково с улицы и из комнаты
		float l = min(length(D.xy), 1.0), z = clamp(D.z, 0.0, 1.0); vec2 o2 = (VIEW_MATRIX * vec4(T * D.x + vec3(0.0, D.y, 0.0), 0.0)).xy, of = vec2(-o2.x, o2.y * VIEWPORT_SIZE.x / VIEWPORT_SIZE.y) * 0.040 * (0.5 + 0.5 * l);
		vec3 b = textureLod(scr, clamp(SCREEN_UV + of, vec2(0.002), vec2(0.998)), 0.7).rgb * tr * dim * mix(1.04, 0.55, smoothstep(0.55, 1.0, l)); EMISSION += b * z; ALPHA = mix(ALPHA, 1.0, z);
	}
}
