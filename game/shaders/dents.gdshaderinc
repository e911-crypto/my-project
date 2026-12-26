#ifndef DENTS_INC
#define DENTS_INC
// Вмятины от ударов. dent_map: строка — одна деталь одной машины, до 24 вмятин по две точки: (место в осях детали, радиус) и (куда вдавлено, глубина).
// Считает и пишет scripts/sim/dents.gd; dent_row — номер строки (0 — целая деталь).
global uniform sampler2D dent_map : filter_nearest, repeat_disable;
instance uniform float dent_row : instance_index(12) = 0.0;
// Смещение точки p, м в осях детали; scuff 0…1 — где краску содрало
vec3 dn_off(vec3 p, int row, out float scuff) {
	vec3 o = vec3(0.0); scuff = 0.0;
	for (int i = 0; i < 24; i++) {
		vec4 a = texelFetch(dent_map, ivec2(i * 2, row), 0); if (a.w <= 0.0) break;
		vec3 d = p - a.xyz; float q = dot(d, d) / (a.w * a.w); if (q > 3.6) continue;
		vec4 b = texelFetch(dent_map, ivec2(i * 2 + 1, row), 0); vec2 u = (d.xy * vec2(1.0, 0.83) + d.z * vec2(0.71, -0.62)) / a.w; float s = float(i) * 5.7;
		// лист мнётся не чашкой: складки идут лучами от места удара, край рваный, по кромке — валик
		float n = rf_n(u * 1.9 + s), an = atan(u.y, u.x), fold = abs(fract(an * 0.80 + n * 0.9 + s) - 0.5) * 2.0, r = sqrt(q) * (0.78 + 0.34 * n + 0.22 * fold * smoothstep(0.1, 0.7, q));
		float k = exp(-r * r * 2.5) * (0.90 + 0.22 * (rf_n(u * 6.0 + s) - 0.5)) - 0.09 * exp(-pow((r - 1.18) / 0.20, 2.0));
		o += b.xyz * (b.w * k); float sc = smoothstep(0.62, 0.12, r + (rf_n(u * vec2(4.0, 23.0) + s) - 0.5) * 0.7) * smoothstep(0.003, 0.020, b.w); scuff = max(scuff, sc);
	}
	return o;
}
// Нормаль помятой поверхности; n — исходная нормаль детали, p — точка до вмятин
vec3 dn_normal(vec3 p, vec3 n, int row, out float scuff) {
	vec3 t = normalize(cross(n, abs(n.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0))), b = cross(n, t); float e = 0.006, z; vec3 o = dn_off(p, row, scuff);
	vec3 a1 = t * e + dn_off(p + t * e, row, z) - o, a2 = b * e + dn_off(p + b * e, row, z) - o; vec3 m = normalize(cross(a1, a2)); return dot(m, n) < 0.0 ? -m : m;
}
#endif
