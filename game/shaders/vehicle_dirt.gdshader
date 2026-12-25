shader_type spatial;
// Грязь и пыль на технике — слой поверх материалов модели (material_overlay): снизу (колёса, рама, низ кузова) — налипший
// грунт, выше — брызги из-под колёс и подтёки вниз, на горизонтальных поверхностях — осевшая пыль. В сухую погоду — светлая
// пыль (матовая), в сырость — тёмная мокрая грязь с блеском. Рисунок — в осях детали: грязь на шинах вращается с колесом.
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley, specular_schlick_ggx;

global uniform float ground_wet;
instance uniform float dirt_k = 0.7;    // загрязнённость машины 0..1 (самосвалы, экскаваторы — сильнее, автобусы — слабее)
instance uniform float dirt_y0 = 0.0;   // высота начала координат детали над опорой машины, м
instance uniform float dirt_h = 2.2;    // высота зоны налипшей грязи, м

varying vec3 lp;
varying vec3 wn;
varying float hy;

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	hy = wp.y - NODE_POSITION_WORLD.y + dirt_y0;
	lp = VERTEX;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

float h3(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float vn(vec3 p) {
	vec3 i = floor(p); vec3 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h3(i), h3(i + vec3(1, 0, 0)), f.x), mix(h3(i + vec3(0, 1, 0)), h3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(h3(i + vec3(0, 0, 1)), h3(i + vec3(1, 0, 1)), f.x), mix(h3(i + vec3(0, 1, 1)), h3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float fbm(vec3 p) { return vn(p) * 0.5 + vn(p * 2.13) * 0.3 + vn(p * 4.31) * 0.2; }

void fragment() {
	float wet = clamp(ground_wet, 0.0, 1.0);
	float fw = length(fwidth(lp));
	float n = fbm(lp * 1.3); float n2 = fbm(lp * 7.3 + vec3(3.1));
	float fine = mix(vn(lp * 43.0) * 0.5 + vn(lp * 97.0) * 0.5, 0.5, smoothstep(0.005, 0.016, fw));      // зерно пыли, вдали — ровный тон
	float g = n2 * 0.5 + n * 0.2 + fine * 0.3; float h = hy / dirt_h;
	// снизу вверх: ровная плёнка пыли, плотнее к низу; край размыт, без пятен
	float low = 1.0 - smoothstep(0.05, 0.62 + 0.45 * n, h);
	float film = low * (0.30 + 0.34 * low) * (0.62 + 0.76 * g);
	// мелкие брызги из-под колёс: капли 5…15 мм, у самого низа гуще
	float sp = max(smoothstep(0.80, 0.90, vn(lp * 71.0 + vec3(7.0)) * 0.75 + n2 * 0.35), smoothstep(0.86, 0.95, vn(lp * 33.0) * 0.72 + n2 * 0.38)) * (1.0 - smoothstep(0.004, 0.012, fw));
	float splash = low * low * sp * 0.55;
	// подтёки вниз по вертикальным бортам
	float streak = smoothstep(0.55, 0.90, fbm(vec3(lp.x * 11.0, lp.y * 0.6, lp.z * 11.0))) * (1.0 - smoothstep(0.5, 1.5, h)) * (1.0 - abs(wn.y));
	// осевшая пыль: полки, крылья, настилы — на любой высоте, выше слабее
	float top = smoothstep(0.45, 0.95, wn.y) * (0.45 + 0.55 * g) * (1.0 - 0.6 * smoothstep(0.9, 1.9, h));
	float m = clamp(max(max(film, top * 0.60) + splash, 0.0) + streak * 0.14, 0.0, 1.0) * mix(dirt_k, 1.0, 0.25 * splash);
	// пыль дорог карьера — охристо-бурая (сухая), мокрая — тёмная
	vec3 dust = vec3(0.385, 0.310, 0.220) * (0.80 + 0.40 * g);
	vec3 mud = vec3(0.16, 0.12, 0.09) * (0.85 + 0.3 * n);
	float mw = clamp(wet * (low + splash) * 1.2, 0.0, 1.0); m = clamp(m * (1.0 + 0.5 * mw), 0.0, 1.0);
	ALBEDO = mix(dust, mud, mw);
	ROUGHNESS = mix(0.95, 0.4, mw);
	SPECULAR = 0.3;
	ALPHA = clamp(m, 0.0, 0.88);
}
