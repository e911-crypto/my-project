// Торговое оборудование (автоматы, банкоматы): один материал на предмет. Свойства — в вершинах:
// COLOR.rgb — цвет (корень из линейного), COLOR.a — свечение; UV — атлас; UV2.x — шероховатость, UV2.y — вид рельефа + 0,9·металл;
// CUSTOM0.rgb — рассчитанный свет внутренней подсветки (корень), CUSTOM0.a — затенение.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable, hint_default_white;
uniform sampler2D t_n : filter_linear_mipmap_anisotropic, repeat_enable;      // rg — фольга, ba — порошковая краска
uniform sampler2D t_g : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black;     // r — отпечатки, g — царапины, b — пятнистость
uniform vec3 led_col = vec3(0.93, 0.97, 1.0);
uniform float led = 0.8;           // сила рассчитанной подсветки
uniform float glow = 1.6;          // яркость светящихся деталей
uniform float wear = 1.0;          // отпечатки и царапины
uniform float wear_lim = 0.35;     // ярче подсвечено — без следов рук (товар за стеклом)
uniform vec4 strip = vec4(0.0);    // светодиодные полосы: x левой, x правой, z, 0/1 — есть ли
uniform vec2 strip_y = vec2(0.6, 1.8);
varying vec3 lp; varying vec3 ln; varying vec4 base; varying vec4 lit;

void vertex() { lp = VERTEX; ln = NORMAL; base = COLOR; lit = CUSTOM0; }

float strip_spec(vec3 n, vec3 v, float x, float a) {
	vec3 p0 = vec3(x, strip_y.x, strip.z) - lp; vec3 d = vec3(0.0, strip_y.y - strip_y.x, 0.0); vec3 r = reflect(-v, n);
	float rd = dot(r, d); float t = clamp((dot(r, p0) * rd - dot(p0, d)) / max(dot(d, d) - rd * rd, 1e-4), 0.0, 1.0);
	vec3 L = p0 + d * t; float dist = max(length(L), 0.02); vec3 l = L / dist; vec3 h = normalize(l + v);
	float nl = max(dot(n, l), 0.0); float nh = max(dot(n, h), 0.0); float a2 = clamp(a + 0.006 / dist, 0.0, 1.0); a2 *= a2;
	float q = nh * nh * (a2 * a2 - 1.0) + 1.0; float D = a2 * a2 / (3.1416 * q * q) * (a * a) / max(a2, 1e-4);
	return min(D, 6.0) * nl * 0.010 / (dist + 0.05);
}

void fragment() {
	vec3 n0 = normalize(ln); vec3 nd = n0; float kind = floor(UV2.y + 0.05); float m = clamp((UV2.y - kind) / 0.9, 0.0, 1.0); float r = UV2.x;
	vec3 alb = base.rgb * base.rgb * texture(atlas, UV).rgb;
	vec3 an = abs(n0); vec3 T = (an.x >= an.y && an.x >= an.z) ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0); vec3 B = normalize(cross(n0, T)); T = cross(B, n0);
	vec2 q = (an.x >= an.y && an.x >= an.z) ? lp.zy : (an.y >= an.z) ? lp.xz : lp.xy;
	if (kind > 0.5 && kind < 1.5) { vec2 t = texture(t_n, q * 9.0).ba * 2.0 - 1.0; nd = normalize(n0 + (T * t.x + B * t.y) * 0.055); }
	else if (kind > 1.5 && kind < 2.5) { vec2 t = texture(t_n, q * 6.5 + floor(base.rg * 37.0) * 0.37).rg * 2.0 - 1.0; vec2 t2 = texture(t_n, q * 15.0).rg * 2.0 - 1.0; nd = normalize(n0 + (T * t.x + B * t.y) * 0.42 + (T * t2.x + B * t2.y) * 0.14); }
	else if (kind > 2.5 && kind < 3.5) { vec2 t = texture(t_n, q * 14.0).ba * 2.0 - 1.0; nd = normalize(n0 + (T * t.x + B * t.y) * 0.05); }
	vec3 g = texture(t_g, q * 1.9 + n0.xy * 0.31).rgb; vec3 g2 = texture(t_g, q * 0.83 + 0.17).rgb;
	if (lit.r + lit.g < wear_lim && base.a < 0.02) {
		float hand = smoothstep(0.55, 0.9, lp.y) * (1.0 - smoothstep(1.45, 1.75, lp.y));                 // где берутся руками
		r = clamp(r + (g.r * 0.11 * (0.12 + hand) + (g2.b - 0.5) * 0.05 + g.g * 0.10) * wear, 0.05, 1.0);
		alb = mix(alb, vec3(0.42), (g.g * 0.05 + g2.g * 0.03) * wear * (1.0 - m)); alb *= 1.0 + (g2.b - 0.5) * 0.06 * wear;
		float low = 1.0 - smoothstep(0.0, 0.34, lp.y); alb = mix(alb, vec3(0.20, 0.18, 0.155), low * low * (0.05 + 0.11 * g2.b) * wear); r = mix(r, 0.75, low * 0.35 * wear);      // пыль у пола
	}
	vec3 irr = lit.rgb * lit.rgb * led_col * led;
	vec3 em = alb * (1.0 - 0.75 * m) * irr;
	if (strip.w > 0.5 && irr.g > 0.002 && base.a < 0.02) {
		vec3 v = normalize((inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz - lp); float a = max(r * r, 0.012);
		vec3 f0 = mix(vec3(0.045), alb, m); float vis = clamp(irr.g / max(led, 0.01) * 2.2, 0.0, 1.0);
		em += led_col * f0 * (strip_spec(nd, v, strip.x, a) + strip_spec(nd, v, strip.y, a)) * vis * led * 34.0; em += f0 * irr * 0.45;
	}
	if (kind > 3.5) {      // напиток в бутылке: середина просвечивает, края гуще
		vec3 vo = normalize((inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz - lp); float c = clamp(dot(vo, n0), 0.0, 1.0); float th = mix(0.42, 1.35, smoothstep(0.05, 0.95, c));
		em = em * th + pow(alb, vec3(0.72)) * irr * 0.55 * c * c; alb *= mix(0.55, 1.0, c);
	}
	em += alb * base.a * glow;
	ALBEDO = alb * (1.0 - step(0.02, base.a)); ROUGHNESS = r; METALLIC = m; SPECULAR = 0.5 * mix(0.25, 1.0, lit.a);
	EMISSION = em; AO = lit.a; AO_LIGHT_AFFECT = 0.55;
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(nd, 0.0)).xyz);
}
