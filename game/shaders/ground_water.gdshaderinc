// Мокрый грунт, грязь, лужи и лёд — по физике мокрых поверхностей (модель из докладов по рендерингу игр: пористый материал
// темнеет, впитывая воду, и становится глаже; на непористом остаётся плёнка; в понижениях — стоячая вода).
// Вода — диэлектрик с F₀ ≈ 0,02 (SPECULAR ≈ 0,25), шероховатость ≈ 0,02, поверхность горизонтальна (нормаль — вверх, не по
// рельефу дна); отражения неба, техники и зданий даёт экранное отражение (SSR) и зонды. Под мелкой водой видно тёмное дно.
// Под дождём — рябь от капель (кольца), в мороз лужи — лёд. Общие параметры задаёт погода (environment_ctrl.gd).
global uniform float ground_wet;      // сырость грунта: 0 — сухо … 1 — после дождя
global uniform float ground_rain;     // идёт дождь: 0..1 (рябь на лужах)
global uniform float ground_freeze;   // 0 — вода, 1 — лёд
global uniform float ground_pond;     // слой воды в колеях и мелких ямках, м
global uniform sampler2D water_map : filter_linear, repeat_disable;   // GroundState: окно 512 × 512 м, сетка 2 м
global uniform vec4 water_win;         // начало окна x, z; размер; 1 — есть данные
global uniform float anim_time;
global uniform sampler2D track_map : filter_linear, hint_default_black;   // следы техники: накатка 0..1 (мир −1000…1000 м)

float gw_tracks(vec3 w) { return texture(track_map, (w.xz + 1000.0) / 2000.0).r; }

float gw_hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

#include "res://shaders/rain_film.gdshaderinc"
// Рябь от капель: в каждой ячейке (≈ 0,35 м) — своё кольцо, расходится и гаснет; возвращает наклон поверхности (dx, dz)
vec2 gw_ripples(vec2 p, float t) {
	vec2 g = vec2(0.0);
	for (int layer = 0; layer < 2; layer++) {
		vec2 q = p / (0.35 + 0.17 * float(layer)) + float(layer) * 13.7;
		vec2 cell = floor(q);
		for (int i = -1; i <= 1; i++) {
			for (int j = -1; j <= 1; j++) {
				vec2 c = cell + vec2(float(i), float(j));
				float h = gw_hash(c);
				vec2 d = q - (c + vec2(h, fract(h * 17.31)));
				float ph = fract(t * (0.8 + 0.4 * h) + h * 7.0);           // фаза капли: 0 — удар, 1 — кольцо погасло
				float r = length(d);
				float rr = ph * 0.9;                                          // радиус фронта кольца
				float w = exp(-pow((r - rr) * 14.0, 2.0)) * (1.0 - ph) * (1.0 - ph);
				g += d / max(r, 1e-3) * w * cos((r - rr) * 40.0);
			}
		}
	}
	return g * 0.35;
}

// Зеркало воды: x — высота, м (−1000 — воды нет), y — местная сырость (полив, вода с колёс)
vec2 gw_water(vec2 p) {
	if (water_win.w < 0.5) return vec2(-1000.0, 0.0);
	vec2 u = (p - water_win.xy) / water_win.z; if (min(u.x, u.y) < 0.004 || max(u.x, u.y) > 0.996) return vec2(-1000.0, 0.0);
	return textureLod(water_map, u, 0.0).rg;
}
// Ветровая рябь: уклоны поверхности
vec2 gw_wind(vec2 p, float t) {
	return (vec2(0.94, 0.34) * sin(dot(p, vec2(7.1, 2.6)) - t * 5.2) + vec2(0.80, 0.60) * sin(dot(p, vec2(9.7, 7.3)) - t * 6.4 + 1.3)
		+ vec2(0.99, -0.14) * sin(dot(p, vec2(15.8, -2.2)) - t * 7.9 + 4.1) + vec2(0.5, 0.86) * sin(dot(p, vec2(4.4, 7.6)) - t * 4.1 + 2.2)) * 0.010;
}

// Преломление: луч входит в воду и на дне оказывается не там, где видел бы глаз без воды. Возвращает сдвиг точки дна x, z; caust — световая сетка волн на дне
vec2 gw_refract(vec3 w, vec3 v, out float caust) {
	caust = 0.0; vec2 gq = gw_water(w.xz); float wy = gq.x, dw = wy - w.y; if (gq.y > 1.3 || dw < 0.004 || ground_freeze > 0.5) return vec2(0.0);
	vec2 s = w.xz + v.xz * dw / max(v.y, 0.06), r = gw_ripples(s, anim_time) * ground_rain + gw_wind(s, anim_time) * smoothstep(0.02, 0.25, dw); vec3 t = refract(-v, normalize(vec3(-r.x, 1.0, -r.y)), 0.7502);
	float a = sin(dot(w.xz, vec2(8.1, 5.3)) + anim_time * 1.9 + sin(dot(w.xz, vec2(-4.7, 9.2)) - anim_time * 1.3) * 1.4), b = sin(dot(w.xz, vec2(-7.4, 6.8)) - anim_time * 1.6 + sin(dot(w.xz, vec2(9.6, 3.1)) + anim_time * 1.1) * 1.4);
	caust = (pow(1.0 - 0.5 * abs(a + b), 4.0) - 0.22) * smoothstep(0.02, 0.12, dw) * exp(-dw * 5.0) * (1.0 - ground_rain); return s + t.xz / max(-t.y, 0.25) * dw - w.xz;
}

// alb, rough, spec, nm_k (сила карты нормалей), n_view (нормаль, вид) — изменяются.
// por — пористость поверхности (рыхлый грунт ≈ 0,8, укатанный накат ≈ 0,4); hollow — «понижение» (колея, впадина) 0..1;
// w — точка мира, w.y — высота земли вместе с колеёй и мелким рельефом; slope — 1 − n.y (вода стоит только на почти ровном); mud_k — доля грязи (колеи, рабочие площадки)
void ground_water(inout vec3 alb, inout float rough, inout float spec, inout float nm_k, inout vec3 n_view, vec3 w, float por,
		float hollow, float slope, float mud_k, mat4 view) {
	vec2 gw = gw_water(w.xz); float wet = clamp(ground_wet + gw.y, 0.0, 1.0);
	if (rain_mm < 0.05 && wet > 0.01 && wet < 0.99) { float pt = rf_n(w.xz * 0.55) * 0.5 + rf_n(w.xz * 2.7) * 0.3 + rf_n(w.xz * 11.0) * 0.2; wet = clamp(wet + (hollow * 0.45 + (pt - 0.5) * 1.5 - 0.10) * wet * (1.0 - wet) * 2.4, 0.0, 1.0); }      // сохнет пятнами: бугры светлеют первыми, в низинах и колеях сыро дольше всего
	if (wet <= 0.001 && gw.x < w.y - 0.05) return;
	float frz = clamp(ground_freeze, 0.0, 1.0);
	float flt = 1.0 - smoothstep(0.015, 0.06, slope);
	// 1) сырость: пористый материал впитывает воду — темнеет (меньше рассеяния) и насыщается; поверхность глаже
	float damp = wet * (1.0 - frz * 0.7);
	alb *= mix(1.0, 0.5, damp * por);
	alb = mix(alb, alb * alb / max(dot(alb, vec3(0.333)), 0.02) * 0.9, damp * por * 0.35);
	rough = mix(rough, rough * 0.55 + 0.12, damp * (0.6 + 0.4 * (1.0 - por)));
	// 2) грязь: в колеях и на рабочих площадках — вязкий бурый грунт, полуглянцевый
	float mud = clamp(mud_k * smoothstep(0.15, 0.7, wet), 0.0, 1.0) * (1.0 - frz * 0.6);
	vec3 mud_c = vec3(0.13, 0.1, 0.075) * (0.85 + 0.3 * gw_hash(floor(w.xz * 3.0)));
	alb = mix(alb, mud_c, mud * 0.75);
	rough = mix(rough, mix(0.28, 0.44, smoothstep(0.02, 0.2, length(fwidth(w.xz)))), mud * 0.8);
	nm_k *= 1.0 - mud * 0.5;
	// 2а) идёт дождь: на поверхности плёнка, она стекает по уклону и рябит от капель; чем меньше впитывает, тем она сплошнее
	if (rain_mm > 0.02 && frz < 0.5) {
		vec3 nw = normalize((vec4(n_view, 0.0) * view).xyz); float px = length(fwidth(w.xz)), nr = 1.0 - smoothstep(0.010, 0.045, px); vec3 fl = rf_flow(w.xz, nw.xz / max(nw.y, 0.25), 14.0, anim_time, px);
		float film = clamp(0.35 + rain_mm / 6.0, 0.0, 1.0) * smoothstep(0.35, 0.8, wet) * (1.0 - 0.72 * por) * smoothstep(0.30, 0.62, rf_n(w.xz * 0.9) * 0.45 + rf_n(w.xz * 4.3) * 0.25 + clamp(fl.z / 0.0012, 0.0, 1.0) * 0.45);
		vec2 rr = gw_ripples(w.xz * 1.8 + 3.0, anim_time) * clamp(rain_mm / 5.0, 0.2, 1.0) * 0.55 * nr + (vec2(rf_n(w.xz * 8.7 + anim_time * 1.7), rf_n(w.xz * 9.1 - anim_time * 1.9)) - 0.5) * 0.09 * (1.0 - nr) + fl.xy; rough = mix(rough, mix(0.085, mix(0.11, 0.46, smoothstep(0.50, 0.85, por)), smoothstep(0.012, 0.16, px)), film * 0.92);      // издали мелкие неровности мокрого грунта сливаются в матовый блеск, а не в зеркало
		 spec = mix(spec, 0.27, film); nm_k *= 1.0 - film * 0.7; alb *= 1.0 - 0.15 * film;
		n_view = normalize(n_view + (view * vec4(-rr.x, 0.0, -rr.y, 0.0)).xyz * film);
		// ручейки: дождевая вода собирается в струи и бежит по уклону — по дороге, откосу, валу; несёт муть
		vec4 st = rf_streams(w.xz, nw.xz / max(nw.y, 0.2), anim_time, px) * smoothstep(0.30, 0.65, wet);
		if (st.z > 0.01) { alb = mix(alb, mix(alb * 0.55, vec3(0.150, 0.118, 0.084), 0.35 + 0.35 * por), st.z * 0.80); alb = mix(alb, vec3(0.34, 0.30, 0.25), st.w * 0.30); rough = mix(rough, 0.085, st.z * 0.92); spec = mix(spec, 0.30, st.z); nm_k *= 1.0 - 0.85 * st.z; n_view = normalize(n_view + (view * vec4(-st.x, 0.0, -st.y, 0.0)).xyz); }
	}
	// 3) вода: зеркало чаши рельефа (уровень считает GroundState) против настоящей высоты земли в этой точке — кромка там, где они пересеклись;
	//    в колеях и мелких ямках — слой ground_pond
	float micro = hollow * 0.055 - 0.055 + min(ground_pond, 0.055);
	float dw = max((gw.x - w.y) * (1.0 - smoothstep(0.10, 0.30, slope)), micro * flt - (1.0 - flt));
	if (gw.y > 1.3 && gw.x > w.y - 0.05) { alb *= 0.62; return; }      // зумпф, пруд: здесь дно под настоящей поверхностью (pool_water.gdshader)
	float depth = smoothstep(0.0, 0.010, dw), rim = smoothstep(-0.05, 0.0, dw) * (1.0 - depth) * smoothstep(0.12, 0.45, wet + step(w.y - 0.05, gw.x));      // мокрая кромка есть только там, где есть вода
	alb = mix(alb, alb * 0.55, rim);
	rough = mix(rough, 0.15, rim);
	if (depth > 0.0) {
		vec3 up_v = normalize((view * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
		if (frz < 0.5) {
			// вода: дно темнеет с глубиной (поглощение), сама вода почти чёрная — видно отражение
			alb = mix(alb, mix(vec3(0.080, 0.066, 0.048), alb * 0.35, exp(-max(dw, 0.0) * 14.0)), depth);      // взвесь: мелко — видно дно, глубже — мутная бурая вода
			rough = mix(rough, 0.05, depth);
			spec = mix(spec, 0.25, depth);
			vec2 rp = (gw_ripples(w.xz, anim_time) + gw_ripples(w.xz * 3.3 + 7.0, anim_time * 1.35) * smoothstep(5.0, 25.0, rain_mm) * 0.8) * ground_rain + gw_wind(w.xz, anim_time) * smoothstep(0.02, 0.25, dw);
			vec3 n_w = normalize(vec3(-rp.x, 1.0, -rp.y));
			n_view = normalize(mix(n_view, normalize((view * vec4(n_w, 0.0)).xyz), depth));
		} else {
			// лёд: светлее воды (пузырьки, иней), гладкий, без ряби
			alb = mix(alb, vec3(0.32, 0.36, 0.4) + alb * 0.25, depth);
			rough = mix(rough, 0.12, depth);
			spec = mix(spec, 0.35, depth);
			n_view = normalize(mix(n_view, up_v, depth));
		}
		nm_k *= 1.0 - depth;
	}
}
