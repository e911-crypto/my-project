#ifndef SOIL_FIELD_INC
#define SOIL_FIELD_INC
// Колеи и следы (scripts/world/soil_field.gd): настоящая высота грунта по клеткам 0,125 м в окне 128 × 128 м вокруг камеры.
// soil_map — 64 слоя по плитке 16 м (с каймой в 1 клетку): h — высота, м; s — путь колеса, м; l — место поперёк следа −1…1; k — чёткость (шина > 0, гусеница < 0).
global uniform sampler2DArray soil_map : filter_linear, repeat_disable;
global uniform vec4 soil_win;                  // начало окна x, z; размер; 1 — есть данные

bool sf_in(vec2 p) { vec2 q = p - soil_win.xy; return soil_win.w > 0.5 && min(q.x, q.y) > 0.2 && max(q.x, q.y) < soil_win.z - 0.2; }
vec3 sf_uv(vec2 p) { vec2 g = (p + 1000.0) / 16.0; vec2 t = floor(g); return vec3(((g - t) * 128.0 + 1.0) / 130.0, mod(t.y, 8.0) * 8.0 + mod(t.x, 8.0)); }
// высота грунта, м (для вершин подробной сетки)
float sf_height(vec2 p) { return sf_in(p) ? textureLod(soil_map, sf_uv(p), 0.0).r : 0.0; }
vec4 sf_cell(vec2 p) { vec3 u = sf_uv(p); return texelFetch(soil_map, ivec3(ivec2(clamp(u.xy * 130.0, vec2(1.0), vec2(128.99))), int(u.z)), 0); }

// Отпечаток грунтозацепов, 0…1 (1 — вдавлено глубже всего). Шина 27.00R49 E4: 36 грунтозацепов на сторону, шаг 8,45 м / 36 = 0,235 м, «ёлочка»; гусеница SD32: шаг 0,216 м
float sf_tread(float s, float l, bool track) {
	if (track) { float u = fract(s / 0.216); return smoothstep(0.0, 0.10, u) * (1.0 - smoothstep(0.16, 0.30, u)); }
	float a = abs(l), u = fract((s + a * 0.09) / 0.235 + (l > 0.0 ? 0.5 : 0.0));
	float lug = smoothstep(0.0, 0.07, u) * (1.0 - smoothstep(0.62, 0.70, u)) * smoothstep(0.10, 0.17, a);
	return max(lug, (1.0 - smoothstep(0.04, 0.10, a)) * 0.8);
}

// Всё для точки поверхности: h — высота; g — уклон (dh/dx, dh/dz) вместе с рисунком протектора; pack — уплотнение 0…1; loose — рыхлый валик 0…1
struct SoilPt { float h; vec2 g; float pack; float loose; float lug; };
SoilPt sf_point(vec2 p, float px) {               // px — размер пикселя на земле, м
	SoilPt o; o.h = 0.0; o.g = vec2(0.0); o.pack = 0.0; o.loose = 0.0; o.lug = 0.0; if (!sf_in(p)) return o;
	float e = max(0.125, px); o.h = textureLod(soil_map, sf_uv(p), 0.0).r;
	o.g = vec2(sf_height(p + vec2(e, 0.0)) - sf_height(p - vec2(e, 0.0)), sf_height(p + vec2(0.0, e)) - sf_height(p - vec2(0.0, e))) / (2.0 * e);
	vec4 c = sf_cell(p); float k = abs(c.a); o.pack = clamp(k * smoothstep(0.0005, 0.012, -o.h + 0.004), 0.0, 1.0); o.loose = smoothstep(0.006, 0.05, o.h);
	if (k > 0.03 && px < 0.09) {
		vec2 pc = (floor((p + 1000.0) / 0.125) + 0.5) * 0.125 - 1000.0;
		float sx = sf_cell(p + vec2(0.125, 0.0)).g - sf_cell(p - vec2(0.125, 0.0)).g, sz = sf_cell(p + vec2(0.0, 0.125)).g - sf_cell(p - vec2(0.0, 0.125)).g;
		vec2 d = vec2(sx, sz) / 0.25; float m = length(d);                                              // направление хода — по росту пути от клетки к клетке
		if (m > 0.6 && m < 1.6) {
			d /= m; vec2 r = vec2(-d.y, d.x); vec2 q = p - pc; float s = c.g + dot(q, d), hw = c.a < 0.0 ? 0.28 : 0.345, l = c.b + dot(q, r) / hw; bool tr = c.a < 0.0;
			float amp = min(0.028, max(0.0, -o.h) * 0.7 + 0.002) * k * (1.0 - smoothstep(0.03, 0.09, px)); float w = 0.012;
			float t0 = sf_tread(s, l, tr), ts = (sf_tread(s + w, l, tr) - sf_tread(s - w, l, tr)) / (2.0 * w), tl = (sf_tread(s, l + w / hw, tr) - sf_tread(s, l - w / hw, tr)) / (2.0 * w);
			o.g -= clamp((d * ts + r * tl) * amp, vec2(-0.9), vec2(0.9)); o.h -= t0 * amp; o.lug = t0 * k * (1.0 - smoothstep(0.03, 0.09, px));
		}
	}
	return o;
}
// След на снегу глубиной d (м): press — прикатано 0…1, g — уклон вместе с отпечатком грунтозацепов, berm — выдавленный снег по краю, м
float sf_mark(vec2 p) { return sf_in(p) ? abs(textureLod(soil_map, sf_uv(p), 0.0).a) : 0.0; }
struct SnowMark { float press; vec2 g; float berm; float lug; };
SnowMark sf_snow(vec2 p, float d, float px) {
	SnowMark o; o.press = 0.0; o.g = vec2(0.0); o.berm = 0.0; o.lug = 0.0; if (d < 0.004 || !sf_in(p)) return o;
	float k = sf_mark(p); vec2 e = vec2(0.10, 0.0); float kx = sf_mark(p + e) - sf_mark(p - e), kz = sf_mark(p + e.yx) - sf_mark(p - e.yx), nz = 0.55 + 0.9 * fract(sin(dot(floor(p / 0.07), vec2(12.9898, 78.233))) * 43758.5453);
	float wide = max(max(sf_mark(p + vec2(0.19, 0.0)), sf_mark(p - vec2(0.19, 0.0))), max(sf_mark(p + vec2(0.0, 0.19)), sf_mark(p - vec2(0.0, 0.19))));
	o.press = smoothstep(0.30, 0.62, k); o.berm = (1.0 - o.press) * smoothstep(0.1, 0.8, wide) * d * 0.45 * nz; o.g = -vec2(kx, kz) / 0.2 * d * 0.55;      // стенка следа
	vec4 c = sf_cell(p);
	if (o.press > 0.02 && px < 0.09) {
		vec2 pc = (floor((p + 1000.0) / 0.125) + 0.5) * 0.125 - 1000.0; float sx = sf_cell(p + vec2(0.125, 0.0)).g - sf_cell(p - vec2(0.125, 0.0)).g, sz = sf_cell(p + vec2(0.0, 0.125)).g - sf_cell(p - vec2(0.0, 0.125)).g; vec2 v = vec2(sx, sz) / 0.25; float m = length(v);
		if (m > 0.6 && m < 1.6) {
			v /= m; vec2 r = vec2(-v.y, v.x), q = p - pc; bool tr = c.a < 0.0; float s = c.g + dot(q, v), hw = tr ? 0.28 : 0.345, l = c.b + dot(q, r) / hw, w = 0.012, amp = min(0.045, d * 0.40) * o.press * (1.0 - smoothstep(0.03, 0.09, px));
			float t0 = sf_tread(s, l, tr), ts = (sf_tread(s + w, l, tr) - sf_tread(s - w, l, tr)) / (2.0 * w), tl = (sf_tread(s, l + w / hw, tr) - sf_tread(s, l - w / hw, tr)) / (2.0 * w); o.g -= clamp((v * ts + r * tl) * amp, vec2(-1.1), vec2(1.1)); o.lug = t0 * o.press * (1.0 - smoothstep(0.03, 0.09, px));
		}
	}
	return o;
}
#endif
