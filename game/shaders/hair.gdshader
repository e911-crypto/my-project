shader_type spatial;
// Волосы с вторичным движением: корни неподвижны, кончики отстают от движения головы (пружина, считается в Worker по ускорению
// точки у кончиков волос) и колышутся на ветру с порывами. Ветер — общий параметр сцены wind_vec (м/с, мировые оси);
// в помещении wind_k = 0. Смещение задаётся в координатах головы (начало — линия зрачков, +Y вверх, +Z — лицо).
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
global uniform float anim_time;   // время анимации (в пошаговой съёмке — ровный шаг)

uniform vec3 hair_color : source_color = vec3(0.2, 0.14, 0.07);
uniform float rough = 0.5;
global uniform vec3 wind_vec;
instance uniform vec3 sway = vec3(0.0);
instance uniform vec3 sway_v = vec3(0.0);     // скорость отклонения: у каждой пряди своё запаздывание
instance uniform float wind_k = 1.0;
instance uniform float phase = 0.0;

void vertex() {
	// прядь: R — случайное число пряди (своя фаза, частота, сила), G — положение вдоль пряди (0 корень → 1 кончик)
	float rnd = COLOR.r;
	float tt = COLOR.g;
	float w = tt * tt * (0.6 + 0.4 * smoothstep(0.05, -0.12, VERTEX.z));
	vec3 wl = inverse(mat3(MODEL_MATRIX)) * wind_vec * wind_k;
	float ws = length(wl);
	vec3 wd = ws > 0.01 ? wl / ws : vec3(0.0, 0.0, -1.0);
	vec3 side = normalize(cross(wd, vec3(0.0, 1.0, 0.0)) + vec3(0.0001));
	float ph = phase + rnd * 43.0;
	float fq = 0.75 + rnd * 0.6;
	// ветер: у каждой пряди свои порывы и сила отклика — пряди расходятся
	float gust = 0.55 + 0.45 * sin(anim_time * 1.9 * fq + ph + tt * 3.0) * sin(anim_time * 0.63 + ph * 1.7);
	vec3 flutter = wl * 0.011 * gust * (0.55 + 0.9 * rnd);
	// боковое трепетание пряди (поперёк ветра) и волна от корня к кончику
	flutter += side * sin(anim_time * (3.0 + 2.5 * rnd) * fq - tt * 7.0 + ph) * 0.0045 * ws * (0.4 + rnd);
	flutter += vec3(0.0, 1.0, 0.0) * sin(anim_time * (2.2 + 1.5 * rnd) - tt * 5.0 + ph * 0.7) * 0.0012 * ws;
	// инерция головы — тоже у каждой пряди по-своему (тяжёлые/лёгкие пряди)
	// и своё запаздывание (x(t − τ) ≈ x − v·τ, τ = 15…75 мс): при толчке, в полёте и при приземлении пряди расходятся
	vec3 d = (sway * (0.7 + 0.6 * rnd) - sway_v * (0.015 + 0.06 * rnd) + flutter) * w;
	float dl = length(d); if (dl > 0.14 * w + 0.0001) d *= (0.14 * w) / dl;
	d.z = max(d.z, -0.05 * w);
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
