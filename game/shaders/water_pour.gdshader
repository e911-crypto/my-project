shader_type spatial;
// Струи, сливающиеся с мокрой породы (WaterPour): каждая порция воды сохраняет свой рисунок и падает по g; струя тоньше с разгоном и ниже рвётся на капли.
// INSTANCE_CUSTOM: x — высота падения, м; y — расход, л/с; z — когда потекла, w — когда иссякла (по anim_time; < 0 — ещё течёт)
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform, specular_schlick_ggx;
global uniform float anim_time;
global uniform vec3 wind_vec;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap;
instance uniform vec3 pour_v = vec3(0.0);      // скорость воды на кромке, м/с (мир)
instance uniform float pour_mud = 0.7;
varying float tau; varying float tr; varying float sd; varying float qf; varying float hw; varying float wide; varying float fade;
float h2(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y); }
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; float h = max(INSTANCE_CUSTOM.x, 0.05); qf = INSTANCE_CUSTOM.y; sd = fract(float(INSTANCE_ID) * 0.618034); float vy = pour_v.y, tf = (vy + sqrt(max(vy * vy + 19.62 * h, 0.0))) / 9.81;
	float s = 0.5 - VERTEX.y; tau = s * tf; tr = anim_time - tau; float on = INSTANCE_CUSTOM.z, off = INSTANCE_CUSTOM.w; fade = tr < on || (off >= 0.0 && tr > off) ? 0.0 : 1.0;
	vec3 side = vec3(sd - 0.5, 0.0, fract(sd * 7.3) - 0.5) * 0.25; vec3 v0 = pour_v + side; vec3 p = o + v0 * tau + vec3(wind_vec.x * 0.30, -4.905, wind_vec.z * 0.30) * tau * tau, vt = v0 + vec3(0.0, -9.81 * tau, 0.0);
	vec3 e = CAMERA_POSITION_WORLD - p; float ds = length(e), px = ds * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y); vec3 dir = normalize(vt + vec3(0.0, -0.05, 0.0)), rt = normalize(cross(dir, e / ds));
	float r0 = 0.004 + 0.034 * sqrt(max(qf, 0.0)); hw = r0 * mix(1.0, 0.62, smoothstep(0.0, 0.25, tau)) * (1.0 + 1.1 * smoothstep(0.35, 1.2, tau)); wide = max(hw, px * 0.7); fade *= min(1.0, hw / wide); p += rt * VERTEX.x * 2.0 * wide;
	if (qf < 0.0008) p = vec3(0.0, -5000.0, 0.0);
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz; NORMAL = normalize((VIEW_MATRIX * vec4(e / ds, 0.0)).xyz); TANGENT = normalize((VIEW_MATRIX * vec4(rt, 0.0)).xyz); BINORMAL = normalize((VIEW_MATRIX * vec4(-dir, 0.0)).xyz);
}
void fragment() {
	float x = UV.x * 2.0 - 1.0, w = x * wide; vec2 u = vec2(w * 95.0 + sd * 91.0, tr * 23.0);      // tr — когда эта порция сошла с кромки: рисунок летит вместе с водой
	float n = n2(u) * 0.55 + n2(u * vec2(2.3, 2.6) + 7.0) * 0.30 + n2(u * vec2(0.4, 0.35) + 3.0) * 0.15, br = smoothstep(0.10, 0.75, tau) * (1.0 - 0.45 * smoothstep(0.05, 0.6, qf));
	float edge = 1.0 - pow(abs(x), 2.6), d = edge * (1.15 - 0.75 * br) + (n - 0.5) * (0.9 + 1.7 * br) - 0.42 * br; float a = smoothstep(0.16, 0.42, d) * fade; if (a < 0.01) discard;
	float nx = n2(u + vec2(0.3, 0.0)) - n2(u - vec2(0.3, 0.0)), ny = n2(u + vec2(0.0, 0.3)) - n2(u - vec2(0.0, 0.3)); NORMAL = normalize(NORMAL + TANGENT * (x * 0.8 - nx * 1.5) + BINORMAL * ny * 1.1);
	vec3 b = textureLod(scr, clamp(SCREEN_UV + vec2(-nx, ny) * 0.03, vec2(0.002), vec2(0.998)), 1.0).rgb; float m = clamp(pour_mud * (0.75 + 0.5 * n), 0.0, 1.0);
	ALBEDO = vec3(0.235, 0.185, 0.130) * m; EMISSION = b * (1.0 - m) * 0.9; ROUGHNESS = 0.12; SPECULAR = 0.45; ALPHA = a * mix(0.55, 0.88, m);
}
