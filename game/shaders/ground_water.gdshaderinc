// Мокрый грунт, грязь, лужи и лёд — по физике мокрых поверхностей (модель из докладов по рендерингу игр: пористый материал
// темнеет, впитывая воду, и становится глаже; на непористом остаётся плёнка; в понижениях — стоячая вода).
// Вода — диэлектрик с F₀ ≈ 0,02 (SPECULAR ≈ 0,25), шероховатость ≈ 0,02, поверхность горизонтальна (нормаль — вверх, не по
// рельефу дна); отражения неба, техники и зданий даёт экранное отражение (SSR) и зонды. Под мелкой водой видно тёмное дно.
// Под дождём — рябь от капель (кольца), в мороз лужи — лёд. Общие параметры задаёт погода (environment_ctrl.gd).
global uniform float ground_wet;      // сырость грунта: 0 — сухо … 1 — после дождя
global uniform float ground_rain;     // идёт дождь: 0..1 (рябь на лужах)
global uniform float ground_freeze;   // 0 — вода, 1 — лёд
global uniform float anim_time;
global uniform sampler2D track_map : filter_linear, hint_default_black;   // следы техники: накатка 0..1 (мир −1000…1000 м)

float gw_tracks(vec3 w) { return texture(track_map, (w.xz + 1000.0) / 2000.0).r; }

float gw_hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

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

// alb, rough, spec, nm_k (сила карты нормалей), n_view (нормаль, вид) — изменяются.
// por — пористость поверхности (рыхлый грунт ≈ 0,8, укатанный накат ≈ 0,4); hollow — «понижение» (колея, впадина) 0..1;
// slope — 1 − n.y (вода стоит только на почти ровном); mud_k — доля грязи (колеи, рабочие площадки)
void ground_water(inout vec3 alb, inout float rough, inout float spec, inout float nm_k, inout vec3 n_view, vec3 w, float por,
		float hollow, float slope, float mud_k, mat4 view) {
	float wet = clamp(ground_wet, 0.0, 1.0);
	if (wet <= 0.001) return;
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
	rough = mix(rough, 0.28, mud * 0.8);
	nm_k *= 1.0 - mud * 0.5;
	// 3) лужи: вода заполняет понижения до уровня, растущего с сыростью; у кромки — мокрая грязь
	float level = pow(wet, 0.8);
	float depth = clamp((hollow - (1.0 - level * 0.75)) * 5.0, 0.0, 1.0) * flt;
	float rim = clamp((hollow - (1.0 - level * 0.75) + 0.1) * 5.0, 0.0, 1.0) * flt * (1.0 - depth);
	alb = mix(alb, alb * 0.55, rim);
	rough = mix(rough, 0.15, rim);
	if (depth > 0.0) {
		vec3 up_v = normalize((view * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
		if (frz < 0.5) {
			// вода: дно темнеет с глубиной (поглощение), сама вода почти чёрная — видно отражение
			alb = mix(alb, alb * 0.22 + vec3(0.008, 0.01, 0.01), depth);
			rough = mix(rough, 0.02, depth);
			spec = mix(spec, 0.25, depth);
			vec2 rp = gw_ripples(w.xz, anim_time) * ground_rain;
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
