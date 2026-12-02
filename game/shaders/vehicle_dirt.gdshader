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
	float n = fbm(lp * 1.3);
	// налёт снизу: плавный переход вверх с рваной кромкой (не пятнами)
	float low = 1.0 - smoothstep(dirt_h * 0.25, dirt_h * (0.75 + 0.35 * n), hy);
	// брызги: мелкие и редкие, только в нижней половине машины
	float sp = fbm(lp * 4.2 + vec3(3.1));                                   // крупные брызги (не мерцающие точки), только низ машины
	float splash = smoothstep(0.66, 0.8, sp) * (1.0 - smoothstep(dirt_h * 0.6, dirt_h * 1.05, hy));
	// подтёки вниз по вертикальным бортам
	float streak = smoothstep(0.66, 0.82, fbm(vec3(lp.x * 9.0, lp.y * 0.7, lp.z * 9.0))) * (1.0 - smoothstep(dirt_h * 0.6, dirt_h * 1.6, hy)) * (1.0 - abs(wn.y));
	// лёгкая пыль на горизонтальных поверхностях
	float top = smoothstep(0.6, 0.95, wn.y) * (0.25 + 0.25 * n) * (1.0 - smoothstep(dirt_h * 1.2, dirt_h * 1.8, hy));   // пыль на горизонтальном, кроме высоко (козырёк кузова)
	float m = clamp(low * (0.45 + 0.35 * n) + splash * 0.3 + streak * 0.3 + top * 0.25, 0.0, 1.0) * dirt_k;
	// высохшая грязь карьера — серо-бурая (альбедо ≈ 0,3–0,4), мокрая — тёмная
	vec3 dust = vec3(0.42, 0.37, 0.31) * (0.88 + 0.24 * n);
	vec3 mud = vec3(0.16, 0.12, 0.09) * (0.85 + 0.3 * n);
	float mw = clamp(wet * (low + splash) * 1.2, 0.0, 1.0);
	ALBEDO = mix(dust, mud, mw);
	ROUGHNESS = mix(0.95, 0.4, mw);
	SPECULAR = 0.3;
	ALPHA = clamp(m, 0.0, 0.75);
}
