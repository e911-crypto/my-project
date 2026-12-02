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
	float n = fbm(lp * 1.7);
	float low = 1.0 - smoothstep(dirt_h * 0.3, dirt_h * (0.85 + 0.3 * n), hy);                       // сплошной налёт снизу
	float sp = fbm(lp * 7.5 + vec3(3.1));
	float splash = smoothstep(0.58, 0.78, sp) * (1.0 - smoothstep(dirt_h, dirt_h * 1.9, hy));         // брызги выше
	float streak = smoothstep(0.62, 0.8, fbm(vec3(lp.x * 9.0, lp.y * 0.8, lp.z * 9.0))) * (1.0 - smoothstep(dirt_h * 0.8, dirt_h * 2.2, hy)) * (1.0 - abs(wn.y));   // подтёки вниз по бортам
	float top = smoothstep(0.55, 0.9, wn.y) * (0.45 + 0.4 * n);                                       // пыль на горизонтальном
	float m = clamp(low * (0.5 + 0.6 * n) + splash * 0.55 + streak * 0.5 + top * 0.6, 0.0, 1.0) * dirt_k;
	vec3 dust = vec3(0.6, 0.54, 0.45) * (0.85 + 0.3 * n);
	vec3 mud = vec3(0.17, 0.13, 0.095) * (0.8 + 0.4 * n);
	float mw = clamp(wet * (low + splash) * 1.2, 0.0, 1.0);                                           // мокрая грязь — снизу и в брызгах
	ALBEDO = mix(dust, mud, mw);
	ROUGHNESS = mix(0.95, 0.38, mw);
	SPECULAR = 0.35;
	ALPHA = clamp(m * 1.15, 0.0, 0.93);
}
