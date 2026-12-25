// Волосы с вторичным движением: корни неподвижны, кончики отстают от движения головы (пружина, считается в Worker по ускорению
// точки у кончиков волос) и колышутся на ветру с порывами. Ветер — общий параметр сцены wind_vec (м/с, мировые оси);
// в помещении wind_k = 0. Смещение задаётся в координатах головы (начало — линия зрачков, +Y вверх, +Z — лицо).
global uniform float anim_time;   // время анимации (в пошаговой съёмке — ровный шаг)

uniform vec3 hair_color : source_color = vec3(0.2, 0.14, 0.07);
uniform sampler2D hair_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;   // пряди MakeHuman: цвет и прозрачность
uniform float use_tex = 0.0;
uniform float amp = 1.0;                    // размах движения прядей (карточки MakeHuman — 0,5)
uniform float hair_len = 0.34;              // длина прядей причёски, м — радиус «маятника» и предел отклонения кончика
uniform float tex_lum = 0.3;                // средняя яркость текстуры — цвет волос сотрудницы задаётся hair_color
uniform float rough = 0.5;
uniform float wave = 0.0;
uniform float tex_con = 1.0;                 // контраст рисунка прядей (1 — как в текстуре; меньше — ровнее, без «соломы»)
uniform float root_dark = 0.0;               // корни темнее (естественный переход цвета у блондинок)
uniform float sheen = 0.0;                   // мягкий блеск ухоженных волос                    // волна прядей (локоны), м

#include "res://shaders/wind_global.gdshaderinc"

instance uniform vec3 sway = vec3(0.0);
instance uniform vec3 sway_v = vec3(0.0);     // скорость отклонения: у каждой пряди своё запаздывание
instance uniform float wind_k = 1.0;
instance uniform float phase = 0.0;
// упрощённая форма шеи и верха спины для отталкивания прядей: перевод из осей сетки волос в оси грудной кости (строки 3×4) и обратно;
// профиль — глубина спины за осью груди на высотах −0,10 / +0,05 / +0,20 / +0,35 м (обмер тел игры)
instance uniform vec4 ci0 = vec4(0.0); instance uniform vec4 ci1 = vec4(0.0); instance uniform vec4 ci2 = vec4(0.0);
instance uniform vec4 co0 = vec4(0.0); instance uniform vec4 co1 = vec4(0.0); instance uniform vec4 co2 = vec4(0.0);
instance uniform vec4 bprof = vec4(0.0);

// Освещение прядей (как в современных играх): плавная «объёмная» нормаль причёски вместо граней лент (без полос),
// направление пряди для анизотропных бликов, затенение внутри причёски и у корней, случайный оттенок пряди
varying vec3 v_nrm;      // объёмная нормаль (вид)
varying vec3 v_tan;      // направление пряди (вид)
varying float v_t;       // 0 — корень, 1 — кончик
varying float v_rnd;     // случайное число пряди
varying float v_ao;      // самозатенение: 0 — снаружи, 1 — глубоко внутри у кожи
varying float v_spark;   // мелкие искры блика по отдельным волоскам
const vec3 HEAD_C = vec3(0.0, 0.035, -0.075);   // центр свода черепа (начало координат — линия зрачков)
float strand_spec(vec3 T, vec3 H, float e) {     // Кадзия–Кей: блик поперёк пряди, тем ярче, чем ближе к перпендикуляру
	float th = dot(T, H);
	return pow(sqrt(max(0.0, 1.0 - th * th)), e) * smoothstep(-1.0, 0.0, th);
}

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
	float L = max(0.06, tt * hair_len);
	vec3 outw = normalize(vec3(VERTEX.x, 0.0, VERTEX.z + 0.02) + vec3(0.0001));
	float up = d.y;
	// в полёте пряди взлетают; вниз висящая прядь не тянется (она и так натянута) — при приземлении не удлиняется
	d.y = up > 0.0 ? up * 0.8 : max(up * 0.15, -0.02);
	d += outw * max(up, 0.0) * 0.8;
	d.y += dot(d.xz, d.xz) / (2.0 * L);
	d *= amp;
	float dl = length(d); float dmax = 0.4 * hair_len * amp * w + 0.0001;   // предел размаха — вдвое меньше «максимума»
	if (dl > dmax) d *= dmax / dl;
	if (VERTEX.z > 0.02) d.x = mix(d.x, d.x * 0.3, smoothstep(0.02, 0.08, VERTEX.z) * step(0.0, -d.x * sign(VERTEX.x)));
	vec3 p = VERTEX + d;
	// волна по длине пряди (локоны): от середины к кончику, наружу и вбок; у каждой пряди своя фаза
	if (wave > 0.0) {
		float wa = tt * hair_len / 0.16 * 6.2832 + rnd * 6.2832;
		vec3 tg = normalize(cross(vec3(0.0, 1.0, 0.0), outw) + vec3(0.0001));
		p += (outw * (0.55 + 0.45 * sin(wa)) + tg * cos(wa) * 0.7) * wave * smoothstep(0.12, 0.45, tt) * (0.7 + 0.6 * rnd);
	}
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
	// объёмная нормаль: у головы — от центра черепа, ниже — от вертикальной оси (свисающие пряди)
	vec3 rc = p - HEAD_C;
	vec3 nr = normalize(mix(rc, vec3(rc.x, 0.0, rc.z), smoothstep(0.0, -0.12, rc.y)) + vec3(0.0, 0.0001, 0.0));
	vec3 cn = NORMAL * sign(dot(NORMAL, nr) + 0.0001);
	vec3 nn = normalize(mix(nr, cn, 0.22));
	v_nrm = normalize((MODELVIEW_MATRIX * vec4(nn, 0.0)).xyz);
	vec3 td = vec3(0.0, -1.0, 0.0) - nr * dot(vec3(0.0, -1.0, 0.0), nr);    // прядь идёт вниз по поверхности причёски
	if (length(td) < 0.25) td = vec3(rc.x, 0.0, rc.z);                     // на макушке — от пробора наружу
	v_tan = normalize((MODELVIEW_MATRIX * vec4(normalize(td + vec3(0.0001)), 0.0)).xyz);
	v_t = COLOR.g; v_rnd = COLOR.r;
	// затенение: глубоко в причёске у кожи (свод черепа, шея и спина под длинными волосами) и у корней
	// затенение — только у самой кожи (корни под наружным слоем); наружный слой причёски, в том числе над спиной, не темнеет
	float rh = length(rc * vec3(1.0, 0.85, 1.0));
	v_ao = clamp((1.0 - smoothstep(0.074, 0.094, rh)) * 0.8 + (1.0 - smoothstep(0.0, 0.10, COLOR.g)) * 0.15, 0.0, 1.0);
}

void fragment() {
	ALBEDO = hair_color;
	if (use_tex > 0.5) {                       // карточки прядей: рисунок волосков из текстуры, края — по прозрачности
		vec4 t = texture(hair_tex, UV);
		float l = dot(t.rgb, vec3(0.299, 0.587, 0.114));
		ALBEDO = hair_color * mix(1.0, clamp(l / max(tex_lum, 0.05), 0.35, 1.8), tex_con);
#ifdef HAIR_FRINGE
		// второй проход: только полупрозрачная бахрома прядей (мягкие кончики поверх плотной середины), глубину не пишет
		if (t.a >= 0.5 || t.a < 0.03) discard;
		ALPHA = clamp(t.a * 1.7, 0.0, 1.0);
#else
		ALPHA = t.a;
		ALPHA_SCISSOR_THRESHOLD = 0.5;        // плотная середина прядей (пишет глубину, отбрасывает тень)
		ALPHA_ANTIALIASING_EDGE = 0.3;
#endif
	}
	// корни темнее и насыщеннее, кончики светлее; у каждой пряди свой оттенок; внутри причёски — тень
	ALBEDO *= mix(0.9, 1.04, smoothstep(0.0, 0.85, v_t)) * (0.96 + 0.08 * v_rnd) * (1.0 - 0.3 * v_ao);
	ALBEDO *= mix(1.0 - root_dark, 1.0, smoothstep(0.02, 0.35, v_t));
	NORMAL = normalize(v_nrm);
	v_spark = fract(sin(dot(floor(UV * vec2(96.0, 10.0)) + v_rnd * 17.0, vec2(12.9898, 78.233))) * 43758.5453);
	ROUGHNESS = 0.58 - 0.18 * sheen;                      // отражение неба — мягкое; блики солнца — в light()
	SPECULAR = 0.22 + 0.12 * sheen;
}

// Свет на волосах: диффузное (Кадзия–Кей + мягкий охват), два смещённых блика (Маршнер: R — белый ближе к корням,
// TRT — цветной ближе к кончикам, с искрами по волоскам), просвечивание прядей против солнца (TT)
void light() {
	vec3 T = normalize(v_tan); vec3 N = NORMAL; vec3 L = LIGHT; vec3 V = VIEW;
	float occl = 1.0 - 0.4 * v_ao;
	float tl = dot(T, L);
	float kk = sqrt(max(0.0, 1.0 - tl * tl));
	float wrapd = clamp((dot(N, L) + 0.35) / 1.35, 0.0, 1.0);
	float diff = mix(wrapd, kk * wrapd * 0.6 + kk * 0.25, 0.35);
	DIFFUSE_LIGHT += diff * occl * ATTENUATION * LIGHT_COLOR / PI;
	vec3 H = normalize(L + V);
	float jit = v_spark - 0.5;
	vec3 T1 = normalize(T + N * (-0.10 + 0.05 * jit));
	vec3 T2 = normalize(T + N * (0.15 + 0.10 * jit));
	float s1 = strand_spec(T1, H, 170.0);
	float s2 = strand_spec(T2, H, 34.0);
	vec3 hue = ALBEDO / max(max(ALBEDO.r, max(ALBEDO.g, ALBEDO.b)), 0.04);
	float facing = smoothstep(-0.35, 0.25, dot(N, L));
	vec3 spec = vec3(0.30) * s1 + hue * 0.30 * s2 * (0.55 + 0.9 * v_spark);
	SPECULAR_LIGHT += spec * facing * occl * ATTENUATION * LIGHT_COLOR / PI;
	float tt = pow(clamp(dot(-L, V), 0.0, 1.0), 5.0) * (1.0 - v_ao) * mix(0.55, 1.0, v_t);
	DIFFUSE_LIGHT += tt * 0.55 * ATTENUATION * LIGHT_COLOR / PI;      // контровой свет сквозь кончики
}

