shader_type spatial;
// Резина шины карьерного самосвала с видимым состоянием — своим у каждого колеса (instance uniform):
//   wear  — износ протектора: 0 — новая шина, 1 — стёрт до основания; грунтозацепы опускаются, их верх заполирован;
//   chunk — выкрашивание: доля обломанных грунтозацепов (у каждой шины — свои, по seed);
//   sep_angle, sep_width — расслоение: на участке окружности протектор сорван до каркаса (sep_width = 0 — нет).
// Цвет вершин — запечённое затенение. Ось колеса — X, глубина нового протектора — R − r_base.
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/soil.gdshaderinc"

uniform vec3 albedo : source_color = vec3(0.055, 0.052, 0.049);   // резина с въевшейся пылью; 0,025 в тени читалась чёрной дырой
uniform float r_base = 1.2783;          // радиус основания протектора, м
uniform float lugs = 36.0;              // грунтозацепов на сторону
instance uniform float wear : instance_index(0) = 0.0;
instance uniform float chunk : instance_index(1) = 0.0;
instance uniform float sep_angle : instance_index(2) = 0.0;
instance uniform float sep_width : instance_index(3) = 0.0;
instance uniform float seed : instance_index(4) = 0.0;
instance uniform float squash : instance_index(5) = 0.0;    // прогиб шины под нагрузкой, м (HaulDrive.tyres)

varying float tread;                    // 1 — верх грунтозацепа
varying float deep;                     // 1 — дно канавки: туда набивается грунт
varying float torn;                     // 1 — участок расслоения
varying float broken;                   // 1 — обломанный грунтозацеп
varying vec3 lp;
varying flat vec3 dnw;

float h1(float n) { return fract(sin(n * 12.9898 + seed * 78.233) * 43758.5453); }

void vertex() {
	float r = length(VERTEX.yz); dnw = transpose(mat3(MODEL_MATRIX)) * vec3(0.0, -1.0, 0.0);
	float ang = atan(VERTEX.z, VERTEX.y);                     // 0 — верх, как в сборщике модели
	float d = abs(mod(ang - sep_angle + PI, TAU) - PI);
	torn = sep_width > 0.0 ? 1.0 - smoothstep(sep_width * 0.45, sep_width * 0.55, d) : 0.0;
	tread = 0.0; broken = 0.0; lp = VERTEX; deep = abs(r - r_base) < 0.02 && abs(NORMAL.x) < 0.6 ? 1.0 : 0.0;
	if (r > r_base) {
		float side = VERTEX.x > 0.0 ? 0.5 : 0.0;
		float id = floor(ang / TAU * lugs - side + 0.5) + side * 200.0;
		float rnd = h1(id);
		broken = step(1.0 - clamp(chunk, 0.0, 1.0) * 0.7, rnd);
		float h = (r - r_base) * (1.0 - clamp(wear, 0.0, 1.0));
		h *= mix(1.0, 0.15 + 0.5 * h1(id + 31.0), broken);       // обломанный грунтозацеп — ниже соседних
		h = mix(h, -0.012, torn);                                // сорванный протектор — ниже основания, до каркаса
		tread = smoothstep(0.0, 0.012, r - r_base);
		VERTEX.yz *= (r_base + h) / r;
	}
	if (squash > 0.001) {                                       // пятно контакта: низ шины плоский, боковина над ним выпучена
		vec3 dn = transpose(mat3(MODEL_MATRIX)) * vec3(0.0, -1.0, 0.0); vec2 d2 = normalize(dn.yz); float rn = length(VERTEX.yz); float cs = dot(VERTEX.yz, d2) / max(rn, 0.001);
		float a0 = 1.3443 * cs - (1.3443 - squash), sw = 0.26 * (1.0 - smoothstep(1.16, 1.31, rn)); float a = 0.5 * (a0 + sqrt(a0 * a0 + sw * sw)) * squash / (0.5 * (squash + sqrt(squash * squash + sw * sw))); float k = smoothstep(0.66, 1.25, rn);      // плоский только протектор на земле: боковина прогибается плавной дугой, без излома VERTEX.yz -= d2 * a * k;
		float bl = squash * 0.42 * smoothstep(0.80, 1.0, cs) * sin(PI * clamp((rn - 0.66) / 0.66, 0.0, 1.0)); VERTEX.x += sign(VERTEX.x) * bl * smoothstep(0.10, 0.34, abs(VERTEX.x));
	}
}

// гладкий шум без клеток: синусы по трём осям (клетки floor() давали пиксельный рисунок на сколах)
float n3(vec3 p) { return 0.5 + 0.25 * sin(p.x * 1.7 + sin(p.y * 2.3)) + 0.25 * sin(p.z * 2.9 + sin(p.x * 1.3)); }

void fragment() {
	vec3 c = albedo * mix(vec3(0.35), vec3(1.0), COLOR.rgb);
	float rough = 0.88;
	// заполированный верх изношенных грунтозацепов: светлее и глаже; сколы — темнее и шероховатее
	float pol = tread * clamp(wear * 1.3, 0.0, 1.0);
	c = mix(c, vec3(0.055, 0.055, 0.058) * COLOR.rgb, pol);
	rough = mix(rough, 0.6, pol);
	float chip = broken * tread * smoothstep(0.35, 0.75, n3(lp * 9.0));
	c = mix(c, vec3(0.012, 0.011, 0.01), chip); rough = mix(rough, 0.98, chip);
	// расслоение: открытый каркас — серо-бурый корд с нитями
	float cord = torn * smoothstep(0.0, 0.4, tread + 0.5);
	vec3 belt = mix(vec3(0.16, 0.13, 0.11), vec3(0.30, 0.28, 0.26), step(0.55, fract(lp.x * 90.0)));
	c = mix(c, belt, cord); rough = mix(rough, 0.7, cord);
	float dc; float dm; float gr; float me = 0.0; float sp = 0.3; float rr = length(lp.yz); float tr = max(tread, smoothstep(r_base - 0.05, r_base - 0.015, rr) * step(abs(lp.x), 0.36));
	soil_wheel(lp, tr, deep * (1.0 - tread), dc, dm, gr); soil_mix(dc, dm, gr, c, rough, me, sp);
	vec3 wg; float ww; soil_water(lp, dnw, tr, deep * (1.0 - tread), dc, dm, c, rough, me, sp, wg, ww); CLEARCOAT = 0.9 * ww; CLEARCOAT_ROUGHNESS = 0.06; NORMAL = normalize(NORMAL - (VIEW_MATRIX * MODEL_MATRIX * vec4(wg, 0.0)).xyz);
	ALBEDO = c; ROUGHNESS = rough; SPECULAR = sp;
}
