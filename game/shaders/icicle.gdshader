shader_type spatial;
// Сосулька. Толщина ∝ z^(3/4) от кончика (Short, Baygents, Goldstein), кончик Ø ≈ 5 мм с каплей; сечение неровное, тело чуть кривое, с наплывами и редкими рёбрами
// через ≈ 1 см — от талой снеговой воды они слабые. Корень расплывается в наледь. Длина растёт и убывает по часам (Icicles.length_of — та же формула), сорвавшаяся падает.
// INSTANCE_CUSTOM: x — предел длины, м; y — когда начала расти; z — случайное; w — солнечная сторона.
render_mode blend_mix, depth_draw_always, cull_back, skip_vertex_transform;
#include "res://shaders/rain_film.gdshaderinc"
#include "res://shaders/ice_look.gdshaderinc"
global uniform float anim_time;
uniform float grow = 0.0; uniform float thaw = 0.0; uniform float wet = 0.0;
instance uniform float ground_y = -1000.0;
varying float z; varying float len; varying flat float rnd; varying vec3 cs; varying flat vec3 bx; varying flat vec3 bz; varying flat float slim;
// радиус на высоте z от кончика в сторону c (cos, sin)
float rad(float h, vec2 c, float L, float r) {
	float R = 0.0300 * pow(max(h, 0.0), 0.74) * mix(0.72, 1.22, fract(r * 7.3)) * slim + 0.0022 * smoothstep(0.0, 0.004, h);
	R *= 1.0 + 0.42 * (rf_n(vec2(h * 8.0, r * 91.0)) - 0.5) * smoothstep(0.01, 0.12, h) + 0.20 * (rf_n(vec2(h * 27.0, r * 47.0)) - 0.5);      // наплывы
	R *= 1.0 + 0.34 * (rf_n(c * 1.15 + vec2(h * 5.0, r * 63.0)) - 0.5) * smoothstep(0.01, 0.08, h) + 0.12 * (rf_n(c * 2.9 + vec2(h * 17.0, r * 23.0)) - 0.5);      // сечение не круглое
	float ph = h * 560.0 + 9.0 * rf_n(vec2(h * 23.0, r * 77.0)) + 1.3 * rf_n(c * 1.3 + h * 9.0); R += 0.00011 * smoothstep(0.45, 0.95, fract(r * 13.7)) * (0.4 + 1.2 * rf_n(vec2(h * 31.0, r * 15.0))) * sin(ph) * smoothstep(0.03, 0.12, h) * smoothstep(0.42, 0.75, rf_n(vec2(h * 7.0, r * 41.0) + c * 0.5));
	float top = L - h; R *= 1.0 + 0.22 * exp(-top / 0.010) + 0.30 * exp(-top / 0.050);
	float dr = 0.0027, w = h - dr; if (wet > 0.15 && w < dr) R = max(R, sqrt(max(dr * dr - w * w, 0.0)));      // капля
	R += 0.00055 * (rf_n(vec2(h * 61.0, r * 29.0) + c * 1.7) - 0.5) * smoothstep(0.02, 0.10, h);      // мелкая неровность натёков
	return R;
}
vec2 axis(float top, float L, float r) { float q = top / max(L, 0.01); return vec2(sin(r * 91.0), cos(r * 57.0)) * 0.010 * L * q * q + (vec2(rf_n(vec2(top * 7.0, r * 33.0)), rf_n(vec2(top * 7.0, r * 71.0))) - vec2(rf_n(vec2(0.0, r * 33.0)), rf_n(vec2(0.0, r * 71.0)))) * 0.009 * smoothstep(0.0, 0.25, top); }
void vertex() {
	float mx = INSTANCE_CUSTOM.x, r = INSTANCE_CUSTOM.z, fa = 0.8 + 13.0 * r * r, h = max(0.0, grow * INSTANCE_CUSTOM.w - INSTANCE_CUSTOM.y * 14.0); rnd = r; float fell = max(0.0, thaw - fa);
	len = mx * (1.0 - exp(-h * 0.018 / max(mx, 0.02))) * (1.0 - 0.45 * min(thaw / fa, 1.0)); slim = 1.0 - 0.35 * min(thaw / fa, 1.0); float q = -VERTEX.y; z = len * pow(1.0 - q, 1.55); float top = len - z; cs = vec3(VERTEX.x, 0.0, VERTEX.z); bx = normalize(mat3(MODEL_MATRIX) * vec3(1.0, 0.0, 0.0)); bz = normalize(mat3(MODEL_MATRIX) * vec3(0.0, 0.0, 1.0));
	float R = rad(z, cs.xz, len, r); vec2 b = axis(top, len, r); vec3 lp = vec3(VERTEX.x * R + b.x, -top, VERTEX.z * R + b.y), w = (MODEL_MATRIX * vec4(lp, 1.0)).xyz; float t = fell * 3600.0; w.y -= 4.905 * t * t; if (len < 0.006 || (fell > 0.0 && MODEL_MATRIX[3].y - 4.905 * t * t < ground_y + len * 0.5)) w = vec3(0.0, -5000.0, 0.0);
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz; NORMAL = normalize((VIEW_MATRIX * vec4(bx * cs.x + bz * cs.z, 0.0)).xyz);
}
void fragment() {
	vec2 c = normalize(cs.xz + 1e-5); float px = length(fwidth(VERTEX)), e = max(0.0008, px * 0.7), R = rad(z, c, len, rnd), dz = (rad(z + e, c, len, rnd) - rad(max(z - e, 0.0), c, len, rnd)) / (z > e ? 2.0 * e : e + z); vec2 t2 = vec2(-c.y, c.x); float da = 0.05, dt = (rad(z, normalize(c + t2 * da), len, rnd) - rad(z, normalize(c - t2 * da), len, rnd)) / (2.0 * da * max(R, 0.001));
	vec3 er = bx * c.x + bz * c.y, et = bx * t2.x + bz * t2.y; vec3 nw = normalize(er - et * clamp(dt, -0.8, 0.8) - vec3(0.0, 1.0, 0.0) * clamp(dz, -1.6, 1.6)); vec3 n = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz); if (dot(n, VIEW) < 0.02) n = normalize(n + VIEW * (0.03 - dot(n, VIEW)));
	float mush = clamp(smoothstep(0.004, 0.022, R) * (0.25 + 0.75 * rf_n(vec2(rnd * 83.0, z * 5.0))) + 0.45 * exp(-(len - z) / 0.05), 0.0, 1.0); vec3 al, em, io; vec2 ik; float rg; float si = dot(n, normalize(cross(VIEW, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz)));
	ice_body(n, VIEW, VERTEX, SCREEN_UV, PROJECTION_MATRIX, INV_PROJECTION_MATRIX, R, vec2(si * R, z), mush, rnd, px, wet, al, em, rg, io, ik); ice_out = io; ice_k = ik;
	NORMAL = n; ALBEDO = al; EMISSION = em; ROUGHNESS = rg; METALLIC = 0.0; SPECULAR = 0.34; ALPHA = clamp(R / max(px * 0.5, 1e-5), 0.0, 1.0);
}
