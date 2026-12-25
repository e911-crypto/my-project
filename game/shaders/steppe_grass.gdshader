shader_type spatial;
// Трава сухой степи: типчак и ковыль кустиками, полынь. Стебли — узкие ленты, развёрнутые к камере (без прозрачных картинок), не тоньше пикселя.
// Место, густота и цвет — из тех же полей, что у грунта (land_fields.gdshaderinc): на проплешинах, колеях, дорогах и в карьере травы нет.
// VERTEX — ось стебля в метрах от центра кустика, NORMAL — направление стебля, UV — (сторона ±1, доля высоты), UV2 — (ширина, случайное число).
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/land_fields.gdshaderinc"
uniform vec4 nr_area = vec4(0.0);
uniform vec4 ring = vec4(0.0, 0.1, 20.0, 24.0);      // появление и исчезновение по расстоянию, м
uniform vec4 vg_clear = vec4(0.0);      // двор: центр x, z, радиус, какая доля кустиков остаётся
uniform float jitter = 0.4;      // разброс места, м
uniform float wide = 1.0;
uniform float sage = 0.0;        // 1 — полынь
uniform vec3 veg_color : source_color = vec3(0.56, 0.54, 0.3);
uniform float veg_k = 0.65;
uniform float sun_k = 0.0;       // доля солнца (GroundMaps.air)
uniform float inv_n = 0.001;     // порог густоты — номер кустика × inv_n (ScatterLayer)
uniform sampler2D vm_a : filter_linear, repeat_disable, hint_default_black;      // VegMap: трава, полынь, зелень, ковыль

#include "res://shaders/wind_global.gdshaderinc"

global uniform float anim_time;
global uniform float ground_snow;
varying vec3 v_col;
varying vec3 v_nrm;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz, L = VERTEX, cam = MAIN_CAM_INV_VIEW_MATRIX[3].xyz; vec2 r = lf_hash2(o.xz * 3.17 + 0.5), r2 = lf_hash2(o.zx * 1.73 + 9.0);
	vec2 p = o.xz + (r - 0.5) * jitter; float d = distance(p, cam.xz) * (0.92 + 0.16 * r2.x);
	float sc = smoothstep(ring.x, ring.y, d) * (1.0 - smoothstep(ring.z, ring.w, d)); v_col = vec3(0.0); v_nrm = vec3(0.0, 1.0, 0.0); vec4 vm = vec4(0.0);
	if (sc > 0.02 && max(abs(p.x), abs(p.y)) < 996.0) {
		vm = textureLod(vm_a, (p + 1000.0) / 2000.0, 0.0); if ((float(INSTANCE_ID) + 0.5) * inv_n > (sage > 0.5 ? vm.g : vm.r) * 0.96) sc = 0.0;
	} else sc = 0.0;
	if (vg_clear.z > 0.0 && distance(p, vg_clear.xy) < vg_clear.z && fract(r.x * 7.13 + r2.y * 3.7) > vg_clear.w) sc = 0.0;
	if (sc <= 0.02) { VERTEX = vec3(0.0, -1000.0, 0.0); }
	else {
		float y = lf_height(p); vec2 g = lf_grad(p); float e = max(abs(p.x - nr_area.x), abs(p.y - nr_area.y)) / max(nr_area.z, 1.0);
		y += lf_hummock(p) * (1.0 - smoothstep(0.6, 0.92, e)) - 0.03;
		float a = r.y * 6.2831853, ca = cos(a), sa = sin(a); mat3 R = mat3(vec3(ca, 0.0, -sa), vec3(0.0, 1.0, 0.0), vec3(sa, 0.0, ca)); L = R * L; vec3 tg = R * NORMAL;
		float t = UV.y, feather = (1.0 - sage) * step(0.62, r2.x) * vm.a;      // ковыль — куртинами
		float hs = 1.22 * (0.60 + 0.75 * r.x) * mix(0.75, 1.25, lf_noise(p / 15.0)) * (1.0 + 0.55 * feather) * sc * (1.0 - 0.20 * ground_snow);
		L *= vec3(mix(0.8, 1.15, r2.x) * (0.5 + 0.5 * sc), hs, mix(0.8, 1.15, r2.x) * (0.5 + 0.5 * sc));
		// ветер: порывы бегут по степи, кончики гнутся сильнее
		float ws = length(wind_vec.xz); vec2 wd = ws > 0.05 ? wind_vec.xz / ws : vec2(1.0, 0.0); float gust = wd_gust(p) * 0.7 + 0.3 * lf_noise((p - wind_run.xy) / 3.1);
		float sway = t * t * L.y * clamp(0.05 + ws * 0.055, 0.0, 0.8) * (0.35 + 1.1 * gust) * (1.0 - sage * 0.6); vec2 jt = vec2(sin(anim_time * 3.1 + r.x * 40.0 + UV2.y * 6.0), cos(anim_time * 2.6 + r.y * 40.0)) * 0.012 * t * t * min(ws, 4.0);
		vec3 q = vec3(p.x, y, p.y) + L; q.xz += wd * sway + jt * (1.0 - sage * 0.7); q.y -= sway * sway * 0.45 / max(L.y, 0.05);
		vec3 V = cam - q; float dv = length(V); V /= max(dv, 1e-3); vec3 sd = normalize(cross(normalize(tg + vec3(wd.x, 0.0, wd.y) * sway), V) + vec3(1e-5));
		float px = dv / (0.5 * VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1][1])); if (PROJECTION_MATRIX[3][3] > 0.5) px = 0.004;      // проход теней: камера игрока та же, ширина стебля как есть
		float w = max(UV2.x * wide * (1.0 - 0.45 * feather), px * 0.75) * (sage > 0.5 ? 1.0 : 1.0 - 0.72 * t);
		q += sd * UV.x * w * 0.5; VERTEX = q - o;
		vec3 gn = normalize(vec3(-g.x, 1.0, -g.y)); v_nrm = normalize(gn * 1.1 + sd * UV.x * 0.45 + vec3(L.x, 0.0, L.z) * 1.6 + V * 0.15);
		// цвет: солома, зелень низин, сизая полынь, белёсые ости ковыля; у корня темнее
		float gr = vm.b * (0.55 + 0.6 * UV2.y); vec3 season = lf_season(veg_color);
		vec3 c = mix(vec3(0.262, 0.222, 0.092), vec3(0.155, 0.183, 0.066), clamp(gr * 0.75, 0.0, 1.0)); c = mix(c, vec3(0.150, 0.127, 0.060), step(0.66, UV2.y) * 0.7) * season;
		c = mix(c, vec3(0.36, 0.325, 0.215), feather * smoothstep(0.55, 1.0, t)); c = mix(c, mix(vec3(0.165, 0.180, 0.130), vec3(0.265, 0.285, 0.225), t), sage);
		c *= mix(mix(0.32, 0.80, smoothstep(14.0, 60.0, d)), 1.0, smoothstep(0.0, 0.7, t)) * (0.8 + 0.4 * r2.y / 0.96); c = mix(c, vec3(0.30, 0.262, 0.212), 0.5 * exp(-max(lf_road(p), 0.0) / 8.0));
		v_col = mix(c, vec3(0.75, 0.78, 0.83), smoothstep(0.1, 0.6, ground_snow) * 0.35 * t);
	}
	NORMAL = v_nrm;
}

void fragment() {
	vec3 n = normalize((VIEW_MATRIX * vec4(normalize(v_nrm), 0.0)).xyz); NORMAL = n;      // ленты двусторонние: нормаль не переворачивается
	ALBEDO = v_col * 0.74; ROUGHNESS = 0.9; SPECULAR = 0.18; BACKLIGHT = v_col * 0.45; EMISSION = v_col * 0.74 * vec3(0.20, 0.232, 0.27) * sun_k;      // небо внутри куртины
}
