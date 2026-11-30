shader_type spatial;
// Волосы с вторичным движением: корни неподвижны, кончики отстают от движения головы (пружина, считается в Worker по ускорению
// точки у кончиков волос) и колышутся на ветру с порывами. Ветер — общий параметр сцены wind_vec (м/с, мировые оси);
// в помещении wind_k = 0. Смещение задаётся в координатах головы (начало — линия зрачков, +Y вверх, +Z — лицо).
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform vec3 hair_color : source_color = vec3(0.2, 0.14, 0.07);
uniform float rough = 0.5;
global uniform vec3 wind_vec;
instance uniform vec3 sway = vec3(0.0);
instance uniform float wind_k = 1.0;
instance uniform float phase = 0.0;

void vertex() {
	float w = smoothstep(0.07, -0.24, VERTEX.y);          // 0 у корней (макушка, виски) → 1 у кончиков
	w = w * w * (0.6 + 0.4 * smoothstep(0.05, -0.12, VERTEX.z));   // пряди на спине свободнее, у лица — меньше
	vec3 wl = inverse(mat3(MODEL_MATRIX)) * wind_vec * wind_k;
	float ws = length(wl);
	float gust = 0.55 + 0.45 * sin(TIME * 1.9 + phase + VERTEX.y * 7.0) * sin(TIME * 0.63 + phase * 1.7);
	vec3 flutter = wl * 0.011 * gust;                     // ×5 к прежнему: пряди заметно развеваются
	// мелкое трепетание отдельных прядей (частота растёт с силой ветра)
	flutter += vec3(sin(TIME * (5.0 + ws * 0.6) + VERTEX.x * 47.0 + phase), 0.35 * sin(TIME * 4.3 + VERTEX.z * 31.0),
		cos(TIME * (4.6 + ws * 0.5) + VERTEX.y * 39.0 + phase)) * 0.00175 * ws;
	// второй, более медленный «вал» по длине прядей — волосы колышутся волной, а не целиком
	flutter += wl * 0.004 * sin(TIME * 2.7 + VERTEX.y * 14.0 + VERTEX.x * 9.0 + phase) * smoothstep(0.0, -0.2, VERTEX.y);
	vec3 d = (sway + flutter) * w;
	float dl = length(d); if (dl > 0.14 * w + 0.0001) d *= (0.14 * w) / dl;   // не дальше 14 см у кончиков
	d.z = max(d.z, -0.05 * w);                            // кончики не уходят внутрь спины
	// у висков и лица пряди не заходят на лицо: смещение к центру лица ограничено
	if (VERTEX.z > 0.02) d.x = mix(d.x, d.x * 0.3, smoothstep(0.02, 0.08, VERTEX.z) * step(0.0, -d.x * sign(VERTEX.x)));
	VERTEX += d;
}

void fragment() {
	// лёгкая неоднородность цвета по длине прядей и затенение у корней (объём)
	float root = smoothstep(0.12, -0.05, VERTEX.y);
	ALBEDO = hair_color * (0.82 + 0.18 * root);
	ROUGHNESS = rough;
	SPECULAR = 0.32;
	BACKLIGHT = hair_color * 0.12;                       // лёгкое просвечивание прядей на контровом свете
}
