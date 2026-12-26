shader_type spatial;
// Следы жизни в салоне — слой поверх отделки (material_overlay): пыль на торпедо и полках с разводами от тряпки, песок и сухая земля на ковриках,
// потёртости от обуви понизу дверей, залощенная руками кожа руля и сидений. В сырую погоду песок на полу становится грязью.
// Рисунок — в осях машины (у руля — в осях руля), поэтому он не скользит при движении.
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley, specular_schlick_ggx;

global uniform float ground_wet;
// общая ячейка загрязнённости (9): x — запущенность салона 0…1; y — высота начала координат детали над опорой, м; z — высота пола салона над опорой, м; w — 1 отделка, 2 руль, 3 сиденье
instance uniform vec4 dirt_v : instance_index(9) = vec4(0.5, 0.0, 0.6, 1.0);

varying vec3 lp;
varying vec3 wn;
varying float hy;      // высота точки над полом салона, м

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	hy = wp.y - NODE_POSITION_WORLD.y + dirt_v.y - dirt_v.z;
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

// россыпь зёрен: ячейка s, м; q — плотность 0…1. Возвращает: покрытие, тон, наклон поверхности зерна (x, z); отрицательное покрытие —
// тень зерна на полу вплотную к нему (без неё зёрна выглядели белыми крапинками краски — кадр 173)
vec4 grains(vec2 p, float s, float q, float px) {
	vec2 c = p / s, i = floor(c); vec4 best = vec4(0.0); float sh = 0.0;
	for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
		vec2 j = i + vec2(float(x), float(y)); float a = h3(vec3(j, 1.7)), b = h3(vec3(j, 4.3)), d = h3(vec3(j, 8.9));
		if (d > q) continue;
		float an = b * 6.283; vec2 o = c - j - vec2(0.25 + 0.5 * a, 0.25 + 0.5 * b); o = vec2(o.x * cos(an) - o.y * sin(an), o.x * sin(an) + o.y * cos(an)) * vec2(1.0, 1.15 + 0.6 * a);
		float w = atan(o.y, o.x), r = mix(0.09, 0.27, a * a * a) * (1.0 + 0.16 * sin(w * 3.0 + a * 40.0) + 0.09 * sin(w * 5.0 + b * 40.0)), l = length(o);
		float v = 1.0 - smoothstep(r - px / s * 0.7, r + px / s * 0.7, l);
		sh = max(sh, 1.0 - smoothstep(r, r * 1.7, l));
		if (v > best.x) { vec2 g = o / max(r, 1e-4); g = vec2(g.x * cos(an) + g.y * sin(an), -g.x * sin(an) + g.y * cos(an)); best = vec4(v, fract(a * 7.31 + b * 3.1), g * 0.85); }
	}
	return best.x > 0.02 ? best : vec4(-sh, 0.0, 0.0, 0.0);
}

void fragment() {
	float k = dirt_v.x, wet = smoothstep(0.35, 0.75, ground_wet);
	float fw = length(fwidth(lp));
	float n = fbm(lp * 5.0), n2 = fbm(lp * 21.0 + vec3(5.7));
	float mote = mix(vn(lp * 900.0) * 0.6 + vn(lp * 370.0) * 0.4, 0.5, smoothstep(0.0006, 0.0022, fw));      // отдельные пылинки видны только вблизи
	vec3 col = vec3(0.36, 0.345, 0.32); float a = 0.0, rgh = 0.95; vec2 slope = vec2(0.0);
	if (dirt_v.w > 2.5) {      // сиденье: середина подушки и спинки залощена, в складках крошки и пыль
		float sit = smoothstep(0.30, 0.62, n * 0.6 + 0.35);
		a = 0.16 * k * sit; col = vec3(0.030); rgh = 0.34;
		vec4 cg = grains(lp.xz, 0.0062, 0.06 * smoothstep(0.40, 0.70, n2), fw); vec2 cr = max(cg.xy, vec2(0.0)) * smoothstep(0.6, 0.9, wn.y) * (1.0 - smoothstep(0.002, 0.005, fw)); slope = cg.zw * cr.x;
		a = mix(a, 0.62, cr.x * k); col = mix(col, mix(vec3(0.42, 0.36, 0.28), vec3(0.10, 0.08, 0.06), step(0.6, cr.y)), cr.x); rgh = mix(rgh, 0.95, cr.x);
	} else if (dirt_v.w > 1.5) {      // руль: кожа блестит там, где лежат руки («без десяти два»)
		float r = length(lp.xy), an = atan(lp.y, abs(lp.x));
		float hand = smoothstep(0.62, 0.16, abs(an - 0.30)) * smoothstep(0.150, 0.168, r);
		a = 0.85 * k * hand * (0.55 + 0.75 * n); col = vec3(0.026); rgh = mix(0.42, 0.20, hand);
		float ds = smoothstep(0.55, 0.95, wn.y) * (1.0 - hand) * 0.10 * k * (0.5 + mote);
		if (ds > a) { a = ds; col = vec3(0.36, 0.345, 0.32); rgh = 0.95; }
	} else {
		float up = smoothstep(0.55, 0.92, wn.y);
		// пыль на горизонтальном: ровный налёт, протёртый тряпкой дугами, гуще там, куда рука не достаёт
		float wipe = smoothstep(0.35, 0.65, vn(vec3(length(lp.xz - vec2(0.55, -0.35)) * 17.0, 3.0, atan(lp.z + 0.35, lp.x - 0.55) * 1.6)));
		float dst = up * smoothstep(0.45, 0.62, hy) * (0.10 + 0.20 * n) * (0.55 + 0.65 * wipe) * (0.55 + 0.90 * mote);
		// песок и земля на полу: россыпь зёрен 1…4 мм и налёт пятнами, в сырость — тёмная грязь
		float fl = (1.0 - 0.75 * smoothstep(0.05, 0.42, hy)) * (1.0 - smoothstep(0.40, 0.55, hy)) * smoothstep(0.35, 0.80, wn.y);
		float pat = smoothstep(0.30, 0.68, n * 0.60 + fbm(lp * 1.9 + vec3(9.0)) * 0.50);
		vec4 g1 = grains(lp.xz, 0.0046, 0.14 + 0.66 * pat * n2, fw), g2 = grains(lp.xz + vec2(3.1), 0.0135, 0.015 + 0.13 * pat * n2, fw);
		vec4 gg = g2.x > 0.5 ? g2 : g1; float shd = max(-g1.x, -g2.x) * step(gg.x, 0.02); gg.x = max(gg.x, 0.0); float far = smoothstep(0.0016, 0.0050, fw), gr = mix(gg.x, 0.16 + 0.25 * pat * n2, far);
		float snd = fl * max((0.10 + 0.34 * pat) * (0.45 + 0.75 * n2) * (0.75 + 0.5 * mote), gr * 0.85);
		// низ дверей и боковины: потёртости подошвами — короткие косые штрихи, над полом полоса пыли
		float low = (1.0 - smoothstep(0.10, 0.30, hy)) * (1.0 - smoothstep(0.35, 0.65, abs(wn.y)));
		float sc = smoothstep(0.66, 0.80, vn(vec3(lp.x * 9.0, lp.y * 160.0 + lp.z * 22.0, lp.z * 9.0)) * 0.7 + n * 0.35) * low;
		a = max(max(dst * k, snd * k * 1.25), max(sc * 0.30, low * 0.10 * (0.5 + n)) * k);
		vec3 sand = mix(vec3(0.245, 0.208, 0.160), mix(vec3(0.300, 0.250, 0.190), vec3(0.085, 0.072, 0.060), gg.y), gg.x * (1.0 - far)), mud = vec3(0.105, 0.080, 0.058);
		float s = clamp(snd * 4.0, 0.0, 1.0);
		col = mix(col * (0.85 + 0.3 * n2), mix(sand, mud, wet), s); rgh = mix(0.95, 0.38, wet * s);
		a = mix(a, min(a * 1.35, 0.9), wet * s);
		shd *= fl * (1.0 - far) * (1.0 - wet); col = mix(col, vec3(0.020, 0.018, 0.016), shd * 0.8); a = max(a, shd * 0.55 * k);
		slope = gg.zw * gg.x * fl * (1.0 - far);
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn + (MODEL_MATRIX * vec4(slope.x, 0.0, slope.y, 0.0)).xyz), 0.0)).xyz);      // зерно выпуклое
	ALBEDO = col; ROUGHNESS = rgh; SPECULAR = 0.45; ALPHA = clamp(a, 0.0, 0.9);
}
