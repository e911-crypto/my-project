#include "res://shaders/soil.gdshaderinc"
#include "res://shaders/rain_film.gdshaderinc"
#ifndef GLASS
#include "res://shaders/machine_snow.gdshaderinc"
#endif
global uniform float anim_time;
global uniform float ground_freeze;
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform float rough = 0.6; uniform float metal = 0.0; uniform float spec = 0.5; uniform float wheel = 0.0;
uniform vec3 emit : source_color = vec3(0.0);
#ifdef GLASS
#include "res://shaders/wipers.gdshaderinc"
#include "res://shaders/glass_water.gdshaderinc"
varying vec3 wzp;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap;
global uniform float ground_rain;
#endif
varying vec3 mp; varying vec3 mn; varying flat vec3 dnw;
void vertex() {
#ifdef GLASS
	wzp = VERTEX;
#endif
	mp = VERTEX + part_org; mn = NORMAL; dnw = transpose(mat3(MODEL_MATRIX)) * vec3(0.0, -1.0, 0.0); }
void fragment() {
	vec3 a = albedo.rgb * texture(albedo_tex, UV).rgb; float r = rough; float me = metal; float s = spec; float c; float m; float g;
	vec3 n = normalize(mn) * (FRONT_FACING ? 1.0 : -1.0);
	if (wheel > 0.5) soil_wheel(mp, 0.0, 0.0, c, m, g); else soil_hull(mp, n, c, m, g);
#ifdef GLASS
	vec2 gu = abs(n.z) > abs(n.x) ? mp.xy : mp.zy, wra; float gpx = length(fwidth(gu)); vec4 wz = wz_wipe(wzp, gpx, wra); vec2 gdt = gw_dirt(gu, wra, gpx);
	if (wz.y > 0.5) { float out_ = (0.10 + 0.42 * clamp(soil.x + soil.y + soil.z, 0.0, 1.0)) * gdt.y; c = mix(max(c, out_), c * 0.05 + 0.10 * gdt.x, wz.w) + 0.30 * wz.z; m = mix(m, 0.0, wz.w); }      // работа щётки: чистая дуга, за ней грязная плёнка и валик по краю
#endif
	soil_mix(c, m, g, a, r, me, s);
	if (wheel > 0.5) { vec3 wg; float ww; soil_water(mp, dnw, 0.0, 0.0, c, m, a, r, me, s, wg, ww); NORMAL = normalize(NORMAL - (VIEW_MATRIX * MODEL_MATRIX * vec4(wg, 0.0)).xyz); }
	else soil_rain(mp, n, c, m, a, r, s);
#ifndef GLASS
	if (soil_film > 0.01 && ground_freeze < 0.5 && rain_mm > 0.02) {      // струйки по бортам, вода с кругами на полках. Оси детали, повёрнутые в мир: рисунок не плывёт на ходу
		mat3 mm = mat3(MODEL_MATRIX); vec3 wr = mm * mp, gn = normalize(mm * n), nw = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz); rain_on(wr, gn, 0.05 + 0.6 * clamp(c + m, 0.0, 1.0), soil_film, anim_time, length(fwidth(wr)), a, r, nw); NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz); r = max(r, 0.07);
	}
#endif
#ifndef GLASS
	float sn = 0.0;
	if (wheel < 0.5 && (snow_on > 0.0005 || snow_side.w > 0.01)) {
		mat3 ms = mat3(MODEL_MATRIX); vec3 wq = ms * mp, gq = normalize(ms * n), nq = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz); sn = ms_snow(mp, wq, gq, 0.03, length(fwidth(wq)), a, r, me, s, nq); if (sn > 0.0) NORMAL = normalize((VIEW_MATRIX * vec4(nq, 0.0)).xyz);
	}
#endif
#ifdef COAT
	CLEARCOAT = 0.5 * (1.0 - sn) * (1.0 - c) * (1.0 - c) * (1.0 - m); CLEARCOAT_ROUGHNESS = 0.22;
#endif
#ifdef GLASS
	float al = mix(albedo.a, 0.92, clamp(c * 0.75 + m, 0.0, 1.0)), fr = 0.04 + 0.96 * pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 5.0); vec3 em = emit * (1.0 - 0.8 * c); r = mix(0.03, 0.55, clamp(c * 1.2 + m, 0.0, 1.0)); s = 0.5;
	al = 1.0 - (1.0 - al) * (1.0 - fr); a *= al;
	if (ground_rain > 0.01 && emit.r + emit.g < 0.01) {
		float ds = length(VERTEX), rn = clamp(rain_mm / 12.0, 0.0, 1.0), nr = 1.0 - smoothstep(9.0, 26.0, ds);
		vec3 dr = gw_glass(gu, anim_time, clamp(0.35 + ground_rain, 0.0, 1.0) * nr, rn, wz.x, wra, gpx); if (wz.z > 0.3) dr = mix(dr, vec3(0.55 * vec2(cos(wra.y), sin(wra.y)), 0.9), clamp(wz.z * ground_rain, 0.0, 1.0) * nr);
		float mk = ground_rain * (1.0 - wz.w) * (0.05 + 0.15 * smoothstep(4.0, 14.0, ds)); al = mix(al, 1.0, mk); a = mix(a, vec3(0.42, 0.44, 0.45), mk);      // издали капли сливаются в белёсую плёнку, протёртый сектор прозрачен
		if (dr.z > 0.01) {      // каждая капля — линза: перевёрнутая картинка того, что за стеклом, к краю темнее
			float l = min(length(dr.xy), 1.0); vec2 of = dr.xy * vec2(-0.045, 0.045) * (0.6 + 0.4 * l); vec3 b = textureLod(scr, clamp(SCREEN_UV + of * vec2(1.0, VIEWPORT_SIZE.x / VIEWPORT_SIZE.y), vec2(0.002), vec2(0.998)), 0.5).rgb; float z = clamp(dr.z, 0.0, 1.0);
			em += b * mix(1.0, 0.50, smoothstep(0.55, 1.0, l)) * z; a *= 1.0 - z; al = mix(al, 1.0, z); r = mix(r, 0.08, z);
			vec3 ax = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(abs(n.z) > abs(n.x) ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 0.0, 1.0), 0.0)).xyz), ay = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz); if (FRONT_FACING) NORMAL = normalize(NORMAL + (ax * dr.x + ay * dr.y) * 0.55 * z);
		}
	}
	r = max(r, 0.07);      // зеркальнее нельзя: блик лампы выходит за разрядность буфера и превращается в белый шар
	ALPHA = al; ALBEDO = a; ROUGHNESS = r; METALLIC = me; SPECULAR = s; EMISSION = em;
#else
	ALBEDO = a; ROUGHNESS = r; METALLIC = me; SPECULAR = s; EMISSION = emit * (1.0 - 0.8 * c) * (1.0 - sn);
#endif
}
