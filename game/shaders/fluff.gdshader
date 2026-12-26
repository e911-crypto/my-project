shader_type spatial;
// Тополиный пух. Лежачий: мягкие комочки, сбитые ветром в валики у бортового камня и на траве. Летящий (air = 1): каждая пушинка — своя точка мира,
// объём вокруг камеры замкнут сам на себя; пушинок больше под тополями и по ветру от них (карта near_map).
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;
#include "res://shaders/wind_global.gdshaderinc"
uniform float air = 0.0;
uniform float amount = 1.0;                    // сколько пуха сейчас, 0…1
uniform vec3 box = vec3(22.0, 9.0, 22.0);
uniform vec3 drift = vec3(0.0);
uniform sampler2D near_map : filter_linear, repeat_disable, hint_default_black;
uniform vec4 near_box = vec4(90.0, 120.0, 340.0, 140.0);      // x0, z0, ширина, глубина карты, м
uniform float cab_on = 0.0;      // салон рядом с камерой: внутри него пуха нет
uniform mat4 cab_inv;
uniform vec3 cab_lo;
uniform vec3 cab_hi;
global uniform float anim_time;
global uniform float ground_wet;
varying vec2 c;
varying float a;
varying float r0;
float h1(float n) { return fract(sin(n * 12.9898 + 4.1414) * 43758.5453); }
float h2(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0)), f.x), f.y); }
void vertex() {
	c = UV; vec3 p; float w; vec2 sq = vec2(1.0);
	if (air > 0.5) {
		float id = UV2.x, s = h1(id + 211.9), t = anim_time; vec3 b = vec3(h1(id), h1(id + 71.7), h1(id + 143.3)), cam = MAIN_CAM_INV_VIEW_MATRIX[3].xyz; r0 = h1(id + 307.1);
		vec3 d = drift * vec3(1.0, 0.5 + s, 1.0), sway = vec3(sin(t * (0.5 + s) + id), 0.8 * sin(t * (0.4 + 0.5 * r0) + id * 2.3), cos(t * (0.6 + r0) + id * 1.7)) * (0.12 + 0.25 * r0);
		vec3 q = (fract((b * box + d - cam) / box) - 0.5) * box; p = cam + q + sway; w = mix(0.006, 0.016, s * s); vec3 e = abs(q) / (box * 0.5);
		vec2 mu = (p.xz - near_box.xy) / near_box.zw; float m = texture(near_map, mu).r * step(max(abs(mu.x - 0.5), abs(mu.y - 0.5)), 0.5); a = step(h1(id + 401.3), amount * m) * (1.0 - smoothstep(0.75, 0.98, max(e.x, max(e.y, e.z)))) * smoothstep(0.35, 0.8, length(q)) * 0.85;
		if (cab_on > 0.5) { vec3 k = (cab_inv * vec4(p, 1.0)).xyz; if (all(greaterThan(k, cab_lo)) && all(lessThan(k, cab_hi))) a = 0.0; }
	} else {
		r0 = h2(MODEL_MATRIX[3].xz); p = MODEL_MATRIX[3].xyz; w = length(MODEL_MATRIX[0].xyz); float gu = wd_gust(p.xz) * min(length(wind_vec.xz), 9.0) * 0.0011; p.xz += normalize(wind_vec.xz + 1e-4) * gu * sin(anim_time * (3.0 + 3.0 * r0) + r0 * 40.0);
		a = step(fract(r0 * 7.31), amount) * mix(0.80, 0.45, ground_wet); sq = vec2(1.0 + 0.35 * r0, mix(0.72, 0.30, ground_wet));      // мокрый пух опадает и слипается
	}
	vec3 v = (VIEW_MATRIX * vec4(p, 1.0)).xyz; float px = abs(length(v) / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y * 0.5)), ww = max(w, px * 1.2); a *= min(1.0, w * w / (ww * ww) * 1.4);
	if (air > 0.5) a *= 1.0 - smoothstep(0.0020, 0.0042, w / max(-v.z, 0.05));      // у самого объектива пушинка — размытое ничто, а не белый шар
	float an = air > 0.5 ? r0 * 6.283 + anim_time * (r0 - 0.5) * 1.5 : (r0 - 0.5) * 0.5; mat2 R = mat2(vec2(cos(an), sin(an)), vec2(-sin(an), cos(an))); v.xy += R * (UV * sq) * ww; v.z += air > 0.5 ? 0.0 : w * 0.8;
	if (a < 0.004) v = vec3(0.0, 0.0, 10.0);
	VERTEX = v; NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz + vec3(R * UV * 0.5, 0.35)); POSITION = PROJECTION_MATRIX * vec4(v, 1.0);
}
void fragment() {
	vec2 cw = c + (vec2(vn(c * 2.6 + r0 * 40.0), vn(c * 2.6 + r0 * 40.0 + 17.0)) - 0.5) * 0.9; float r = length(cw), an = atan(cw.y, cw.x), wisp = vn(vec2(an * 11.0 + r0 * 90.0, r * 1.6 + r0 * 30.0)) * 0.40 + vn(cw * 6.0 + r0 * 60.0) * 0.60, e = 1.0 - smoothstep(0.05, 0.50 + 0.50 * wisp, r);      // волокна гнутые, ком неровный, края нет
	ALBEDO = mix(vec3(0.66, 0.645, 0.605), vec3(0.70, 0.67, 0.60), step(air, 0.5) * fract(r0 * 3.7) * 0.7); ROUGHNESS = 1.0; ALPHA = a * e * (0.35 + 0.65 * wisp);
	if (air > 0.5) ALPHA = max(ALPHA * 0.8, a * (1.0 - smoothstep(0.0, 0.30, r)) * 0.42);      // плотного белого ядра у пушинки нет — иначе в кадре белые точки
}
void light() { DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (0.45 * clamp(dot(NORMAL, LIGHT) * 0.6 + 0.4, 0.0, 1.0) + 0.22 + 0.50 * pow(max(dot(-LIGHT, VIEW), 0.0), 5.0)) / PI; }      // пух просвечивает: против солнца горит
