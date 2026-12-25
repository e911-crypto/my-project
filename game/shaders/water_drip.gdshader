shader_type spatial;
// Капли с нижних кромок (WaterDrips): висит и растёт, отрывается и падает по g до земли или до детали под ней. Всё движение — здесь, по общему времени.
// INSTANCE_CUSTOM: x — высота падения, м (< 0 — до земли), y — расход точки 0…1, z — случайное число. Одна карточка — одна точка кромки.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform, specular_schlick_ggx;
global uniform float anim_time;
global uniform vec3 wind_vec;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap;
instance uniform float drip_k = 1.0;      // сколько воды на поверхности 0…1: набирается с дождём, сходит за минуты после него
instance uniform float drip_mud = 0.0;    // доля глины в воде
instance uniform float drip_gy = -1000.0; // высота земли под машиной
varying float al; varying float st; varying float mud;
float h1(float p) { p = fract(p * 0.1031); p *= p + 33.33; return fract(p * (p + p)); }
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; float sd = INSTANCE_CUSTOM.z, Q = INSTANCE_CUSTOM.y * drip_k;
	float h = INSTANCE_CUSTOM.x < 0.0 ? clamp(o.y - drip_gy, 0.15, 12.0) : INSTANCE_CUSTOM.x, tf = sqrt(h / 4.905), T = max(mix(16.0, 0.45, pow(clamp(Q, 0.0, 1.0), 0.30)), tf + 0.12);
	float ph = anim_time / T + sd * 61.0, c = floor(ph), tt = (ph - c) * T + 0.25 * T * (h1(c + sd * 917.0) - 0.5), th = T - tf, y, len, r; mud = drip_mud;
	if (tt < th) { float g = clamp(tt / max(th, 0.05), 0.0, 1.0); r = 0.0026 * pow(g, 0.34) * (0.75 + 0.5 * h1(sd * 331.0)); len = r * (1.0 + 0.55 * g * g); y = -len * 0.75; st = 0.0; }
	else { float q = tt - th; r = 0.0021 * (0.8 + 0.4 * h1(c * 3.1 + sd * 77.0)); y = -4.905 * q * q; len = r + 9.81 * q * 0.0042; st = 1.0; o.xz += wind_vec.xz * 0.35 * q * q; if (-y > h) r = 0.0; }      // выдержка 1/120 с: летящая капля — чёрточка
	if (Q < 0.002) r = 0.0;
	vec3 p = o + vec3(0.0, y, 0.0), e = CAMERA_POSITION_WORLD - p; float ds = length(e), px = ds * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y); vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), e / ds));
	float w = max(r, px * 0.55); al = r <= 0.0 ? 0.0 : r / w; len = max(len, w); p += rt * VERTEX.x * 2.0 * w + vec3(0.0, VERTEX.y * 2.0 * len, 0.0) + e / ds * 0.004;
	if (r <= 0.0) p = vec3(0.0, -5000.0, 0.0);
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz; NORMAL = normalize((VIEW_MATRIX * vec4(e / ds, 0.0)).xyz); TANGENT = normalize((VIEW_MATRIX * vec4(rt, 0.0)).xyz); BINORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0; q.y = -q.y; float wy = st > 0.5 ? 1.0 : mix(1.0, 0.62, smoothstep(-0.2, 1.0, q.y)); float l = length(vec2(q.x / wy, q.y)); if (l >= 1.0) discard;
	float a = smoothstep(1.0, 0.72, l) * al; vec2 of = vec2(-q.x, q.y * VIEWPORT_SIZE.x / VIEWPORT_SIZE.y) * 0.030 * (0.4 + 0.6 * l);
	vec3 b = textureLod(scr, clamp(SCREEN_UV + of, vec2(0.002), vec2(0.998)), 1.0).rgb * mix(1.12, 0.45, smoothstep(0.55, 1.0, l));
	NORMAL = normalize(NORMAL * sqrt(max(1.0 - l * l, 0.02)) + TANGENT * q.x * 0.9 + BINORMAL * q.y * 0.9);
	ALBEDO = vec3(0.20, 0.155, 0.11) * mud; EMISSION = b * (1.0 - 0.75 * mud); ROUGHNESS = 0.08; SPECULAR = 0.35; ALPHA = a * mix(0.86, 0.95, mud);
}
