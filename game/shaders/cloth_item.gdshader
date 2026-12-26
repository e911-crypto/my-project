shader_type spatial;
// Повседневная одежда (вещи MakeHuman, CC0, с фотофактурой): та же вторичная динамика ткани, что у спецодежды
// (cloth.gdshader: ветер с порывами, инерция подола и брючин, заломы на сгибах), цвет и рельеф — из текстур вещи.
// Цвет вершины: R — подвижность, G — заломы у локтей, B — у колен, A — в паху (запекается в Blender, casual_mh.py).
render_mode diffuse_burley, specular_schlick_ggx;
global uniform float anim_time;

#include "res://shaders/wind_global.gdshaderinc"


uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform float use_normal = 1.0;
uniform float rough = 0.86;
uniform vec4 tint = vec4(0.0);           // однотонный верх: цвет сотрудника (a — сила), рисунок ткани по яркости текстуры
uniform float tint_ref = 0.3;            // средняя яркость исходного цвета верха
// деним (джинсы): детальный слой плетения поверх рисунка вещи — фото твила Poly Haven (CC0, плитка 27 × 27 см, 2K):
// нити утка и основы, рельеф и шероховатость; вытертость, швы и карманы остаются из текстуры вещи
uniform sampler2D detail_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_arm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float detail_k = 0.0;
uniform float detail_scale = 7.0;                       // повторов плитки на единицу развёртки (≈ 1,85 м ткани)
uniform float detail_lum = 0.324;                       // средняя яркость фото плетения
uniform vec4 detail_rect = vec4(0.0, 0.42, 0.76, 1.0);  // область джинсов на атласе вещи (u0, v0, u1, v1)
instance uniform vec3 sway = vec3(0.0);
instance uniform float wind_k = 1.0;
instance uniform float phase = 0.0;
instance uniform vec4 bend = vec4(0.0);
instance uniform float hip_bend = 0.0;
instance uniform vec2 hip_flex : instance_index(6) = vec2(0.0);  // сгиб в тазобедренных 0..1 (левый, правый) — подол куртки ложится на бёдра
varying float crease;

void vertex() {
	float fl = COLOR.r;
	vec3 wl = inverse(mat3(MODEL_MATRIX)) * wind_vec * wind_k;
	float ws = length(wl);
	float t = anim_time;
	// порыв: медленная огибающая + бегущая по ткани волна (от наветренной стороны)
	float gust = 0.6 + 0.4 * sin(t * 0.7 + phase) * sin(t * 1.9 + phase * 1.3);
	float wave = sin(t * (2.6 + ws * 0.3) - dot(VERTEX, normalize(wl + vec3(0.0001))) * 9.0 + VERTEX.y * 6.0 + phase);
	vec3 d = wl * 0.0011 * fl * gust * (0.75 + 0.25 * wave);
	// трепет полотна по нормали (мелкая рябь, растёт с ветром)
	d += NORMAL * sin(t * (6.0 + ws * 0.45) + dot(VERTEX, vec3(23.0, 31.0, 17.0)) + phase) * 0.00012 * ws * fl;
	// инерция: подол и брючины отстают при разгоне, остановке, повороте
	d += sway * fl;
	// заломы на сгибах: гармошка поперёк рукава/штанины (V развёртки идёт вдоль)
	float side = step(0.0, VERTEX.x);
	float eb = mix(bend.y, bend.x, side) * COLOR.g;
	float kb = mix(bend.w, bend.z, side) * COLOR.b;
	float groin = min(COLOR.a, 0.5) * 2.0;           // A ≤ 0,5 — заломы в паху
	float flare = max(COLOR.a - 0.5, 0.0) * 2.0;     // A > 0,5 — передний низ куртки
	float hb = hip_bend * groin;
	float w = eb + kb + hb * 0.8;
	float rid = sin(UV.y * 260.0 + UV.x * 25.0) * 0.6 + sin(UV.y * 150.0 - UV.x * 40.0) * 0.4;
	d += NORMAL * rid * 0.0022 * clamp(w, 0.0, 1.0);
	crease = clamp(w, 0.0, 1.0) * (rid * 0.5 + 0.5);
	// ткань не уходит внутрь тела: инерция сдвигает подол целиком, и спереди он заходил бы в живот (брюки проступали
	// сквозь куртку) — смещение против нормали ограничено 3 мм
	// (только для боковых поверхностей: у кромки подола нормали смотрят вниз — её не стопорим, иначе кромка отставала
	// от ткани и рвалась «бахромой»)
	float side_k = 1.0 - smoothstep(0.45, 0.75, abs(NORMAL.y));
	float into = dot(d, -NORMAL);
	if (into > 0.003) d += NORMAL * (into - 0.003) * side_k;
	// корректирующая деформация (как в больших играх): при сгибе бедра передний низ куртки поднимается и выходит вперёд, ложится
	// на бёдра, а не прорезается брюками
	float hf = mix(hip_flex.y, hip_flex.x, smoothstep(-0.03, 0.03, VERTEX.x));
	d += vec3(0.0, 1.0, 0.45) * hf * flare * 0.09;          // бедро поднимается выше подола — подол приподнимается (9 см) и выходит вперёд (4 см)
	VERTEX += d;
}

void fragment() {
	vec3 c = texture(albedo_tex, UV).rgb;
	if (tint.a > 0.0) {
		float l = dot(c, vec3(0.299, 0.587, 0.114));
		c = mix(c, tint.rgb * clamp(l / tint_ref, 0.45, 1.5), tint.a);
	}
	float dk = detail_k * step(detail_rect.x, UV.x) * step(UV.x, detail_rect.z) * step(detail_rect.y, UV.y) * step(UV.y, detail_rect.w);
	vec2 duv = UV * detail_scale;
	vec3 arm = dk > 0.0 ? texture(detail_arm, duv).rgb : vec3(1.0, rough, 0.0);
	if (dk > 0.0) {
		vec3 dc = texture(detail_alb, duv).rgb;
		float dl = dot(dc, vec3(0.299, 0.587, 0.114));
		vec3 woven = c * clamp(dl / detail_lum, 0.5, 1.8);          // светлые нити утка и тёмные основы — поверх вытертости
		woven *= mix(vec3(1.0), dc / max(vec3(dl), vec3(0.05)) * 0.82 + 0.18, 0.25);   // лёгкий оттенок индиго нитей
		c = mix(c, woven * mix(1.0, arm.r, 0.6), dk);
	}
	ALBEDO = c * (1.0 - crease * 0.12);
	ROUGHNESS = mix(rough, mix(rough, arm.g, 0.6), dk);     // хлопок и деним — матовые
	SPECULAR = 0.24;
	if (use_normal > 0.5) {
		vec3 n1 = texture(normal_tex, UV).rgb * 2.0 - 1.0;
		if (dk > 0.0) {                                          // рельеф плетения поверх складок и швов вещи
			vec3 n2 = texture(detail_nrm, duv).rgb * 2.0 - 1.0;
			n1 = normalize(vec3(n1.xy + n2.xy * 1.3 * dk, n1.z));
		}
		NORMAL_MAP = n1 * 0.5 + 0.5; NORMAL_MAP_DEPTH = 0.8;
	}
}
