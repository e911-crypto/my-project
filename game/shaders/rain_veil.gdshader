shader_type spatial;
// Дождь дальше ближних капель: четыре прозрачных цилиндра вокруг камеры, на каждом — столбцы падающих штрихов. Штрих — след крупной капли за выдержку кадра,
// его наклон — по ветру, густота — по силе дождя. Штрих тоньше точки кадра бледнеет, а не пропадает. Свет — от неба, вспышек, фонарей и фар.
// Наклон отсчитывается от высоты камеры: от нуля карты на дне карьера (−96 м) штрихи сгибались в дуги (кадр 124).
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, diffuse_lambert_wrap, specular_disabled;
global uniform float rain_mm;
global uniform vec3 wind_vec;
global uniform float anim_time;
uniform float rad = 5.0;
varying vec3 wp;
float rv_h(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 d = wp - CAMERA_POSITION_WORLD; float th = atan(d.z, d.x), vf = mix(5.5, 8.5, clamp(rain_mm / 20.0, 0.0, 1.0)), sl = dot(wind_vec, vec3(-sin(th), 0.0, cos(th))) * 0.8 / vf;
	float px = length(d) * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y) * 0.75, s = th * rad + d.y * sl, a = 0.0, dn = 0.10 + 0.75 * pow(clamp(rain_mm / 28.0, 0.0, 1.0), 0.6);
	for (int k = 0; k < 3; k++) {
		float cw = 0.052 + 0.019 * float(k), c = floor(s / cw) + float(k) * 317.0, h = rv_h(vec2(c, rad)), Lc = 0.55 + 0.6 * h, y = (wp.y + anim_time * vf) * (0.9 + 0.2 * h) + h * 41.0, r = floor(y / Lc), f = y - r * Lc, h2 = rv_h(vec2(c, r + rad)), h3 = rv_h(vec2(r, c * 1.7 + 5.0));
		if (h2 > dn) continue;
		float wd = mix(0.0006, 0.0017, h3 * h3), wx = max(wd, px), len = 0.10 + 0.13 * h3, x = abs(fract(s / cw) - 0.2 - 0.6 * h3) * cw;
		a += smoothstep(0.0, 0.03, f) * smoothstep(len, len * 0.6, f) * smoothstep(wx, wx * 0.35, x) * min(1.0, wd / px) * (0.6 + 0.4 * h);
	}
	a *= smoothstep(0.02, 0.3, rain_mm); if (a < 0.004) discard;
	ALBEDO = vec3(0.86, 0.89, 0.93); ROUGHNESS = 1.0; BACKLIGHT = vec3(0.65); NORMAL = VIEW; ALPHA = min(a * 0.62, 0.75);
}
