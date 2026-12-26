shader_type spatial;
// Падающий снег: каждая хлопинка — своя точка мира, объём вокруг камеры замкнут сам на себя (уходишь — хлопья остаются на месте, а не едут с камерой).
// UV — угол карточки, UV2 — номер хлопинки; drift — путь ветра и падения, м. Размер 2–9 мм, скорость 0,8–1,5 м/с; смаз — за выдержку 1/160 с.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;
uniform vec3 box = vec3(12.0, 8.0, 12.0);      // объём, м
uniform vec3 drift = vec3(0.0);
uniform vec3 vel = vec3(0.0, -1.1, 0.0);       // скорость сейчас, м/с
uniform float amount = 1.0;
uniform vec2 size_mm = vec2(2.0, 9.0);
uniform float far_k = 0.0;                     // дальний объём не рисует хлопья там, где уже есть ближний
global uniform float anim_time;
varying float a; varying vec2 c; varying float r0;
float h1(float n) { return fract(sin(n * 12.9898 + 4.1414) * 43758.5453); }
void vertex() {
	float id = UV2.x; vec3 b = vec3(h1(id), h1(id + 71.7), h1(id + 143.3)), cam = MAIN_CAM_INV_VIEW_MATRIX[3].xyz; float s = h1(id + 211.9), t = anim_time; r0 = h1(id + 307.1); c = UV;
	vec3 d = drift * vec3(1.0, 0.75 + 0.5 * s, 1.0); vec3 sway = vec3(sin(t * (0.9 + s) + id), 0.3 * sin(t * 1.7 + id * 2.3), cos(t * (1.1 + r0) + id * 1.7)) * (0.05 + 0.10 * r0);      // хлопья покачиваются и кружат
	vec3 q = (fract((b * box + d - cam) / box) - 0.5) * box, p = cam + q + sway; float sz = mix(size_mm.x, size_mm.y, pow(s, 2.2)) * 0.001;
	vec3 v = (VIEW_MATRIX * vec4(p, 1.0)).xyz; float dist = max(length(v), 0.05), px = dist / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y * 0.5); if (px < 0.0) px = -px;
	vec3 e = abs(q) / (box * 0.5); a = smoothstep(0.45, 0.95, dist) * (1.0 - smoothstep(0.72, 0.98, max(e.x, max(e.y, e.z)))); if (far_k > 0.0) a *= smoothstep(4.2, 6.0, dist);
	float w = max(sz, px * 1.15); a *= min(1.0, sz * sz / (w * w) * 1.6); vec2 sm = (VIEW_MATRIX * vec4(vel, 0.0)).xy * 0.00625; float L = length(sm); vec2 ax = L > 1e-5 ? sm / L : vec2(0.0, 1.0); a *= w / (w + L * 0.7);      // смазанная хлопинка прозрачнее
	float an = r0 * 6.283 * step(L, w); mat2 R = mat2(vec2(ax.y, -ax.x), ax) * mat2(vec2(cos(an), sin(an)), vec2(-sin(an), cos(an))); v.xy += R * vec2(UV.x * w, UV.y * (w + L)) * 0.5;
	if (s * 0.0 + h1(id + 401.3) > amount || a < 0.004) v = vec3(0.0, 0.0, 10.0);
	VERTEX = v; NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz + vec3(0.0, 0.0, 0.6)); POSITION = PROJECTION_MATRIX * vec4(v, 1.0);
}
void fragment() {
	float an = atan(c.y, c.x), r = length(c) * (1.0 + 0.16 * sin(an * 3.0 + r0 * 40.0) + 0.10 * sin(an * 7.0 + r0 * 90.0));      // ком из нескольких снежинок, край рваный
	ALBEDO = vec3(0.86, 0.885, 0.92); ROUGHNESS = 1.0; ALPHA = a * smoothstep(1.0, 0.35, r) * 0.92;
}
void light() { DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (0.28 + 0.55 * pow(max(dot(-LIGHT, VIEW), 0.0), 6.0)) / PI; }      // свет проходит сквозь хлопья: против света они ярче
