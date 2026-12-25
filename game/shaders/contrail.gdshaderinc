#ifndef CONTRAIL_INC
#define CONTRAIL_INC
// Самолёты на эшелоне и их инверсионные следы. Числа задаёт SkyTraffic (scripts/world/sky_traffic.gd). Подключать после atmosphere.gdshaderinc.
// След считается в воздухе на высоте полёта: луч глаза пересекает этот слой (с кривизной Земли), место на следе = сколько секунд назад здесь прошёл самолёт.
const int TR_MAX = 6;
uniform int tr_n = 0;
uniform vec4 tr_p[6];      // самолёт: x, z, высота, путь в воздухе с появления, м
uniform vec4 tr_d[6];      // куда смотрит нос (x, z), воздушная скорость м/с, жизнь следа с (0 — следа нет)
uniform vec4 tr_s[6];      // размах м, длина м, двигателей, случайное число 0…1
uniform float tr_time = 0.0;
uniform sampler3D tr_noise : filter_linear, repeat_enable;

float tr_dist(float dy, float H) { float b = AT_RE * max(dy, 0.0); return 2.0 * AT_RE * H / (b + sqrt(b * b + 2.0 * AT_RE * H)); }      // без потери знаков на десятках километров
float tr_g(float x, float w) { x /= w; return exp(-0.5 * x * x); }

// непрозрачность следа i в точке слоя q; fw — ширина точки экрана поперёк следа, м
float tr_trail(int i, float s, float c, float fw) {
	vec4 D = tr_d[i], S = tr_s[i]; float age = s / D.z; if (D.w <= 0.0 || s < 0.0 || age > D.w * 1.3) return 0.0;
	float w = 2.2 + 0.55 * pow(age, 0.95); if (abs(c) > 4.5 * w + S.x) return 0.0;                      // полуширина: минута — 30 м, 5 минут — 125 м, 15 минут — 350 м
	float u = tr_p[i].w - s, sd = S.w * 7.0;                                                          // место в воздухе: рисунок не едет за самолётом
	float n0 = textureLod(tr_noise, vec3(u / 5200.0, sd, 0.3), 0.0).r - 0.5, n1 = textureLod(tr_noise, vec3(u / 1500.0, sd, 0.6 + c / 2600.0), 0.0).r - 0.5;
	float n2 = textureLod(tr_noise, vec3(u / 520.0, c / 520.0, sd), 0.0).r - 0.5, n3 = textureLod(tr_noise, vec3(u / 170.0, c / 170.0, sd + 0.4), 0.0).r - 0.5;
	float old = smoothstep(20.0, 240.0, age);
	c += w * (n0 * 2.4 + n1 * 2.0 * smoothstep(15.0, 120.0, age) + n2 * 1.7 * old + n3 * 0.9 * smoothstep(8.0, 60.0, age));      // турбулентность гнёт и рвёт полосу тем сильнее, чем она старше
	float a0 = S.x * 0.16, vx = S.x * 0.39, k = smoothstep(0.8, 14.0, age), we = max(w * mix(0.62, 1.0, old), fw * 0.6), e = 0.0;      // струи двигателей втягиваются в два вихря от концов крыла
	float o1 = mix(a0, vx, k); e = tr_g(c - o1, we) + tr_g(c + o1, we);
	if (S.z > 3.0) { float o2 = mix(S.x * 0.31, vx, k); e += (tr_g(c - o2, we) + tr_g(c + o2, we)) * (1.0 - 0.6 * k); }
	e *= w * mix(0.62, 1.0, old) / we;
	float bead = 1.0 + 2.6 * (textureLod(tr_noise, vec3(u / (S.x * 13.0), sd, 0.9), 0.0).r - 0.5) * smoothstep(25.0, 80.0, age) * (1.0 - smoothstep(180.0, 420.0, age));      // вихри смыкаются в звенья: след распадается на клубки
	float tau = 2.6 * exp(-age / 22.0) + 1.0 / sqrt(1.0 + age / 45.0);
	float life = 1.0 - smoothstep(0.30, 1.0, age / D.w + n0 * 0.55 + n1 * 0.45 + n2 * 0.25);      // тает неровно: сначала просветы, потом обрывки
	float start = smoothstep(S.y * 0.5 + 15.0, S.y * 0.5 + 75.0, s);                                                   // пар замерзает не сразу: за двигателями чистый промежуток
	return 1.0 - exp(-max(tau * e * bead * (1.0 + 1.5 * n2 * old + 1.1 * n3 * old), 0.0) * life * start);
}

float tr_box(vec2 p, float x0, float x1, float z1, float px) { return clamp(0.5 + min(min(p.x - x0, x1 - p.x), z1 - p.y) / px, 0.0, 1.0); }

// сам самолёт: фюзеляж — капсула, крыло и стабилизатор — в плане; огни. A — вектор от глаза, pa — угол точки экрана
vec4 tr_plane(int i, vec3 d, vec3 A, float pa, vec3 sun, vec3 s, vec3 up, vec3 dn, float dark, out vec3 lamp) {
	lamp = vec3(0.0); vec4 D = tr_d[i], S = tr_s[i]; float R = length(A), px = R * pa; if (dot(d, A) < R * cos(min((S.y + 6.0 * px) / R, 0.5))) return vec4(0.0);
	vec3 f = vec3(D.x, 0.0, D.y), r = vec3(-D.y, 0.0, D.x); float L = S.y, B = S.x * 0.5; vec3 col = vec3(0.0); float a = 0.0;
	vec3 h = d * (A.y / max(d.y, 0.01)) - A; vec2 p = vec2(dot(h, f), abs(dot(h, r))); float pw = px / max(sqrt(d.y), 0.3);
	float k = clamp(p.y / B, 0.0, 1.0), le = L * 0.13 - p.y * 0.52, ch = L * mix(0.185, 0.045, pow(k, 0.75));
	float wing = tr_box(p, le - ch, le, B, pw), kt = clamp(p.y / (B * 0.36), 0.0, 1.0), lt = -L * 0.40 - p.y * 0.58; wing = max(wing, tr_box(p, lt - L * mix(0.085, 0.035, kt), lt, B * 0.36, pw));
	float en = tr_box(vec2(p.x, abs(p.y - B * 0.33)), le - L * 0.01, le + L * 0.075, L * 0.024, pw); if (S.z > 3.0) en = max(en, tr_box(vec2(p.x, abs(p.y - B * 0.64)), le - L * 0.01, le + L * 0.075, L * 0.024, pw));
	a = max(wing, en); col = (dn * 0.95 + up * 0.10) * 0.72 + sun * max(-s.y, 0.0) * 0.5;
	float ab = dot(d, f), t = clamp((dot(A, d) * ab - dot(A, f)) / max(1.0 - ab * ab, 0.02), -L * 0.47, L * 0.47); vec3 C = A + f * t, e = d * dot(C, d) - C; float rr = L * 0.052 * (1.0 - 0.75 * smoothstep(0.30, 0.47, -t / L)), q = length(e);      // ближайшая к лучу точка оси
	float fu = clamp(0.5 + (rr - q) / px, 0.0, 1.0);
	if (fu > 0.0) { vec3 n = normalize(e / rr - d * sqrt(max(1.0 - q * q / (rr * rr), 0.02))); vec3 c = mix(dn, up, n.y * 0.5 + 0.5) * 0.8 + sun * (max(dot(n, s), 0.0) * 0.78 + 3.0 * pow(max(dot(reflect(d, n), s), 0.0), 90.0)); col = mix(col, c, fu); a = max(a, fu); }
	if (dark > 0.0) {                                                                                      // ночь: белые вспышки на концах крыла, красный маяк, зелёный и красный бортовые
		float T = fract((tr_time + S.w * 9.0) / 1.15), T2 = fract((tr_time + S.w * 5.0) / 1.32), st = step(T, 0.035) + step(abs(T - 0.13), 0.018), be = exp(-T2 * T2 * 260.0); vec3 pt = f * (-L * 0.10);
		for (int j = 0; j < 4; j++) {
			vec3 o = j == 0 ? pt + r * B : j == 1 ? pt - r * B : j == 2 ? -vec3(0.0, 2.5, 0.0) : -f * L * 0.5; vec3 cl = j == 0 ? vec3(0.02, 0.30, 0.12) + st * vec3(5.0, 5.4, 6.0) : j == 1 ? vec3(0.42, 0.02, 0.01) + st * vec3(5.0, 5.4, 6.0) : j == 2 ? vec3(4.5, 0.25, 0.10) * be : vec3(0.32) + st * vec3(2.5);
			float g = length(cross(d, normalize(A + o))) / (pa * 0.95); lamp += cl * exp(-g * g) * dark;
		}
	}
	return vec4(col, a);
}
#endif
