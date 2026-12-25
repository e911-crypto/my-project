// Солнце в объективе. Углы — в градусах от центра диска; яркость — в долях белого, свет линейный.
// Ореол ~1/θ² — рассеяние в стёклах объектива (закон CIE для бликующей пелены, у хорошего объектива раз в 12 слабее глаза); звезда — 9 лепестков диафрагмы, 18 лучей,
// красный край луча длиннее синего (дифракция ∝ длине волны); блики — отражения диафрагмы между линзами, лежат на прямой через центр кадра. Силы и цвета бликов — ОЦЕНКА.
uniform vec2 sun_uv = vec2(0.5);
uniform float sun_on = 0.0;
uniform float sun_in = 0.0;        // 1 — диск внутри кадра: перекрытие листвой видно по самой картинке
uniform float sun_fov = 55.0;
uniform float sun_haze = 0.0;
uniform vec3 sun_c = vec3(1.0);
uniform float sun_dirt = 0.35;     // пыль на передней линзе
float sg_h(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float sg_poly(vec2 p, float r, float soft) {      // девятиугольник со скруглёнными сторонами — форма зрачка
	float a = atan(p.y, p.x) + 0.21, kb = 6.2831853 / 9.0; float d = length(p) * mix(1.0, cos(mod(a, kb) - kb * 0.5) / cos(kb * 0.5) * 0.965, 0.75); return 1.0 - smoothstep(r - soft, r + soft, d);
}
vec3 sun_glare(sampler2D scr_, vec2 uv, float ar, vec2 frag) {
	vec2 as = vec2(ar, 1.0), d = (uv - sun_uv) * as; float th = length(d) * sun_fov; float vis = sun_on;
	if (sun_in > 0.5) { float l = dot(textureLod(scr_, sun_uv, 4.0).rgb, vec3(0.30, 0.55, 0.15)); vis *= smoothstep(0.62, 0.95, l); }
	vec3 g = sun_c * 3.4 / (th * th + 0.55) + mix(sun_c, vec3(1.0), 0.5) * 0.0045;                       // ореол и общая пелена
	float a = atan(d.y, d.x) + 0.31, kb = 3.14159265 / 9.0, id = floor(a / kb + 0.5), off = abs(a - id * kb) * th, rl = 0.55 + 0.75 * sg_h(vec2(mod(id, 18.0), 7.0));
	vec3 tl = th / (vec3(1.22, 1.0, 0.80) * rl); vec3 fall = 1.5 / (tl * sqrt(tl) + 0.5) * (1.0 - smoothstep(vec3(3.5), vec3(11.0), tl)); float w = 0.040 + 0.0055 * th;
	g += sun_c * fall * exp(-off * off / (w * w)) * (0.82 + 0.18 * cos(tl * 9.0)) * smoothstep(0.20, 0.6, th);
	vec2 ax = (vec2(0.5) - sun_uv) * as; float offax = smoothstep(0.03, 0.30, length(ax)); vec2 pc = (uv - 0.5) * as;
	const vec4 G[6] = vec4[6](vec4(0.36, 0.030, 0.010, 0.0), vec4(0.62, 0.012, 0.030, 1.0), vec4(1.18, 0.060, 0.0060, 2.0), vec4(1.55, 0.021, 0.018, 3.0), vec4(-0.45, 0.044, 0.0065, 1.0), vec4(1.95, 0.135, 0.0036, 4.0));      // место на оси, радиус, сила, цвет покрытия
	const vec3 T[5] = vec3[5](vec3(0.55, 1.0, 0.62), vec3(1.0, 0.70, 0.40), vec3(0.62, 0.72, 1.0), vec3(1.0, 0.55, 0.78), vec3(0.72, 1.0, 0.92));
	for (int i = 0; i < 6; i++) {
		vec4 q = G[i]; vec2 p = pc - ax * q.x; float r = q.y, s = r * 0.10 + 0.0025;
		if (length(p) < r * 1.35 + 0.01) { vec3 b = vec3(sg_poly(p, r * 1.035, s), sg_poly(p, r, s), sg_poly(p, r * 0.965, s)); g += b * T[int(q.w)] * q.z * (0.55 + 0.75 * smoothstep(0.55, 1.0, length(p) / r)) * offax * mix(vec3(1.0), sun_c, 0.6); }
	}
	vec2 cp = uv * as * 11.0, ci = floor(cp); float dirt = 0.0;      // пылинки не в фокусе: круги разного размера, видны только в свете
	for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 c = ci + vec2(float(i), float(j)); float h = sg_h(c + 3.7); if (h < 0.42) { vec2 o = c + vec2(sg_h(c + 11.0), sg_h(c + 23.0)); float r = 0.06 + 0.26 * h * h * 5.0; dirt += sg_poly(cp - o, r, r * 0.35) * (0.25 + 0.75 * sg_h(c + 41.0)); } }
	g += sun_c * dirt * sun_dirt * 0.055 * exp(-th / 11.0);
	vec3 sh = vec3(0.0);      // лучи: дорога к Солнцу по картинке, свет проходит только там, где видно яркое небо
	if (sun_in > 0.5 && sun_haze > 0.02) {
		float jt = sg_h(frag), n = 0.0, len = min(1.0, 0.55 / max(length(d), 0.001)); vec2 sp = (sun_uv - uv) * len / 22.0;
		for (int i = 0; i < 22; i++) { vec2 p = uv + sp * (float(i) + jt); float l = dot(textureLod(scr_, p, 3.0).rgb, vec3(0.30, 0.55, 0.15)); n += smoothstep(0.70, 0.96, l); }
		sh = sun_c * n / 22.0 * sun_haze * 0.34 * exp(-th / 16.0) * (1.0 - smoothstep(0.0, 0.9, length(d)));
	}
	return g * vis + sh * sun_on;
}
