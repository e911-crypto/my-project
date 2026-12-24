#ifndef LAND_BLOCKS_INC
#define LAND_BLOCKS_INC
// Грани и обломки, которые не пропадают вдали: фотоскан на расстоянии усредняется в ровный тон, поэтому блоки скалы и камни россыпи достраиваются
// ячейками с плоскими гранями, своим тоном и трещиной или тенью между ними. Размер ячейки — не мельче нескольких точек экрана, два размера плавно сменяют друг друга.
// x — расстояние до границы ячейки (в долях), y, z, w — случайные числа ячейки; q — вектор от середины ячейки
vec4 lb_cell(vec2 p, out vec2 q) {
	vec2 i = floor(p), f = p - i, id = vec2(0.0); float d1 = 9.0, d2 = 9.0; q = vec2(0.0);
	for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) {
		vec2 o = vec2(float(a), float(b)), r = o + 0.08 + 0.84 * lf_hash2(i + o + 17.0) - f; float d = dot(r, r);
		if (d < d1) { d2 = d1; d1 = d; id = i + o; q = -r; } else d2 = min(d2, d);
	}
	vec2 h = lf_hash2(id + 71.0); return vec4(sqrt(d2) - sqrt(d1), h, lf_hash(id + 5.0));
}
// Скала: s — вдоль стены и вниз, м. tone — множитель цвета, tl — наклон грани (вдоль стены, вверх)
void lb_rock(vec2 s, float px, out float tone, out vec2 tl) {
	float mn = 0.55, L = max(log2(max(px * 5.5, mn) / mn), 0.0), l0 = floor(L), fr = L - l0, a = mn * exp2(l0), on = smoothstep(0.012, 0.05, px); vec2 q; tone = 1.0; tl = vec2(0.0);
	vec2 sw = s + vec2(lf_noise(s / 7.0), lf_noise(s / 7.0 + 9.0)) * 2.0;
	for (int i = 0; i < 3; i++) {
		float z = i == 0 ? a : (i == 1 ? a * 2.0 : 5.2), k = (i == 0 ? 1.0 - fr : (i == 1 ? fr : 0.75 * (1.0 - smoothstep(0.5, 1.4, px)))) * on; if (k < 0.02) continue;
		vec4 c = lb_cell(sw / (z * vec2(1.55, 1.0)) + float(i) * 13.0, q); float cr = 1.0 - smoothstep(0.02, 0.10 + 0.5 * px / z, c.x);
		tone *= mix(1.0, (0.76 + 0.50 * c.y) * (1.0 - 0.55 * cr), k); tl += ((c.zw - 0.5) * vec2(1.5, 1.7) + q * 0.35) * k * (1.0 - cr * 0.5);
	}
}
// Россыпь: камни поверх мелочи; dens — доля ячеек с камнем
void lb_rubble(vec2 p, float px, float dens, out float tone, out vec2 tl) {
	float mn = 0.32, L = max(log2(max(px * 4.5, mn) / mn), 0.0), l0 = floor(L), fr = L - l0, a = mn * exp2(l0), on = smoothstep(0.025, 0.07, px); vec2 q; tone = 1.0; tl = vec2(0.0); if (on < 0.01) return;
	for (int i = 0; i < 2; i++) {
		float z = i == 0 ? a : a * 2.0, k = (i == 0 ? 1.0 - fr : fr) * on * (1.0 - 0.65 * smoothstep(1.4, 5.0, z)); if (k < 0.02) continue;
		vec4 c = lb_cell(p / z + float(i) * 29.0, q); float r = 0.24 + 0.30 * c.z, d = length(q * vec2(1.0 + 0.5 * c.w, 1.0 + 0.5 * (1.0 - c.w))), st = step(c.y, dens) * (1.0 - smoothstep(r - 0.07, r, d)) * smoothstep(0.0, 0.06, c.x), sh = step(c.y, dens) * smoothstep(r + 0.16, r, d) * (1.0 - st);
		tone *= mix(1.0, st > 0.5 ? 0.88 + 0.46 * c.w : 1.0 - 0.42 * sh, k); tl += (q / max(r, 0.1) * 0.75 + (vec2(c.w, fract(c.w * 7.3)) - 0.5) * 0.9) * st * k;
	}
}
// Лепка формы: подошвы и ложбины темнее (туда попадает меньше неба), бровки и гребни светлее
float lb_cavity(vec2 p, float h0) {
	float a = lf_height(p + vec2(4.0, 1.5)) + lf_height(p + vec2(-1.5, 4.0)) + lf_height(p + vec2(-4.0, -1.5)) + lf_height(p + vec2(1.5, -4.0)), b = lf_height(p + vec2(9.0, -9.0)) + lf_height(p + vec2(9.0, 9.0)) + lf_height(p + vec2(-9.0, 9.0)) + lf_height(p + vec2(-9.0, -9.0));
	return clamp(1.0 - (a * 0.25 - h0) * 0.30 - (b * 0.25 - h0) * 0.055, 0.42, 1.22);
}
#endif
