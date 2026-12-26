shader_type spatial;
// Кустарник (карагана, таволга) и сухостой (бурьян, донник, конский щавель) вокруг камеры: место, густота, рост и цвет — по картам местности.
// Кусты — в балках, по низинам и гнёздами на склонах; сухостой — по обочинам, краям площадок, старым бермам и отвалу. Устройство сетки — как у травы:
// VERTEX — ось побега, NORMAL — его направление, UV — (сторона ±1, доля высоты), UV2 — (ширина, случайное число + 1 для листа).
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/cloud_shadow.gdshaderinc"
uniform vec4 nr_area = vec4(0.0);
uniform vec4 nr_hole = vec4(1e9);
uniform vec4 ring = vec4(-1.0, 0.0, 20.0, 24.0);
uniform float jitter = 0.4;
uniform float wide = 1.0;
uniform float shrub = 0.0;       // 1 — куст, 0 — сухостой
uniform vec3 veg_color : source_color = vec3(0.56, 0.54, 0.3);
uniform float veg_k = 0.65;
uniform float inv_n = 0.001;
uniform float sun_k = 0.0;       // доля солнца (GroundMaps.air)
uniform sampler2D vm_b : filter_linear, repeat_disable, hint_default_black;      // VegMap: кусты, сухостой, камни, голый грунт
uniform float leaf_k = 1.0;       // листва на кустах 0…1
uniform float leaf_y = 0.0;       // осенняя желтизна 0…1

#include "res://shaders/wind_global.gdshaderinc"

global uniform float anim_time;
global uniform float ground_snow;
global uniform sampler2D track_map : filter_linear, hint_default_black;
varying vec3 v_col;
varying vec3 v_nrm;
varying vec3 v_w;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz, L = VERTEX, cam = MAIN_CAM_INV_VIEW_MATRIX[3].xyz; vec2 r = lf_hash2(o.xz * 2.71 + 5.5), r2 = lf_hash2(o.zx * 1.37 + 19.0);
	vec2 p = o.xz + (r - 0.5) * jitter; float d = distance(p, cam.xz) * (0.94 + 0.12 * r2.x), sc = smoothstep(ring.x, ring.y, d) * (1.0 - smoothstep(ring.z, ring.w, d)); v_col = vec3(0.0); v_nrm = vec3(0.0, 1.0, 0.0);
	if (sc > 0.02 && max(abs(p.x), abs(p.y)) < 996.0 && !(p.x > nr_hole.x && p.y > nr_hole.y && p.x < nr_hole.z && p.y < nr_hole.w)) {
		vec4 vm = textureLod(vm_b, (p + 1000.0) / 2000.0, 0.0); if ((float(INSTANCE_ID) + 0.5) * inv_n > (shrub > 0.5 ? vm.r : vm.g) * (1.0 - smoothstep(0.04, 0.2, texture(track_map, (p + 1000.0) / 2000.0).r))) sc = 0.0;
	} else sc = 0.0;
	if (sc <= 0.02) { VERTEX = vec3(0.0, -1000.0, 0.0); }
	else {
		float y = lf_height(p); vec2 g = lf_grad(p); float e = max(abs(p.x - nr_area.x), abs(p.y - nr_area.y)) / max(nr_area.z, 1.0); y += lf_hummock(p) * (1.0 - smoothstep(0.6, 0.92, e)) - 0.05;
		float a = r.y * 6.2831853, ca = cos(a), sa = sin(a); mat3 R = mat3(vec3(ca, 0.0, -sa), vec3(0.0, 1.0, 0.0), vec3(sa, 0.0, ca)); L = R * L; if (shrub > 0.5 && UV2.y >= 1.0 && fract(UV2.y * 7.7) > leaf_k) L = vec3(0.0); vec3 tg = R * NORMAL; float t = UV.y, leaf = step(1.0, UV2.y), rn = fract(UV2.y);
		float kind = step(0.72, r2.x) * (1.0 - shrub), sz = shrub > 0.5 ? mix(0.45, 1.25, pow(r.x, 1.6)) : mix(0.38, 1.20, pow(r.x, 1.7)) * mix(0.7, 1.2, lf_noise(p / 5.3 + 2.0)); L *= vec3(mix(0.85, 1.3, r2.x), mix(0.8, 1.15, r2.y * 3.0 - floor(r2.y * 3.0)), mix(0.85, 1.3, r2.x)) * sz * (0.4 + 0.6 * sc);
		float ws = length(wind_vec.xz); vec2 wd = ws > 0.05 ? wind_vec.xz / ws : vec2(1.0, 0.0); float gust = wd_gust(p) * 0.7 + 0.3 * lf_noise((p - wind_run.xy) / 3.1);
		float sway = L.y * L.y * clamp(0.02 + ws * 0.022, 0.0, 0.3) * (0.35 + 1.1 * gust) * mix(1.0, 0.45, shrub); vec2 jt = vec2(sin(anim_time * 4.1 + rn * 50.0 + r.x * 9.0), cos(anim_time * 3.7 + rn * 31.0)) * 0.010 * leaf * min(ws, 6.0) * 0.5;
		vec3 q = vec3(p.x, y, p.y) + L; q.xz += wd * sway + jt; q.y -= sway * sway * 0.4 / max(L.y, 0.05);
		vec3 V = cam - q; float dv = length(V); V /= max(dv, 1e-3); vec3 sd = normalize(cross(normalize(tg), V) + vec3(1e-5));
		if (leaf * shrub > 0.5) { float tw = (fract(rn * 23.7) - 0.5) * 2.3; sd = normalize(sd * cos(tw) + cross(normalize(tg), sd) * sin(tw)); }      // лист повёрнут как вырос, а не лицом к камере
		float px = dv / (0.5 * VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1][1])); if (PROJECTION_MATRIX[3][3] > 0.5) px = 0.006;      // проход теней: ширина как есть
		q += sd * UV.x * max(UV2.x * wide, px * mix(0.42, 0.7, shrub)) * 0.5; VERTEX = q - o; v_w = q;
		vec3 gn = normalize(vec3(-g.x, 1.0, -g.y)), ball = normalize(vec3(L.x, L.y * 0.7, L.z) + vec3(1e-4)); v_nrm = normalize(gn * 0.55 + ball * 0.9 + sd * UV.x * 0.35 + (vec3(rn, fract(rn * 7.3), fract(rn * 13.7)) - 0.5) * 0.8);
		vec3 season = lf_season(veg_color); float dep = clamp(length(L.xz) / (0.75 * sz) * 0.6 + L.y / (1.3 * sz) * 0.6, 0.0, 1.0);      // глубина в кроне: внутри темнее
		vec3 bark = vec3(0.105, 0.085, 0.062) * (0.8 + 0.5 * rn), gl = mix(vec3(0.078, 0.108, 0.036), vec3(0.150, 0.168, 0.075), rn) * mix(vec3(1.0), vec3(1.25, 1.12, 1.35), step(0.6, r2.x)) * season; gl = mix(gl, mix(vec3(0.33, 0.215, 0.045), vec3(0.235, 0.088, 0.032), step(0.55, fract(rn * 3.1 + r.y))), leaf_y);
		vec3 dry = mix(vec3(0.255, 0.200, 0.115), vec3(0.190, 0.150, 0.095), rn), head = mix(vec3(0.300, 0.250, 0.155), vec3(0.150, 0.066, 0.034), kind);
		float live = (1.0 - step(0.34 + 0.4 * leaf_y, fract(r2.x * 5.7))) ; live = (1.0 - live) * smoothstep(0.15, 0.6, leaf_k) * (1.0 - 0.7 * leaf_y); vec3 grn = mix(vec3(0.092, 0.118, 0.044), vec3(0.150, 0.168, 0.082), rn) * mix(vec3(1.0), vec3(1.15, 1.10, 1.5), step(0.5, fract(r.y * 9.1))) * season;      // живой бурьян зелёный или сизый, около трети — прошлогодний сухой
		dry = mix(mix(vec3(0.205, 0.160, 0.098), vec3(0.120, 0.094, 0.066), rn), grn * 0.8, live); head = mix(mix(head * 0.82, vec3(0.115, 0.088, 0.060), step(0.6, rn)), grn, live * (1.0 - step(0.86, rn)));
		vec3 c = shrub > 0.5 ? mix(bark, gl * mix(0.42, 1.15, dep), leaf) : mix(dry * mix(0.42, 1.05, smoothstep(0.0, 0.5, t)), head, leaf);
		c = mix(c, vec3(0.30, 0.262, 0.212), 0.45 * exp(-max(lf_road(p), 0.0) / 7.0)); v_col = mix(c, vec3(0.75, 0.78, 0.83), smoothstep(0.1, 0.6, ground_snow) * (0.25 + 0.35 * leaf));      // придорожная пыль; иней и снег
	}
	NORMAL = v_nrm;
}

void fragment() {
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(v_nrm), 0.0)).xyz);
	ALBEDO = min(v_col * 0.78 * cloud_light(v_w), vec3(1.0)); ROUGHNESS = 0.82; SPECULAR = 0.22; BACKLIGHT = v_col * 0.75;      // лист и стебель тонкие: против солнца светятся
	EMISSION = cloud_light(v_w) * v_col * 0.78 * vec3(0.24, 0.27, 0.31) * sun_k;      // рассеянный свет неба внутри куста
}
