shader_type spatial;
// Ветроуказатель: конус из нейлона. Надувается от кольца к хвосту: слабый ветер — хвост висит, 7,7 м/с — вытянут целиком (так калибруют аэродромные конусы).
// UV.x — доля длины, UV.y — угол по кругу 0…1; ось x — по ветру, y — вверх.
render_mode cull_disabled, diffuse_burley;
#include "res://shaders/cloud_shadow.gdshaderinc"
uniform float len = 2.4; uniform float r0 = 0.30; uniform float r1 = 0.15;
uniform float u = 5.0;            // ветер сейчас, м/с (сглажен инерцией ткани)
uniform float ph = 0.0;           // фаза колебаний
varying float t; varying vec3 wp;
float ang(float q) { float need = mix(2.0, 7.7, q); return 1.5 * smoothstep(0.17, 0.30, q) * (1.0 - smoothstep(need * 0.25, need, u)) + 0.10 * sin(ph * 2.1 + q * 4.0) * smoothstep(1.0, 6.0, u) * q; }
void vertex() {
	t = UV.x; vec2 c = vec2(0.0); const int N = 10; float h = t * len / float(N); for (int i = 0; i < N; i++) { float a = ang((float(i) + 0.5) / float(N) * t); c += vec2(cos(a), -sin(a)) * h; }      // осевая линия
	float a = ang(t), full = clamp(smoothstep(0.3, 1.0, u / mix(2.0, 7.7, t)), 0.0, 1.0) , r = mix(r0, r1, t), g = UV.y * 6.28318;
	float side = 0.22 * t * t * sin(ph * 1.3 + 0.7) * smoothstep(1.0, 5.0, u), fl = 0.030 * t * sin(ph * 9.0 - t * 14.0 + sin(g) * 2.0) * smoothstep(2.0, 9.0, u);
	vec2 q = vec2(cos(g), sin(g)) * r; float sq = mix(0.30, 1.0, max(full, 1.0 - smoothstep(0.17, 0.42, t))); q.x *= sq; q.y *= mix(1.25, 1.0, sq); q *= 1.0 + 0.06 * (1.0 - full) * sin(g * 5.0 + t * 9.0);      // без ветра ткань складывается плоско, со складками
	vec3 ax = vec3(cos(a), -sin(a), 0.0), up = vec3(sin(a), cos(a), 0.0); VERTEX = vec3(c, side + fl) + up * q.x + vec3(0.0, 0.0, 1.0) * q.y;
	NORMAL = normalize(up * cos(g) / max(sq, 0.3) + vec3(0.0, 0.0, 1.0) * sin(g)); wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	float b = floor(t * 5.0), f = fract(t * 5.0); vec3 c = mod(b, 2.0) < 0.5 ? vec3(0.78, 0.17, 0.015) : vec3(0.74, 0.73, 0.70); c = mix(c, vec3(dot(c, vec3(0.33))), 0.18) * mix(0.93, 1.0, f);      // выгорел на солнце
	float seam = smoothstep(0.035, 0.012, min(f, 1.0 - f) ) + smoothstep(0.012, 0.004, abs(UV.y - 0.5)); c *= 1.0 - 0.28 * clamp(seam, 0.0, 1.0); c *= 1.0 - 0.30 * smoothstep(0.75, 1.0, t);      // швы, серый хвост
	ALBEDO = c * cloud_light(wp); ROUGHNESS = 0.72; SPECULAR = 0.25; BACKLIGHT = c * 0.55; NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
}
