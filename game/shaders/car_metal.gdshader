shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Голый и окрашенный металл машин: диски, хром, зеркала. Отражение — своим лучом (что рядом, то и видно), дальше — небо; в щелях и у ступицы тормозная пыль.
uniform vec3 tone : source_color = vec3(0.72);
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform float use_tex = 0.0;
uniform float rough = 0.10;
uniform float dust = 0.15;
uniform float zoned = 0.0;         // 1 — металл только внутри коробок z_lo…z_hi (x — от середины машины), остальное — чёрный пластик
uniform float z_cx = 0.0;
uniform vec3 z_lo[3];
uniform vec3 z_hi[3];
uniform float lamp = 0.0;          // 1 — фара: спереди рассеиватель бесцветный (в снимке модели на него запечён красный отсвет задних фонарей)
global uniform float ground_wet;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/ray_trace.gdshaderinc"
varying vec3 wpos;
varying vec3 opos;
varying vec3 wn;
float mh(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float mn(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(mix(mh(i), mh(i + vec3(1, 0, 0)), f.x), mix(mh(i + vec3(0, 1, 0)), mh(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(mh(i + vec3(0, 0, 1)), mh(i + vec3(1, 0, 1)), f.x), mix(mh(i + vec3(0, 1, 1)), mh(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); opos = VERTEX; }
void fragment() {
	vec3 n = normalize(wn) * (FRONT_FACING ? 1.0 : -1.0), c = tone * (use_tex > 0.5 ? texture(tx_d, UV).rgb : vec3(1.0)); float am = 0.0, pl = 0.0; if (lamp > 0.5 && opos.z > 0.0) { c = clamp(vec3(dot(c, vec3(0.33))) * 2.6 + 0.16, 0.0, 0.92) * vec3(1.0, 1.01, 1.03); if (opos.y < 0.57 || opos.z < 1.80 || abs(opos.x - z_cx) > 0.735) am = 1.0; }      // спереди: фары бесцветные, поворотники оранжевые
	if (zoned > 0.5) { vec3 zp = vec3(abs(opos.x - z_cx), opos.y, opos.z); pl = 1.0; for (int i = 0; i < 3; i++) if (all(greaterThan(zp, z_lo[i])) && all(lessThan(zp, z_hi[i]))) pl = 0.0; }
	float q = mn(opos * 14.0) * 0.5 + mn(opos * 47.0) * 0.3 + mn(opos * 190.0) * 0.2, d = clamp(dust * (0.35 + 1.1 * q) * (1.0 - 0.6 * ground_wet), 0.0, 0.85), r = mix(rough, 0.80, d * 0.8);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz); ALBEDO = mix(c, vec3(0.105, 0.088, 0.072), d) * cloud_light(wpos); METALLIC = 1.0 - d; ROUGHNESS = r; SPECULAR = 0.5;
	if (am > 0.5) { ALBEDO = vec3(0.62, 0.17, 0.012) * (0.75 + 0.35 * q) * cloud_light(wpos); METALLIC = 0.0; r = 0.10; ROUGHNESS = r; c = vec3(0.05); }
	if (pl > 0.5) { ALBEDO = mix(vec3(0.026, 0.026, 0.027), vec3(0.20, 0.17, 0.135), d * 0.45) * cloud_light(wpos); METALLIC = 0.0; r = 0.60; ROUGHNESS = r; SPECULAR = 0.4; }
	if (length(VERTEX) < 90.0 && r < 0.45) { vec3 v = normalize(wpos - CAMERA_POSITION_WORLD); if (dot(n, v) > -0.02) n = normalize(n - v * (dot(n, v) + 0.02)); vec4 rf = vec4(0.0); vec3 px_ = dFdx(wpos), py_ = dFdy(wpos); int ns_ = r < 0.12 ? 10 : 5; for (int i = 0; i < ns_; i++) { float ja_ = float(i) * 2.39996 + 0.7, jr_ = 0.62 * sqrt((float(i) + 0.5) / float(ns_)); vec3 w_ = wpos + px_ * cos(ja_) * jr_ + py_ * sin(ja_) * jr_; vec4 s_ = rt_reflect(w_, n, reflect(normalize(w_ - CAMERA_POSITION_WORLD), n)); rf += vec4(min(s_.rgb, vec3(12.0)) * s_.a, s_.a); } rf.rgb /= max(rf.a, 1e-3); rf.a /= float(ns_);      // зеркало и хром: несколько лучей в точке — без ряби
		 float k = rf.a * (1.0 - smoothstep(0.16, 0.42, r)) * (1.0 - d), f = pow(1.0 - clamp(-dot(n, v), 0.0, 1.0), 5.0); EMISSION = rf.rgb * k * (c + (vec3(1.0) - c) * f); if (am < 0.5) ALBEDO *= 1.0 - k; else SPECULAR *= 1.0 - k; }
}
