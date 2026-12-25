shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, diffuse_burley, specular_schlick_ggx;
// Вода зумпфа и пруда-отстойника (PitDrain): настоящая поверхность на уровне воды, а не краска на дне. Дно видно сквозь воду: преломление, поглощение
// по длине пути и муть взвеси; ветровая рябь складывается в пятна («кошачьи лапки»), круги от капель, лёд. Отражения — свои лучи (ray_trace), небо — из окружения.
uniform vec3 body : source_color = vec3(0.30, 0.31, 0.245);      // цвет взвеси
uniform vec3 absorb = vec3(3.1, 2.3, 2.9);      // ослабление, 1/м: у отстоявшейся воды меньше, у зумпфа больше — ОЦЕНКА
uniform float ice = 0.0;      // толщина льда, м
uniform float haze_d = 0.0;
uniform vec3 haze_col = vec3(0.7);
uniform float sun_k = 0.0;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D dep : hint_depth_texture, repeat_disable, filter_nearest;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/ray_trace.gdshaderinc"
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/wind_global.gdshaderinc"
varying vec3 wpos;

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

float noise2(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(gw_hash(i), gw_hash(i + vec2(1.0, 0.0)), f.x), mix(gw_hash(i + vec2(0.0, 1.0)), gw_hash(i + vec2(1.0, 1.0)), f.x), f.y); }
// Уклоны ряби: волны разной длины бегут веером вокруг ветра; короче точки кадра — уходят в шероховатость (возврат z)
vec3 waves(vec2 p, float ws, vec2 wd, float px) {
	vec2 g = vec2(0.0); float lost = 0.0; vec2 q = p + (vec2(noise2(p * 0.31), noise2(p * 0.31 + 17.0)) - 0.5) * 2.4;
	for (int i = 0; i < 9; i++) {
		float fi = float(i), a = (gw_hash(vec2(fi, 3.0)) - 0.5) * 1.9, l = 1.45 * pow(0.70, fi), k = 6.2832 / l, w = sqrt(9.81 * k + 0.000074 * k * k * k); vec2 d = vec2(wd.x * cos(a) - wd.y * sin(a), wd.x * sin(a) + wd.y * cos(a));
		float keep = 1.0 - smoothstep(0.18, 0.50, px / l), am = 0.030 * pow(0.93, fi) * min(ws / 5.0, 1.8); g += d * cos(dot(q, d) * k - anim_time * w + fi * 2.1) * am * keep; lost += am * am * (1.0 - keep * keep) * 0.5;
	}
	return vec3(g, lost);
}
void fragment() {
	vec3 V = normalize(CAMERA_POSITION_WORLD - wpos); float dist = distance(CAMERA_POSITION_WORLD, wpos), px = length(fwidth(wpos.xz)), ws = length(wind_vec.xz); vec2 wd = ws > 0.1 ? wind_vec.xz / ws : vec2(1.0, 0.0);
	float gust = clamp(wd_gust(wpos.xz) * 0.6 + noise2(wpos.xz / 6.5 - wind_run.xy / 9.0) * 0.6 - 0.1, 0.0, 1.0), frz = step(0.004, ice);
	vec3 wv = waves(wpos.xz, ws, wd, px) * mix(0.12, 1.0, smoothstep(0.15, 0.75, gust)); vec2 rp = gw_ripples(wpos.xz, anim_time) * ground_rain * (1.0 - smoothstep(0.03, 0.12, px)); vec2 sl = (wv.xy + rp) * (1.0 - frz);
	vec3 n = normalize(vec3(-sl.x, 1.0, -sl.y));
	// дно за водой: глубина сцены в точке экрана, сдвинутой волной; если там что-то ближе воды — берётся несдвинутая
	vec4 q0 = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(dep, SCREEN_UV).r, 1.0); float t0 = max(length(q0.xyz / q0.w) - length(VERTEX), 0.0);
	vec2 of = (VIEW_MATRIX * vec4(n - vec3(0.0, 1.0, 0.0), 0.0)).xy * clamp(t0, 0.0, 0.6) * 0.9 / max(dist * 0.35, 1.0); vec2 uv = clamp(SCREEN_UV + of * vec2(1.0, -1.0), vec2(0.001), vec2(0.999));
	vec4 q1 = INV_PROJECTION_MATRIX * vec4(uv * 2.0 - 1.0, texture(dep, uv).r, 1.0); float t1 = length(q1.xyz / q1.w) - length(VERTEX); if (t1 <= 0.0) { uv = SCREEN_UV; t1 = t0; }
	float path = t1 * mix(1.0, 0.74, 1.0 - V.y) , deep = t1 * V.y; vec3 T = exp(-absorb * (path + deep * 0.8)); float film = smoothstep(0.0, 0.03, deep);
	vec3 b = body * body * (0.82 + 0.36 * noise2(wpos.xz / 14.0 + 3.0));      // муть ходит облаками
	float cl = cloud_light(wpos); vec3 behind = textureLod(scr, uv, 0.0).rgb;
	if (frz > 0.5) {      // лёд: матовый, с пузырями, трещинами и инеем; тонкий — тёмный, толстый — белёсый
		float th = clamp(ice / 0.25, 0.0, 1.0), cr = 1.0 - smoothstep(0.0, 0.05, abs(noise2(wpos.xz / 3.7 + noise2(wpos.xz / 1.3) * 0.6) - 0.5)), fr = noise2(wpos.xz * 1.7) * 0.5 + noise2(wpos.xz * 6.1) * 0.5;
		b = mix(vec3(0.05, 0.065, 0.07), vec3(0.36, 0.41, 0.44), th * (0.55 + 0.45 * fr)) + cr * 0.10 * th; T *= mix(0.6, 0.05, th);
	}
	ROUGHNESS = frz > 0.5 ? mix(0.12, 0.34, noise2(wpos.xz * 2.3)) : clamp(sqrt(0.0004 + wv.z * 1.6), 0.02, 0.24); SPECULAR = 0.25; NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float F = 0.02 + 0.98 * pow(1.0 - clamp(dot(n, V), 0.0, 1.0), 5.0); float spc = SPECULAR; vec3 rf = rt_wet(wpos, n, CAMERA_POSITION_WORLD, ROUGHNESS, spc); SPECULAR = spc;
	ALBEDO = min(b * (1.0 - T) * cl, vec3(1.0)); EMISSION = behind * T * (1.0 - F) + rf + b * (1.0 - T) * cl * vec3(0.10, 0.12, 0.14) * sun_k; ALPHA = film;
	float od = dist * haze_d + max(dist - 900.0, 0.0) * 0.000062; FOG = vec4(haze_col, 1.0 - exp(-od));
}
