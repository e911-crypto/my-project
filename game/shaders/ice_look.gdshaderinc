// Лёд сосулек и наледи. Прозрачное тело как цилиндрическая линза: фон перевёрнут и сдвинут на угол двойного преломления (n = 1,31) с учётом расстояния
// до того, что позади; внутри — мутная сердцевина из мокрого льда с пузырьками и слоями нарастания; солнце просвечивает и собирается в яркую черту.
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D dpt : hint_depth_texture, repeat_disable, filter_nearest;
varying vec3 ice_out;      // куда уходит луч взгляда, прошедший лёд (оси камеры)
varying vec2 ice_k;        // мутность, влажность
// n — нормаль, v — к глазу (оси камеры); R — радиус здесь, м; p — развёртка вдоль тела, м (x — поперёк, y — вдоль); mush — доля мутного льда; seed — случайное
void ice_body(vec3 n, vec3 v, vec3 pos, vec2 suv, mat4 proj, mat4 iproj, float R, vec2 p, float mush, float seed, float px, float wet, out vec3 alb, out vec3 em, out float rgh, out vec3 io, out vec2 ik) {
	float ci = clamp(dot(n, v), 0.02, 1.0), si = sqrt(1.0 - ci * ci), st = si / 1.31, dev = 2.0 * (asin(si) - asin(st)); vec3 side = -(n - v * ci); side = si > 0.01 ? side / si : vec3(0.0);
	vec3 rd = normalize(-v * cos(dev) + side * sin(dev)); io = rd;
	float d0 = textureLod(dpt, suv, 0.0).r; vec4 q = iproj * vec4(suv * 2.0 - 1.0, d0, 1.0); float back = clamp(-q.z / q.w + pos.z, 0.02, 400.0);      // до фона за льдом, м
	vec3 hit = pos + rd * min(back / max(-rd.z, 0.25), 400.0); vec4 c = proj * vec4(hit, 1.0); vec2 u = c.w > 0.01 ? c.xy / c.w * 0.5 + 0.5 : suv; vec2 lim = clamp(u, vec2(0.004), vec2(0.996)); float off = smoothstep(0.0, 0.25, length(u - lim));
	// сердцевина: внутренний цилиндр виден увеличенным в n раз
	float rc = clamp(mush * (0.55 + 0.75 * rf_n(vec2(p.y * 11.0, seed * 60.0))), 0.0, 0.92), lat = si / 1.31, core = rc > 0.03 ? smoothstep(rc, rc * 0.35, lat) : 0.0;
	float lay = 0.55 + 0.45 * rf_n(vec2(p.y * 95.0 + 2.0 * rf_n(p * 60.0), seed * 31.0)), vein = rf_n(vec2(lat / max(rc, 0.05) * 3.0 * sign(side.x + 1e-4) + seed * 9.0, p.y * 26.0)); core *= lay * (0.45 + 0.75 * vein);
	float fd = 1.0 - smoothstep(0.0006, 0.0022, px), bub = 0.0;      // пузырьки: цепочки вдоль оси, 0,5–1,5 мм
	if (fd > 0.0) for (int k = 0; k < 2; k++) { float cs = k == 0 ? 0.0042 : 0.0021; vec2 g = vec2(p.x * 1.31, p.y) / cs + float(k) * 5.7 + seed * 40.0, i = floor(g), o = g - i - 0.5; float h = rf_h(i + 1.7); o += (vec2(rf_h(i + 9.0), rf_h(i + 17.0)) - 0.5) * 0.4; o.y *= 0.75;
		float rr = 0.07 + 0.14 * h * h, dd = length(o); bub = max(bub, (smoothstep(rr, rr * 0.5, dd) - 0.55 * smoothstep(rr * 0.6, rr * 0.2, dd)) * step(rf_h(i + 29.0), 0.05 + 0.40 * rc * smoothstep(1.1, 0.2, lat))); }
	bub *= fd; float mil = clamp(core * 0.85 + bub * 0.20, 0.0, 0.93);
	float lod = mix(0.4, 4.6, clamp(mil * 1.1 + off * 0.6 + 0.10, 0.0, 1.0)); vec2 ab = (lim - suv) * 0.012; vec3 bg = vec3(textureLod(scr, lim + ab, lod).r, textureLod(scr, lim, lod).g, textureLod(scr, lim - ab, lod).b);
	float path = 2.0 * R * sqrt(max(1.0 - st * st, 0.0)), F = 0.02 + 0.98 * pow(1.0 - ci, 5.0); vec3 tr = exp(-vec3(5.2, 1.9, 1.25) * path) * (1.0 - F);
	tr *= mix(1.0, 0.62, smoothstep(0.80, 0.97, si));      // край: луч уходит вбок, сквозь соседние слои
	alb = vec3(0.86, 0.90, 0.92) * mil; em = bg * tr * (1.0 - mil); rgh = mix(mix(0.10, 0.30, mil), 0.035, wet); ik = vec2(mil, wet);
}
void light() {
	float nl = dot(NORMAL, LIGHT); vec3 sun = LIGHT_COLOR * ATTENUATION, h = normalize(VIEW + LIGHT); float nh = clamp(dot(NORMAL, h), 0.0, 1.0), a = max(ROUGHNESS * ROUGHNESS, 0.004), a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0, D = a2 / (PI * d * d), vh = clamp(dot(VIEW, h), 0.0, 1.0), Fr = 0.02 + 0.98 * pow(1.0 - vh, 5.0);
	DIFFUSE_LIGHT += sun / PI * (0.55 * clamp(nl, 0.0, 1.0) + 0.45 * clamp(0.5 - 0.5 * nl, 0.0, 1.0) + 0.18);      // мутный лёд светится и с теневой стороны
	SPECULAR_LIGHT += sun * min(D * Fr * 0.25 / max(clamp(nl, 0.0, 1.0) * 0.5 + 0.5, 0.1), 30.0) * smoothstep(0.0, 0.05, nl);
	float cs = clamp(dot(ice_out, LIGHT), 0.0, 1.0); SPECULAR_LIGHT += sun * (min(pow(cs, 420.0) * 26.0, 14.0) * (1.0 - ice_k.x) + pow(cs, 9.0) * 0.16 * ice_k.x + pow(cs, 26.0) * 0.10);      // солнце сквозь лёд
}
