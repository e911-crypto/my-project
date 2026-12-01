// Волосы с вторичным движением: корни неподвижны, кончики отстают от движения головы (пружина, считается в Worker по ускорению
// точки у кончиков волос) и колышутся на ветру с порывами. Ветер — общий параметр сцены wind_vec (м/с, мировые оси);
// в помещении wind_k = 0. Смещение задаётся в координатах головы (начало — линия зрачков, +Y вверх, +Z — лицо).
global uniform float anim_time;   // время анимации (в пошаговой съёмке — ровный шаг)

uniform vec3 hair_color : source_color = vec3(0.2, 0.14, 0.07);
uniform sampler2D hair_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;   // пряди MakeHuman: цвет и прозрачность
uniform float use_tex = 0.0;
uniform float amp = 1.0;                    // размах движения прядей (карточки MakeHuman — 0,5)
uniform float tex_lum = 0.3;                // средняя яркость текстуры — цвет волос сотрудницы задаётся hair_color
uniform float rough = 0.5;
global uniform vec3 wind_vec;
instance uniform vec3 sway = vec3(0.0);
instance uniform vec3 sway_v = vec3(0.0);     // скорость отклонения: у каждой пряди своё запаздывание
instance uniform float wind_k = 1.0;
instance uniform float phase = 0.0;
// упрощённая форма шеи и верха спины для отталкивания прядей: перевод из осей сетки волос в оси грудной кости (строки 3×4) и обратно;
// профиль — глубина спины за осью груди на высотах −0,10 / +0,05 / +0,20 / +0,35 м (обмер тел игры)
instance uniform vec4 ci0 = vec4(0.0); instance uniform vec4 ci1 = vec4(0.0); instance uniform vec4 ci2 = vec4(0.0);
instance uniform vec4 co0 = vec4(0.0); instance uniform vec4 co1 = vec4(0.0); instance uniform vec4 co2 = vec4(0.0);
instance uniform vec4 bprof = vec4(0.0);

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
	// движение по дуге, как у маятника: прядь не тянется — при отклонении в сторону кончик приподнимается, при «всплытии»
	// (невесомость в полёте) прядь раскрывается веером от головы, а не едет вверх; вниз прядь почти не растягивается
	float L = max(0.06, tt * 0.34);
	vec3 outw = normalize(vec3(VERTEX.x, 0.0, VERTEX.z + 0.02) + vec3(0.0001));
	float up = d.y;
	d.y = up > 0.0 ? up * 0.45 : up * 0.35;
	d += outw * max(up, 0.0) * 0.55;
	d.y += dot(d.xz, d.xz) / (2.0 * L);
	d *= amp;
	float dl = length(d); if (dl > 0.14 * amp * w + 0.0001) d *= (0.14 * amp * w) / dl;
	if (VERTEX.z > 0.02) d.x = mix(d.x, d.x * 0.3, smoothstep(0.02, 0.08, VERTEX.z) * step(0.0, -d.x * sign(VERTEX.x)));
	vec3 p = VERTEX + d;
	// пряди не проходят сквозь шею и спину. Сечение корпуса за осью груди — суперэллипс (|x/a|⁴ + |z/b|⁴ = 1: спина
	// плоская, как у лопаток; ширина 0,165 м, глубина — по профилю обмера), выше плеч — шея (0,072 м). Задняя прядь,
	// оказавшаяся внутри (в том числе глубже оси груди — при приседе и приземлении), возвращается назад на поверхность
	// спины с запасом на толщину пряди; передние пряди (у лица) не трогаются.
	if (bprof.x > 0.0 && w > 0.0 && VERTEX.z < 0.0) {
		vec3 q = vec3(dot(ci0.xyz, p) + ci0.w, dot(ci1.xyz, p) + ci1.w, dot(ci2.xyz, p) + ci2.w);
		if (q.y > -0.40 && q.y < 0.44) {
			float bd = q.y < 0.05 ? mix(bprof.x, bprof.y, clamp((q.y + 0.10) / 0.15, 0.0, 1.0))
				: (q.y < 0.20 ? mix(bprof.y, bprof.z, (q.y - 0.05) / 0.15) : mix(bprof.z, bprof.w, clamp((q.y - 0.20) / 0.15, 0.0, 1.0)));
			float tn = smoothstep(0.30, 0.40, q.y);
			float az = mix(bd, 0.072, tn);
			float ax = mix(0.165, 0.072, tn) + 0.012;
			float u = abs(q.x) / ax;
			if (u < 1.0) {
				float zb = -az * pow(1.0 - u * u * u * u, 0.25) - 0.014;     // поверхность спины (шеи) с запасом 14 мм
				if (q.z > zb) {
					q.z = zb;
					p = vec3(dot(co0.xyz, q) + co0.w, dot(co1.xyz, q) + co1.w, dot(co2.xyz, q) + co2.w);
				}
			}
		}
	}
	VERTEX = p;
}

void fragment() {
	// лёгкая неоднородность цвета по длине прядей и затенение у корней (объём)
	float root = smoothstep(0.12, -0.05, VERTEX.y);
	ALBEDO = hair_color * (0.82 + 0.18 * root);
	if (use_tex > 0.5) {                       // карточки прядей: рисунок волосков из текстуры, края — по прозрачности
		vec4 t = texture(hair_tex, UV);
		float l = dot(t.rgb, vec3(0.299, 0.587, 0.114));
		ALBEDO = hair_color * clamp(l / max(tex_lum, 0.05), 0.35, 1.8) * (0.85 + 0.15 * root);
#ifdef HAIR_FRINGE
		// второй проход: только полупрозрачная бахрома прядей (мягкие кончики поверх плотной середины), глубину не пишет
		if (t.a >= 0.5 || t.a < 0.03) discard;
		ALPHA = clamp(t.a * 1.7, 0.0, 1.0);
#else
		ALPHA = t.a;
		ALPHA_SCISSOR_THRESHOLD = 0.5;        // плотная середина прядей (пишет глубину, отбрасывает тень)
		ALPHA_ANTIALIASING_EDGE = 0.3;
#endif
		// блик вдоль прядей (анизотропное отражение, как у настоящих волос): вытянутая полоса поперёк карточки
		ANISOTROPY = 0.6;
		ANISOTROPY_FLOW = vec2(0.0, 1.0);
	}
	ROUGHNESS = use_tex > 0.5 ? min(rough, 0.5) : rough;
	SPECULAR = use_tex > 0.5 ? 0.42 : 0.32;
	BACKLIGHT = hair_color * 0.12;                       // лёгкое просвечивание прядей на контровом свете
}

