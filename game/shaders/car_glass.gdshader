shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_disabled, specular_schlick_ggx, diffuse_lambert, shadows_disabled;
// Стекло машин, техники и остановок: отражение по Френелю в полную силу (не гасится прозрачностью), тонировка, пыль по краям, капли в дождь.
// Рисунок — в осях детали: при движении машины не плывёт.
uniform vec3 tint : source_color = vec3(0.80, 0.87, 0.85);     // пропускание
uniform float dust = 0.35;
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform float use_tex = 0.0;
uniform vec4 ws = vec4(0.0);       // лобовое стекло: низ (y, z) и направление вверх по стеклу (y, z) в осях модели
uniform vec2 ws_sz = vec2(0.0);    // полуширина и высота по стеклу, м; 0 — у этой модели не размечено
varying float seed;
global uniform float ground_rain;
global uniform float ground_freeze;
global uniform float anim_time;
#include "res://shaders/ray_trace.gdshaderinc"
varying vec3 lp; varying vec3 ln;
void vertex() { mat3 b = mat3(MODEL_MATRIX); lp = VERTEX * vec3(length(b[0]), length(b[1]), length(b[2])); ln = NORMAL; seed = fract(sin(dot(floor(MODEL_MATRIX[3].xz * 4.0), vec2(12.9898, 78.233))) * 43758.5453); }
float h2(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n2(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
// Сектор щётки: x — внутри (0…1), y — валик грязи по краю, z — расстояние от оси поводка. Ось P, радиусы R, углы A от горизонтали (к пассажиру) вверх
vec3 wiper(vec2 q, vec2 P, vec2 R, vec2 A, float px) {
	vec2 d = q - P; float r = length(d), a = atan(d.y, -d.x), w = 0.004 + px, in_r = smoothstep(R.x - w, R.x + w, r) * (1.0 - smoothstep(R.y - w, R.y + w, r)), da = 0.006 + px / max(r, 0.05), in_a = smoothstep(A.x - da, A.x + da, a) * (1.0 - smoothstep(A.y - da, A.y + da, a));
	float rim = exp(-pow((r - R.y) / (0.0045 + px), 2.0)) * smoothstep(A.x - 0.03, A.x + 0.05, a) * (1.0 - smoothstep(A.y, A.y + 0.03, a)) + 0.8 * exp(-pow((a - A.y) * r / (0.006 + px), 2.0)) * in_r; return vec3(in_r * in_a, rim, r);
}
void fragment() {
	vec3 n = normalize(ln); vec2 u = abs(n.z) > abs(n.x) ? lp.xy : lp.zy; float d2 = length(VERTEX), wet = ground_rain * (1.0 - ground_freeze) * (1.0 - smoothstep(6.0, 18.0, d2)); vec3 D = vec3(0.0);
	if (wet > 0.02) for (int l = 0; l < 2; l++) { float s = l == 0 ? 0.012 : 0.022; vec2 g = u / s + float(l) * 7.7, i = floor(g), f = fract(g) - 0.3 - 0.4 * vec2(h2(i + 3.0), h2(i + 9.0)); float r = 0.14 + 0.24 * h2(i + 19.0), q = length(f); if (h2(i + 41.0) < 0.55 * wet && q < r) D = vec3(f / r, 1.0); }
	vec2 w = vec2(n2(u * 2.1 + 3.0) - 0.5, n2(u * 2.1 + 17.0) - 0.5) * 0.010; vec3 N = normalize(NORMAL + vec3(w + D.xy * 0.5 * D.z, 0.0)); if (!FRONT_FACING) N = normalize(NORMAL + vec3(w, 0.0));
	float c = clamp(dot(N, VIEW), 0.0, 1.0), F = 0.04 + 0.96 * pow(1.0 - c, 5.0), R = 1.0 - (1.0 - F) * (1.0 - F), px = length(fwidth(u));
	float dz = dust * (0.05 + 0.13 * n2(u * 5.0) * n2(u * 1.3 + 9.0) + 0.05 * n2(u * vec2(38.0, 9.0)) * (1.0 - smoothstep(0.004, 0.02, px))) * (1.0 - 0.6 * wet); vec3 t = tint;
	float amt = dust * mix(0.7, 1.9, seed) * (1.0 - 0.75 * wet), sp = n2(u * 260.0) * (1.0 - smoothstep(0.0015, 0.005, px)), film = 0.055 * (0.55 + 0.9 * n2(u * 4.3 + 3.0)) + 0.030 * n2(u * 23.0 + 11.0) + 0.045 * smoothstep(0.70, 0.95, sp);
	vec2 q = vec2(lp.x, dot(lp.yz - ws.xy, ws.zw)); bool front = ws_sz.x > 0.1 && dot(n, vec3(0.0, -ws.w, ws.z)) > 0.80 && q.y > -0.05 && q.y < ws_sz.y + 0.1 && abs(dot(lp.yz - ws.xy, vec2(-ws.w, ws.z))) < 0.30;
	if (front) {      // лобовое: дуги дворников протёрты, между ними и под крышей — плёнка пыли с насекомыми и каплями
		float hw = ws_sz.x, R2 = min(ws_sz.y * 0.86, hw * 0.86); vec3 w1 = wiper(q, vec2(hw * 0.70, -0.045), vec2(0.13, R2 + 0.03), vec2(0.10, 1.66), px), w2 = wiper(q, vec2(-hw * 0.10, -0.045), vec2(0.11, R2 - 0.03), vec2(0.09, 1.78), px);
		float in1 = w1.x, in2 = w2.x * (1.0 - w1.x), sw = max(in1, in2), rr = in1 > in2 ? w1.z : w2.z, off = in1 > in2 ? 0.0 : 31.0, fk = 1.0 - smoothstep(0.0012, 0.006, px);
		float st = pow(n2(vec2(rr * 95.0 + off, 3.0 + q.x * 0.8)), 3.0) * 0.55 + pow(n2(vec2(rr * 420.0 + off, 7.0 + q.y * 1.5)), 4.0) * 0.75 * fk + smoothstep(0.80, 0.86, n2(vec2(rr * 38.0 + off + seed * 50.0, 1.0))) * 0.45;      // полосы от резинки
		float bug = smoothstep(0.985, 0.995, h2(floor(q / 0.012 + seed * 90.0))) * (1.0 - smoothstep(0.25, 0.5, length(fract(q / 0.012 + seed * 90.0) - 0.5))) * fk, dry = 0.35 + 0.65 * smoothstep(0.0, 0.10, q.y) * 0.4 + 0.5 * smoothstep(ws_sz.y - 0.16, ws_sz.y, q.y);
		film = mix(film * (1.7 + dry) + 0.018, 0.010 + 0.060 * st + film * 0.16, sw); film += 0.085 * max(w1.y, w2.y) * (0.5 + 0.8 * n2(q * vec2(40.0, 17.0))) + bug * 0.25;
	} else if (abs(n.y) < 0.75) {      // боковые и заднее: потёки сверху вниз, пыль гуще у нижней кромки
		float run = pow(n2(vec2(u.x * 55.0 + n2(u * 6.0) * 1.2, u.y * 2.2 + seed * 9.0)), 3.0); film = film * (0.85 + 0.45 * run) + 0.012 * run * n2(u * vec2(9.0, 1.4)); }
	dz = clamp(max(dz, film * amt), 0.0, 0.62); if (use_tex > 0.5) { vec4 q = texture(tx_d, UV); t = mix(vec3(0.35), vec3(0.85), q.rgb) * mix(1.0, 0.55, q.a); }
	vec3 tr = t * (1.0 - R) * (1.0 - dz) * mix(1.0, 0.85, D.z);
	ALBEDO = vec3(0.40, 0.385, 0.355) * dz; NORMAL = N; ROUGHNESS = mix(0.0, 0.25, clamp(dz * 2.0, 0.0, 1.0)); METALLIC = 0.0; SPECULAR = 0.70; vec3 rn_ = normalize(mat3(INV_VIEW_MATRIX) * N), rd = mat3(INV_VIEW_MATRIX) * reflect(-VIEW, N); vec4 rf = d2 < 180.0 ? rt_reflect((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, rn_, rd) : vec4(0.0); EMISSION = rf.rgb * R * rf.a; SPECULAR *= 1.0 - rf.a; ALPHA = 1.0 - dot(tr, vec3(0.3333));
}
