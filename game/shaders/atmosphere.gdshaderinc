#ifndef ATMOSPHERE_INC
#define ATMOSPHERE_INC
// Рассеяние света в атмосфере: Рэлей (воздух), Ми (пыль и дымка), озон. Путь света — приближение Чепмена (Schüler, GPU Pro 3).
// Единица яркости движка: белый лист под освещённостью 31 250 лк. Солнце за атмосферой — 128 000 лк = 4,1.
const vec3 AT_BR = vec3(5.8e-6, 13.5e-6, 33.1e-6);
const vec3 AT_BO = vec3(0.65e-6, 1.88e-6, 0.085e-6);
const float AT_RE = 6.371e6, AT_HR = 8000.0, AT_HM = 1200.0;
float at_chap(float X, float h, float cz) {
	float c = sqrt(X + h);
	if (cz >= 0.0) return c / (c * cz + 1.0) * exp(-h);
	float x0 = sqrt(max(1.0 - cz * cz, 0.0)) * (X + h);
	return max(2.0 * sqrt(x0) * exp(min(X - x0, 50.0)) - c / (1.0 - c * cz) * exp(-h), 0.0);
}
// пропускание от точки на высоте alt до Солнца под углом cz
vec3 at_trans(float alt, float cz, float haze) {
	float r = at_chap(AT_RE / AT_HR, alt / AT_HR, cz) * AT_HR, m = at_chap(AT_RE / AT_HM, alt / AT_HM, cz) * AT_HM;
	return exp(-(AT_BR + AT_BO) * r - vec3(haze * 1.1 * m));
}
vec3 at_rgb(vec3 v) { return vec3(v.x * 0.78 + v.y * 0.22, v.y, v.z * 0.94 + v.y * 0.06); }      // расчётные длины волн → цвета экрана (Atmosphere.rgb)
vec3 at_sky(vec3 d, vec3 s, float haze, float y0, int n) {
	d.y = max(d.y, 0.0); d = normalize(d); float R = AT_RE + y0, b = R * d.y, top = AT_RE + 60000.0;
	float L = -b + sqrt(max(b * b + top * top - R * R, 0.0)), mu = dot(d, s), g = 0.76;
	float pr = 0.0597 * (1.0 + mu * mu), pm = 0.1194 * (1.0 - g * g) * (1.0 + mu * mu) / ((2.0 + g * g) * pow(1.0 + g * g - 2.0 * g * mu, 1.5));
	vec3 sum = vec3(0.0), od = vec3(0.0); float t0 = 0.0;
	for (int i = 0; i < n; i++) {
		float k = (float(i) + 1.0) / float(n), t1 = L * k * k, t = 0.5 * (t0 + t1), ds = t1 - t0; t0 = t1;
		vec3 p = vec3(0.0, R, 0.0) + d * t; float r = length(p), h = r - AT_RE, cz = dot(p, s) / r;
		float rr = exp(-h / AT_HR), rm = exp(-h / AT_HM) * haze; vec3 e = (AT_BR * rr + AT_BO * rr + vec3(rm * 1.1)) * ds;
		vec3 Tv = exp(-od - e * 0.5); od += e;
		vec3 ts = at_trans(h, cz, haze), ms = at_trans(h + 4000.0, cz * 0.88 + 0.10, haze) * exp(min(cz - 0.07, 0.0) * 30.0);
		sum += Tv * ((AT_BR * rr * pr + vec3(rm * pm)) * ts + (AT_BR * rr + vec3(rm)) * ms * 0.052) * ds;
	}
	return sum * 3.14159 * 4.1;
}
#endif
