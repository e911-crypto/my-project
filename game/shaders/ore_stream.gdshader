shader_type spatial;
// Руда, летящая с головного барабана: каждый камень — бросок тела со скоростью ленты; часть, ударившись о вершину штабеля, скатывается по откосу.
// INSTANCE_CUSTOM: место по ширине ленты, фаза, поперечник (м), случайное число. Узел стоит в точке схода: x — поперёк ленты, z — по ходу, y — вверх.
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D rk_d : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(0.90, 0.91, 0.90);
uniform float run_t = 0.0; uniform float fall_t = 1.4; uniform float v0 = 2.5; uniform float load = 1.0; uniform float slope = 0.754;
uniform float sun_k = 0.0;
#include "res://shaders/cloud_shadow.gdshaderinc"
varying vec3 lp; varying vec3 ln; varying vec3 wpos; varying flat float hs;
mat3 rot(vec3 a) { vec3 c = cos(a), s = sin(a); return mat3(vec3(c.y, 0.0, -s.y), vec3(0.0, 1.0, 0.0), vec3(s.y, 0.0, c.y)) * mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, c.x, s.x), vec3(0.0, -s.x, c.x)); }
void vertex() {
	vec4 q = INSTANCE_CUSTOM; hs = q.w; float roll = step(q.w, 0.30) * 3.0, T = fall_t + roll, t = fract(run_t / T + q.y) * T, tf = min(t, fall_t), tr = t - tf;
	float sz = q.z * step(fract(q.w * 7.31), load); vec3 o = vec3(q.x * (1.0 + tf * 0.55), 0.40 * (1.0 - fract(q.w * 3.7) * 0.8) - 4.905 * tf * tf, v0 * tf * (0.93 + 0.14 * fract(q.w * 13.1)));
	if (tr > 0.0) { float a = q.y * 97.0, d = 4.6 * tr - 0.55 * tr * tr; o += vec3(cos(a) * d, -slope * d + abs(sin(tr * 8.0 + a)) * 0.28 * exp(-tr * 0.5), sin(a) * d); }
	mat3 R = rot(vec3(q.y * 40.0 + t * (3.0 + 5.0 * q.w), q.w * 30.0 + t * 2.0, 0.0));
	lp = VERTEX * q.z + q.w * 7.0; ln = NORMAL; VERTEX = R * VERTEX * sz + o; NORMAL = R * NORMAL; wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec3 n = normalize(ln), b = pow(abs(n), vec3(4.0)); b /= b.x + b.y + b.z; vec3 p = lp / 0.9;
	vec3 c = texture(rk_d, p.zy).rgb * b.x + texture(rk_d, p.xz).rgb * b.y + texture(rk_d, p.xy).rgb * b.z; c *= tint * mix(0.78, 1.18, fract(hs * 5.3));
	float cl = cloud_light(wpos); ALBEDO = c * cl; ROUGHNESS = 0.92; SPECULAR = 0.3; EMISSION = c * cl * vec3(0.10, 0.092, 0.08) * sun_k;
}
