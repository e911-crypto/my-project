shader_type sky;
// Небо степи: рассеяние света в атмосфере (четверть разрешения), объёмные кучевые облака (половина), перистые, сплошная пелена, Солнце, Луна, звёзды.
// Числа задаёт EnvironmentCtrl: погода — WeatherFront, узор облаков — CloudField, ночь — NightLight.
render_mode use_debanding, use_half_res_pass, use_quarter_res_pass;
#include "res://shaders/atmosphere.gdshaderinc"

uniform vec3 sun_true = vec3(0.3, 0.7, 0.2);       // направление на Солнце, в том числе под горизонтом
uniform float haze = 1.2e-5;                       // рассеяние дымки и пыли у земли, 1/м
uniform float gain = 1.0;                          // привыкание глаза (NightLight.pre)
uniform float scot = 0.0;                          // ночное зрение 0…1: темнее, без цвета, сине-серый тон (палочки)
vec3 rods(vec3 c) { return mix(c, dot(c, vec3(0.06, 0.55, 0.39)) * vec3(0.70, 0.94, 1.30) * 0.34, scot); }
uniform vec3 night = vec3(0.0);                    // свечение ночного неба
uniform vec3 moon_dir = vec3(0.0, -1.0, 0.0);
uniform float moon_k = 0.0;                        // свет Луны против солнечного
uniform sampler2D cl_map : filter_linear, repeat_enable;       // r — узор кучевых (доля неба), g — перистые
uniform sampler3D cl_vol : filter_linear, repeat_enable;       // клубы
uniform vec2 cl_off = vec2(0.0);                   // снос облаков ветром, м
uniform vec4 cl_evo = vec4(0.0);                   // жизнь облаков: сдвиг второго узора, м; подъём клубов, м; наклон вершин по ветру x, z, м
uniform float cl_cov = 0.25;                       // доля неба под кучевыми
uniform float cl_base = 1500.0;                    // нижняя граница, м
uniform float cl_thick = 900.0;
uniform float cl_st = 0.0;                         // сплошная пелена 0…1
uniform float cl_ci = 0.3;                         // перистые
uniform vec3 st_col = vec3(0.4);                   // яркость пелены в зените
uniform vec3 amb_up = vec3(0.3);                   // свет неба на облако сверху
uniform vec3 amb_dn = vec3(0.2);                   // свет от земли снизу
uniform float fogk = 0.0;                          // туман и метель: неба не видно
uniform vec3 fog_col = vec3(0.6);
uniform vec4 flash = vec4(0.0, 1.0, 0.0, 0.0);     // молния: направление, яркость
const float CL_TILE = 20000.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float cl_shape(vec3 p, out float h) {
	h = (p.y - cl_base) / cl_thick; if (h <= 0.0 || h >= 1.0) return 0.0;
	vec2 b = p.xz + cl_off - cl_evo.zw * h; float w = textureLod(cl_map, b / CL_TILE, 0.0).r + (textureLod(cl_map, (b + cl_evo.x * vec2(0.8, 0.6)) * 1.37 / CL_TILE, 0.0).r - 0.5) * 0.20;      // второй узор ползёт сквозь первый: одни облака растут, другие тают
	float c = clamp((w - 1.0 + cl_cov) / 0.30, 0.0, 1.0); if (c <= 0.0) return 0.0;
	float top = mix(0.10, 1.0, c);                                    // середина облака выше краёв, основание ровное
	return pow(c, 0.6) * smoothstep(0.0, 0.05, h) * (1.0 - smoothstep(top * 0.25, top, h));
}
float cl_dens(vec3 p, bool fine, out float h) {
	vec3 q = p + vec3(cl_off.x, -cl_evo.y, cl_off.y); h = (p.y - cl_base) / cl_thick;
	float n1 = textureLod(cl_vol, q / 1900.0, 0.0).r, n2 = textureLod(cl_vol, (q - vec3(0.0, cl_evo.y, 0.0)) / 620.0 + vec3(0.2, 0.55, 0.7), 0.0).r;       // клубы 300 и 100 м: сдвигают край и выедают его
	vec3 r = p; r.xz += (vec2(n1, n2) - 0.5) * vec2(520.0, 520.0) * clamp(h, 0.0, 1.0); float d = cl_shape(r, h); if (d <= 0.01) return 0.0;
	float e = 1.0 - (n1 * 0.62 + n2 * 0.38); e = clamp(e * 1.55 - 0.12, 0.0, 1.0) * mix(0.55, 0.95, smoothstep(0.0, 0.25, h)); d = clamp((d - e) / max(1.0 - e, 0.05), 0.0, 1.0);
	if (fine && d > 0.0 && d < 0.8) { float f = (1.0 - textureLod(cl_vol, q / 175.0 + 0.37, 0.0).r) * 0.55 * (1.0 - d); d = clamp((d - f) / (1.0 - f), 0.0, 1.0); }
	return smoothstep(0.0, 0.35, d);
}
float cl_hg(float mu, float g) { return 0.0796 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5); }
const float CL_SIG = 0.040;

vec4 cl_march(vec3 d, float y0, vec3 s, vec3 lit, float jit, int n) {
	if (d.y < 0.012 || cl_cov < 0.01) return vec4(0.0);
	float b = AT_RE * d.y, t0 = -b + sqrt(b * b + 2.0 * AT_RE * max(cl_base - y0, 10.0)), t1 = -b + sqrt(b * b + 2.0 * AT_RE * (cl_base + cl_thick - y0)); if (t0 > 70000.0) return vec4(0.0);
	if (n > 12) n = clamp(int((t1 - t0) / 70.0), 28, 96);      // шаг не крупнее клубов облака: иначе край рассыпается на клетки
	float dt = (t1 - t0) / float(n), t = t0 + dt * jit, T = 1.0, mu = dot(d, s); vec3 L = vec3(0.0);
	float ph0 = mix(cl_hg(mu, 0.80), cl_hg(mu, -0.18), 0.32), ph1 = mix(cl_hg(mu, 0.40), cl_hg(mu, -0.09), 0.32), ph2 = 0.0796;
	for (int i = 0; i < n; i++) {
		vec3 p = d * t; p.y = y0 + d.y * t + t * t / (2.0 * AT_RE); float h, x = 0.0; if (textureLod(cl_map, (p.xz + cl_off) / CL_TILE, 0.0).r > 0.82 - cl_cov) x = cl_dens(p, t < 26000.0, h);      // заведомо чистое небо проходим быстро
		if (x > 0.0) {
			float od = 0.0, st = 45.0, l = 0.0, hh;                                   // путь света сквозь облако к Солнцу
			for (int j = 0; j < 5; j++) { l += st; od += (j < 2 ? cl_dens(p + s * l, false, hh) : cl_shape(p + s * l, hh) * 0.55) * st; st *= 1.75; }
			od *= CL_SIG; vec3 sun = lit * 3.14159 * (exp(-od) * ph0 + 0.75 * exp(-od * 0.30) * ph1 + 0.75 * exp(-od * 0.075) * ph2) * 2.1;
			vec3 amb = mix(amb_dn, amb_up, 0.25 + 0.75 * h) * (0.45 + 0.55 * h);
			float a = 1.0 - exp(-x * CL_SIG * dt); L += T * a * (sun * (0.35 + 0.65 * smoothstep(0.0, 0.25, x + h * 0.5)) + amb); T *= 1.0 - a; if (T < 0.01) break;
		}
		t += dt;
	}
	float fade = smoothstep(70000.0, 25000.0, t0); return vec4(L, (1.0 - T) * fade);
}

void sky() {
	vec3 d = normalize(EYEDIR); float y0 = max(POSITION.y, 0.0) + 300.0; vec3 s = sun_true;
	if (AT_QUARTER_RES_PASS) {
		vec3 a = at_sky(d, s, haze, y0, AT_CUBEMAP_PASS ? 10 : 16); if (moon_k > 0.0) a += at_sky(d, moon_dir, haze, y0, 8) * moon_k;
		COLOR = a * gain; ALPHA = 1.0;
	} else if (AT_HALF_RES_PASS) {
		bool m = moon_k > 0.0 && s.y < -0.10; vec3 l = m ? moon_dir : s;                 // ночью облака освещает Луна
		vec3 lit = at_trans(y0 + cl_base, l.y, haze) * 4.1 * gain * (m ? moon_k : 1.0);
		float jit = AT_CUBEMAP_PASS ? 0.5 : 0.15 + 0.7 * fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715))));
		vec4 c = cl_march(d, max(POSITION.y, 0.0), l, lit, jit, AT_CUBEMAP_PASS ? 12 : 40); COLOR = c.a > 0.0 ? rods(c.rgb / max(1.0 - (1.0 - c.a), 0.001)) * mix(1.0, 0.8, scot) : vec3(0.0); ALPHA = c.a;
	} else {
		vec3 col = QUARTER_RES_COLOR.rgb; float el = d.y, sd = dot(d, s); vec3 low = rods(col), night_c = night * (0.6 + 0.4 * exp(-max(el, 0.0) * 4.0)); col = rods(col + night_c); float mo = clamp(moon_k / 1.5e-6, 0.0, 1.0);
		vec3 Ts = at_trans(y0, max(s.y, -0.02), haze) * 4.1 * gain * smoothstep(-0.02, 0.0, s.y); float vis = 1.0;
		vec4 cu = HALF_RES_COLOR; float hide = 1.0 - cu.a;
		if (el > 0.01) {                                                                 // перистые, 9 км: волокна по ветру
			float t = 9000.0 / (el + 0.035); vec2 q = d.xz * t + cl_off * 1.6; vec2 u = vec2(dot(q, vec2(0.94, 0.34)), dot(q, vec2(-0.34, 0.94)));
			// без изгиба: волокна прямые, короткие и тонкие, лежат отдельными пятнами; небо между ними чистое
			float f = textureLod(cl_map, u * vec2(0.30, 1.0) / 5200.0 + 0.13, 0.0).g * 0.45 + textureLod(cl_map, u * vec2(0.26, 1.0) / 2100.0 + 0.57, 0.0).g * 0.33 + textureLod(cl_map, u * vec2(0.22, 1.0) / 900.0 + 0.29, 0.0).g * 0.22;
			float big = textureLod(cl_map, u / 52000.0 + 0.31, 0.0).g * 0.6 + textureLod(cl_map, u / 17000.0 + 0.77, 0.0).g * 0.4, ci = smoothstep(0.50, 0.80, big + (cl_ci - 0.5) * 0.5) * smoothstep(0.30, 0.85, f) * 0.30 * smoothstep(0.03, 0.25, el);
			vec3 cc = rods(Ts * (0.30 + 0.9 * pow(max(sd, 0.0), 6.0)) + amb_up * 0.7); col = mix(col, cc, ci); vis *= 1.0 - ci * 0.6;
		}
		if (!AT_CUBEMAP_PASS && gain > 30.0 && el > 0.0) {                                 // звёзды: точки разной яркости
			vec3 a = abs(d); vec2 q = a.y > a.x && a.y > a.z ? d.xz / a.y : a.x > a.z ? d.zy / a.x + 3.0 : d.xy / a.z + 6.0; q *= 210.0; vec2 c = floor(q); float r = hash(c);
			vec2 o = vec2(hash(c + 7.1), hash(c + 3.7)) * 0.7 + 0.15; float m = pow(hash(c + 9.3), 9.0);
			col += step(mix(0.66, 0.90, mo), r) * (0.05 + 1.6 * m) * mix(1.0, 0.5, mo) * smoothstep(0.16, 0.05, length(fract(q) - o)) * mix(vec3(1.0, 0.86, 0.72), vec3(0.78, 0.88, 1.0), hash(c + 1.9)) * smoothstep(30.0, 3000.0, gain) * vis * smoothstep(0.0, 0.25, el);
		}
		if (moon_dir.y > -0.02 && !AT_CUBEMAP_PASS) {                                      // Луна: терминатор — от настоящего Солнца
			float mr = 0.00454; vec3 mx = normalize(cross(vec3(0.0, 1.0, 0.0), moon_dir)), my = cross(moon_dir, mx); vec2 q = vec2(dot(d, mx), dot(d, my)) / mr; float r2 = dot(q, q);
			if (dot(d, moon_dir) > 0.9999 && r2 < 1.0) {
				vec3 nm = mx * q.x + my * q.y - moon_dir * sqrt(1.0 - r2); float li = smoothstep(-0.02, 0.10, dot(nm, sun_true)), sea = mix(0.62, 1.0, smoothstep(0.35, 0.62, textureLod(cl_vol, vec3(q * 0.22 + 0.4, 0.3), 0.0).r));
				col += vec3(1.0, 0.97, 0.90) * at_trans(y0, max(moon_dir.y, 0.0), haze) * sea * li * smoothstep(1.0, 0.94, r2) * mix(0.35, 1.8, smoothstep(1.0, 100.0, gain)) * vis;
			}
		}
		float disk = smoothstep(0.99998918 - 1.2e-6, 0.99998918 + 1.2e-6, sd); col += Ts * disk * 14.0 * vis * hide;      // диск Солнца 0,53°
		float t = cl_base / max(el, 0.02), ap = 1.0 - exp(-t * (haze * 0.9 + 6.0e-6)); vec3 cc = mix(cu.rgb, low, ap);      // дымка между глазом и облаком
		col = mix(col, cc, cu.a * smoothstep(0.012, 0.05, el));
		if (cl_st > 0.0) {                                                                 // сплошная пелена: к зениту втрое ярче, чем у горизонта (МКО)
			vec2 q = d.xz * (900.0 / (max(el, 0.0) + 0.05)) + cl_off; float n = textureLod(cl_map, q / 9000.0, 0.0).r * 0.6 + textureLod(cl_map, q / 3100.0 + 0.2, 0.0).r * 0.4;
			vec3 sc = st_col * (1.0 + 2.0 * max(el, 0.0)) / 3.0 * mix(0.78, 1.22, mix(0.5, n, smoothstep(0.0, 0.2, el))) + Ts * 0.02 * pow(max(sd, 0.0), 24.0);
			float a = cl_st >= 0.99 ? 1.0 : smoothstep(1.0 - cl_st, 1.45 - cl_st, n + 0.22); col = mix(col, rods(sc), a);
		}
		col += vec3(0.75, 0.82, 1.0) * flash.w * (0.10 + 1.2 * pow(max(dot(d, flash.xyz), 0.0), 9.0)) * mix(0.25, 1.0, max(cu.a, cl_st));
		COLOR = mix(col, rods(fog_col), clamp(fogk * mix(1.0, 0.75, max(el, 0.0)), 0.0, 1.0));
	}
}
