shader_type spatial;
// Грязь и пыль на технике — слой поверх материалов модели (material_overlay): снизу (колёса, рама, низ кузова) — налипший
// грунт, выше — брызги из-под колёс и подтёки вниз, на горизонтальных поверхностях — осевшая пыль. В сухую погоду — светлая
// пыль (матовая), в сырость — тёмная мокрая грязь с блеском. Рисунок — в осях детали: грязь на шинах вращается с колесом.
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley, specular_schlick_ggx;

global uniform float ground_wet;
global uniform float ground_rain;
global uniform float ground_freeze;
// Ячейки параметров детали у всех шейдеров техники — разные и заданы числом: на одной детали стоят и краска, и стекло, и эта накладка,
// а движок раздаёт ячейки каждому шейдеру с нуля. Таблица: 0–8 дворники (у шины — её износ), 9 загрязнённость, 10–11 грунт и вода, 12 вмятины, 13–15 снег.
instance uniform vec4 dirt_v : instance_index(9) = vec4(0.7, 0.0, 2.2, 1.0);      // x — загрязнённость машины 0…1; y — высота начала координат детали над опорой, м; z — высота зоны налипшей грязи, м; w — деталь-стенка салона: 1 — обычная, 2 — перёд кузова, 3 / 4 — левый / правый борт (с внутренней стороны почти чисто)
#define dirt_k dirt_v.x
#define dirt_y0 dirt_v.y
#define dirt_h dirt_v.z

varying vec3 lp;
varying vec3 wn;
varying float hy;
varying float ins;     // 1 — сторона, обращённая в салон
varying float bk;      // грань смотрит назад по ходу машины: туда завихрение за кузовом несёт больше всего пыли

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	hy = wp.y - NODE_POSITION_WORLD.y + dirt_y0;
	lp = VERTEX;
	float wl = floor(dirt_v.w + 0.0001), dt = fract(dirt_v.w + 0.0001) * 20.0;      // стенка салона и расстояние от хвоста машины до начала осей детали, м (0 — деталь «кормой» не считается)
	bk = dt < 0.01 ? 0.0 : smoothstep(0.35, 0.90, -NORMAL.z) * (1.0 - smoothstep(0.5, 1.1, VERTEX.z + dt));      // только у самого хвоста: зеркала, рамки стёкол и щётки смотрят назад, но пыль на них не летит
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float ot = wl < 1.5 ? 1.0 : (wl < 2.5 ? NORMAL.z + NORMAL.x * sign(VERTEX.x) : (wl < 3.5 ? NORMAL.x : -NORMAL.x)); ins = 1.0 - smoothstep(-0.15, 0.15, ot);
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
	float low = 1.0 - smoothstep(0.05, 0.56 + 0.40 * n, h);
	float film = low * (0.52 + 0.56 * low) * (0.62 + 0.76 * g);
	film += 0.55 * (1.0 - smoothstep(0.08, 0.48 + 0.12 * n2, h)) * (0.55 + 0.9 * g) * smoothstep(0.20, 0.35, dirt_k);      // у порогов слой толще: белая дверь внизу не чище тёмной юбки рядом
	// корма: пыль поднимается выше — до верха заднего борта и стекла
	film = max(film, bk * (1.0 - smoothstep(0.55 + 0.35 * n, 1.55, h)) * (0.34 + 0.30 * g) * smoothstep(0.20, 0.35, dirt_k));
	// мелкие брызги из-под колёс: капли 5…15 мм, у самого низа гуще
	float sp = max(smoothstep(0.80, 0.90, vn(lp * 71.0 + vec3(7.0)) * 0.75 + n2 * 0.35), smoothstep(0.86, 0.95, vn(lp * 33.0) * 0.72 + n2 * 0.38)) * (1.0 - smoothstep(0.004, 0.012, fw));
	float splash = low * low * sp * 0.55 * smoothstep(0.20, 0.35, dirt_k);      // в салоне (dirt_k меньше 0,2) брызг из-под колёс нет
	// подтёки вниз по вертикальным бортам
	float streak = smoothstep(0.55, 0.90, fbm(vec3(lp.x * 11.0, lp.y * 0.6, lp.z * 11.0))) * (1.0 - smoothstep(0.5, 1.5, h)) * (1.0 - abs(wn.y));
	// осевшая пыль: полки, крылья, настилы — на любой высоте, выше слабее
	float top = smoothstep(0.45, 0.95, wn.y) * (0.45 + 0.55 * g) * (1.0 - 0.6 * smoothstep(0.9, 1.9, h));
	float m = clamp(max(max(film, top * mix(0.60, 0.24, smoothstep(0.20, 0.35, dirt_k))) + splash, 0.0) + streak * 0.14, 0.0, 1.0) * mix(dirt_k, 1.0, 0.25 * splash);
	float pale = smoothstep(0.34, 0.48, dirt_k);      // светлая краска: у чёрных машин (dirt_k около 0,3) тонкая пыль видна и без усиления
	m = mix(m * mix(1.0, mix(0.50, 1.0, smoothstep(0.10, 0.55, low)), smoothstep(0.20, 0.30, dirt_k) * (1.0 - pale)), 1.0 - exp(-3.0 * m), smoothstep(0.20, 0.35, dirt_k) * pale) * mix(1.0, 0.12, ins);      // пыль ложится слоями и закрывает краску: на белом борту тонкая плёнка иначе не видна (замер на стенде: 203 → 183 из 255)
	// пыль дорог карьера — серо-бурая (сухая; насыщенная охра делала чёрную машину коричневой, кадр 163 от 26.12.2026), мокрая — тёмная
	vec3 dust = mix(vec3(0.342, 0.338, 0.330), vec3(0.395, 0.340, 0.268), smoothstep(0.10, 0.60, m)) * (0.80 + 0.40 * g);      // тонкий слой рассеивает свет почти серым, охра видна только в толстом (кадр 172: чёрная машина вышла бурой)
	vec3 mud = vec3(0.125, 0.097, 0.072) * (0.85 + 0.3 * n);
	float mw = clamp(wet * (0.35 + low + splash) * 1.2, 0.0, 1.0);
	// сырость не прибавляет слоя: вода размывает плёнку, густо остаётся только у порогов, на колёсах и за ними; дождь смывает её сверху и дорожками по бортам
	float rn = clamp(ground_rain, 0.0, 1.0) * (1.0 - clamp(ground_freeze, 0.0, 1.0)), riv = smoothstep(0.42, 0.66, fbm(vec3(lp.x * 17.0, lp.y * 0.9, lp.z * 17.0)));
	m *= mix(1.0, (0.32 + 0.68 * low * low) * (0.70 + 0.60 * n2), mw);
	m *= 1.0 - rn * (0.80 * smoothstep(0.35, 0.85, wn.y) + 0.45 * riv * (1.0 - abs(wn.y)) * (1.0 - 0.6 * low * low));
	ALBEDO = mix(dust, mud, mw);
	ROUGHNESS = mix(0.95, 0.4, mw);
	SPECULAR = 0.3;
	ALPHA = clamp(m, 0.0, 0.88);
}
