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
global uniform float ground_freeze;
global uniform float anim_time;
global uniform float room_dim;                                  // 1 — глаз привык к комнате; с дневной улицы внутри темно (EnvironmentCtrl)
#include "res://shaders/ray_trace.gdshaderinc"
varying vec3 wp; varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
float h2(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n2(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
// капля: возвращает наклон поверхности (xy) и покрытие (z)
vec3 drops(vec2 uv, float cell, float dens, float t) {
	vec2 g = uv / cell; vec2 id = floor(g); vec3 o = vec3(0.0);
	for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
		vec2 c = id + vec2(float(x), float(y)); float h = h2(c * 1.7 + 5.0); if (h > dens) continue;
		vec2 p = c + 0.5 + (vec2(h2(c + 3.1), h2(c + 7.7)) - 0.5) * 0.7; float rad = mix(0.16, 0.42, h2(c + 19.0)); vec2 d = (g - p) * vec2(1.0, 0.85) / rad; float l = dot(d, d);
		if (l < 1.0) o = vec3(d * sqrt(1.0 - l * 0.6), 1.0 - smoothstep(0.75, 1.0, l));
	}
	return o;
}
void fragment() {
	vec3 n = normalize(wn); bool wx = abs(n.x) > abs(n.z); vec2 uv = vec2(wx ? wp.z : wp.x, wp.y); vec3 T = wx ? vec3(0, 0, 1) : vec3(1, 0, 0);
	// лист чуть волнистый — отражения живые
	vec2 wv = vec2(n2(uv * 1.7 + 3.0) - 0.5, n2(uv * 1.7 + 17.0) - 0.5) * 0.006; float wet = outdoor ? ground_rain * (1.0 - ground_freeze) : 0.0; vec3 D = vec3(0.0);
	if (wet > 0.02) {
		D = drops(uv, 0.011, 0.55 * wet, 0.0); if (D.z < 0.01) D = drops(uv + 5.3, 0.024, 0.30 * wet, 0.0);
		// потёки: узкая дорожка, по которой сползает капля
		float cx = floor(uv.x / 0.09); float hx = h2(vec2(cx, 2.0)); if (hx < 0.6 * wet) { float sp = mix(0.05, 0.22, h2(vec2(cx, 9.0))); float px = (cx + 0.5 + 0.5 * (hx - 0.3)) * 0.09 + 0.006 * sin(uv.y * 23.0 + hx * 40.0) + 0.003 * sin(uv.y * 61.0); float ph = fract(-uv.y * 0.35 - anim_time * sp + hx * 7.0); float wd = mix(0.0016, 0.0042, smoothstep(0.86, 1.0, ph)) * smoothstep(0.30, 0.95, ph); float dx = (uv.x - px) / max(wd, 1e-4); if (abs(dx) < 1.0) D = vec3(dx * 0.8, 0.1, 1.0 - dx * dx); }
	}
	vec3 nn = normalize(n + T * (wv.x + D.x * 0.55 * D.z) + vec3(0, 1, 0) * (wv.y + D.y * 0.55 * D.z)); vec3 vn = normalize((VIEW_MATRIX * vec4(nn, 0.0)).xyz);
	float c = clamp(dot(vn, VIEW), 0.0, 1.0); float F = 0.04 + 0.96 * pow(1.0 - c, 5.0); float R = 1.0 - pow(1.0 - F, 2.0 * panes);
	float dz = dust * (0.030 * n2(uv * 6.0) * n2(uv * 41.0 + 9.0) + 0.018 * smoothstep(0.55, 0.9, n2(uv * vec2(9.0, 1.3) + 31.0)));
	vec3 tr = tint * (1.0 - R) * (1.0 - smoke_a) * (1.0 - dz) * mix(1.0, 0.86, D.z);
	ALBEDO = mix(vec3(0.55, 0.50, 0.42) * dz, smoke * smoke_a, step(0.001, smoke_a)); NORMAL = vn; ROUGHNESS = 0.0; METALLIC = 0.0;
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
	ALPHA = 1.0 - dot(tr, vec3(0.3333)) * (outdoor ? room_dim : 1.0);
}
