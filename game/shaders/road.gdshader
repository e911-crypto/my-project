shader_type spatial;
render_mode cull_back, depth_draw_opaque;
// Покрытие технологических дорог: щебень с рельефом, накатанные колеи, россыпь по кромке,
// неровный естественный край (отсечение по шуму), снег по обочинам.
// COLOR.r — близость к кромке (0 — край, 1 — полотно); COLOR.g — выраженность колей (0 на сопряжениях).

uniform sampler2D gravel : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_n : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
// фото грунтовой дороги (Poly Haven, CC0; образец 2 м): цвет, нормали, AO/шероховатость
uniform sampler2D road_d : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D road_n : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D road_arm : hint_default_white, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D snow_d : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.6, 0.54, 0.47);
uniform vec3 track_tint : source_color = vec3(0.4, 0.36, 0.32);
global uniform float ground_snow;   // снежный покров (погода)
varying vec3 wpos;
#include "res://shaders/ground_water.gdshaderinc"

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uvw = wpos.xz * 0.16;
	float g1 = texture(gravel, uvw).r;
	float g2 = texture(gravel, uvw * 0.27 + vec2(0.37, 0.11)).r;
	float n = texture(noise_tex, wpos.xz * 0.021).r;      // крупные пятна
	float n2 = texture(noise_tex, wpos.xz * 0.13 + vec2(0.5)).r;   // мелкая неровность края
	float edge = COLOR.r;
	float across = UV.x;
	// четыре колеи (по две на полосу), размытые и слегка «гуляющие»
	float wob = (texture(noise_tex, vec2(UV.y * 0.05, 0.3)).r - 0.5) * 0.02;
	float tr = 0.0;
	tr += exp(-pow((across - 0.17 - wob) / 0.04, 2.0));
	tr += exp(-pow((across - 0.36 - wob) / 0.04, 2.0));
	tr += exp(-pow((across - 0.64 + wob) / 0.04, 2.0));
	tr += exp(-pow((across - 0.83 + wob) / 0.04, 2.0));
	tr = clamp(tr, 0.0, 1.0) * COLOR.g;
	float stone = mix(g1, g2, 0.45);
	// фото: два масштаба (второй повёрнут) против повторов; тон дороги по типу покрытия
	vec2 ru = wpos.xz * 0.5;
	vec2 rr = vec2(ru.x * 0.8 - ru.y * 0.6, ru.x * 0.6 + ru.y * 0.8) * 0.41 + vec2(0.2, 0.7);
	float mm = smoothstep(0.3, 0.7, n);
	vec3 ph = mix(texture(road_d, ru).rgb, texture(road_d, rr).rgb, mm);
	vec3 arm = mix(texture(road_arm, ru).rgb, texture(road_arm, rr).rgb, mm);
	// фото даёт фактуру, цвет — тон покрытия по типу дороги (магистраль серая, технологическая — буровато-серая)
	float lum = dot(ph, vec3(0.3, 0.59, 0.11));
	vec3 col = mix(ph, vec3(lum), 0.8) * (tint / 0.42) * (0.92 + n * 0.16);
	// накат: темнее, плотнее, меньше щебня
	col = mix(col, track_tint * (0.85 + stone * 0.2), tr * (0.55 + 0.35 * n));
	// между колеями и у кромки — рыхлая светлая россыпь
	float loose = (1.0 - tr) * COLOR.g * smoothstep(0.4, 0.75, g2);
	col = mix(col, col * 1.18, loose * 0.35);
	// снег: по обочинам и пятнами между колеями, на накате — счищен
	float sn = smoothstep(0.45, 0.85, (1.0 - edge) * 0.9 + n * 0.55 - tr * 0.9 + (1.0 - COLOR.g) * 0.05) * ground_snow * 1.6;
	sn = clamp(sn, 0.0, 1.0);
	// следы техники и на покрытии: свежая накатка темнее, снег в колее укатан
	float tkr = smoothstep(0.05, 0.7, gw_tracks(wpos));
	col = mix(col, track_tint * 0.9, tkr * 0.3 * (1.0 - sn));
	sn *= 1.0 - tkr * 0.6;
	col = mix(col, texture(snow_d, wpos.xz * 0.5).rgb * 1.02, sn);
	float rgh = mix(0.82 + arm.g * 0.18, 0.8, tr * 0.6);   // сухой щебень и укатанный грунт — матовые
	float spc = 0.5; float nmk = 0.9 * (1.0 - sn * 0.8) * (1.0 - tr * 0.5);
	vec3 nv = NORMAL;
	// сырость: лужи в колеях и выбоинах, грязь по накату и у обочин (из-под колёс выносится на полотно)
	float pot = smoothstep(0.72, 0.92, texture(noise_tex, wpos.xz * 0.09 + vec2(0.3, 0.8)).r);
	float hollow = clamp(tr * 0.72 + tkr * 0.3 + pot * 0.55, 0.0, 1.0) * (1.0 - sn);
	float mudk = clamp(tr * 0.55 + tkr * 0.35 + (1.0 - edge) * 0.35, 0.0, 1.0) * (1.0 - sn);
	ground_water(col, rgh, spc, nmk, nv, wpos, mix(0.55, 0.3, tr), hollow, 0.0, mudk, VIEW_MATRIX);
	ALBEDO = col;
	ROUGHNESS = rgh; SPECULAR = spc; NORMAL = nv;
	AO = arm.r; AO_LIGHT_AFFECT = 0.25;
	NORMAL_MAP = mix(texture(road_n, ru).rgb, texture(road_n, rr).rgb, mm);
	NORMAL_MAP_DEPTH = nmk;
	// естественная неровная кромка
	ALPHA = edge * 1.25 + (n2 - 0.5) * 0.9;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
