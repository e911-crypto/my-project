// Краска, металл, резина и пластик старой рабочей машины одним проходом: выгорание, сколы по кромкам до грунтовки и металла, ржавые потёки,
// осевшая пыль, брызги и грязь снизу. Эталон — docs/reference/etalon/ural_prm_25122026.jpg, замер по участкам — tools/game_dev/cmpreg.py.
// CUSTOM0 (scripts/render/weathering.gd): xyz — расстояния до трёх острых кромок своей грани, м; w — случайное число детали.
global uniform float ground_wet;
global uniform float anim_time;
global uniform float ground_freeze;
#include "res://shaders/rain_film.gdshaderinc"
#include "res://shaders/machine_snow.gdshaderinc"
#include "res://shaders/dents.gdshaderinc"
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform float rough = 0.6; uniform float metal = 0.0; uniform float spec = 0.5;
uniform vec3 emit : source_color = vec3(0.0);
uniform float fade = 0.0;                 // выгорание: 0 — новая краска, 1 — мел
uniform float chip = 0.0;                 // сколы и потёртости: доля
uniform float rust = 0.0;                 // ржавчина в сколах и потёках
uniform float bare = 0.0;                 // 1 — под сколом голый блестящий металл (рабочий орган), 0 — ржавый
uniform float buckle = 0.0;               // неровность листа, м/м
uniform float dusty = 1.0;                // насколько пыль держится на материале
instance uniform vec4 dirt_v : instance_index(9) = vec4(0.7, 0.0, 2.2, 1.0);      // x — загрязнённость машины 0…1; y — высота начала координат детали над опорой, м; z — высота зоны налипшей грязи, м; w — доля высоты, до которой летит грязь (у гусеничных брызг почти нет)
#define dirt_k dirt_v.x
#define dirt_y0 dirt_v.y
#define dirt_h dirt_v.z
#define splash dirt_v.w
instance uniform float soil_film : instance_index(11) = 0.0;   // дождевая вода на машине 0…1 (MachineDirt)
uniform sampler2D wear_tex : repeat_enable, filter_linear_mipmap_anisotropic, hint_default_white;      // фотосканы износа (tools/game_dev/wear_atlas.py): R — тон краски, G — ржавые пятна, B — потёки, A — царапины
varying vec3 lp; varying vec3 ln; varying vec3 wn; varying float hy; varying vec4 ed;
void vertex() {
	lp = VERTEX; ln = NORMAL; ed = CUSTOM0; if (dent_row > 0.5) { float sc_; VERTEX += dn_off(VERTEX, int(dent_row + 0.5), sc_); } hy = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y - NODE_POSITION_WORLD.y + dirt_y0; wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}
void fragment() {
	float sg = FRONT_FACING ? 1.0 : -1.0; vec3 g = normalize(wn) * sg, an = abs(normalize(ln)); vec3 p = lp + vec3(3.7, 1.9, 5.3) * ed.w; float hurt = 0.0; if (dent_row > 0.5) { vec3 dn = dn_normal(lp, normalize(ln), int(dent_row + 0.5), hurt); if (dot(dn, normalize(ln)) < 0.9999) { g = normalize(mat3(MODEL_MATRIX) * dn) * sg; NORMAL = normalize((VIEW_MATRIX * vec4(g, 0.0)).xyz); } }
	float wall = 1.0 - abs(g.y), up = max(g.y, 0.0);
	vec2 uv = an.y > max(an.x, an.z) ? p.xz : (an.x > an.z ? p.zy : p.xy);      // проекция по главной оси грани: на стенках вторая ось — высота, потёки идут сверху вниз
	vec4 A = texture(wear_tex, uv * 0.61), B = texture(wear_tex, uv * 2.3 + vec2(0.37, 0.11)), C = texture(wear_tex, uv * vec2(0.83, 0.47) + vec2(0.61, 0.23));
	float tone = (A.r - 0.5) * 0.65 + (B.r - 0.5) * 0.35, gr = (B.r - 0.5) * 2.0;      // σ ≈ 0,04
	vec3 al = albedo.rgb * texture(albedo_tex, UV).rgb; float r = rough, me = metal, s = spec; float e = min(ed.x, min(ed.y, ed.z));
	// краска: выгорает (сверху сильнее), тон листов чуть разный, мелкие царапины светлее
	float Y = dot(al, vec3(0.2126, 0.7152, 0.0722)); float fd = clamp(fade * (0.86 + 0.22 * up + tone * 1.6), 0.0, 1.0);
	al = mix(al, vec3(Y) * vec3(1.05, 1.0, 0.93), fd * 0.46); al *= 1.0 + (tone * 1.1 + (ed.w - 0.5) * 0.07) * fade; r = mix(r, 0.74, fd * 0.9);
	float sc = max(A.a, B.a * 0.8) * chip; al = mix(al, al * 1.22 + 0.015, sc * 0.6);
	// тёмные потёки по стенкам
	float st = C.b * wall * fade; al *= 1.0 - 0.42 * st; r = mix(r, 0.9, st * 0.6);
	// сколы: у острой кромки — пояс с рваным краем, дальше — редкие точки
	vec4 D = texture(wear_tex, uv * 9.1 + vec2(0.23, 0.57)), D2 = texture(wear_tex, uv * 31.0 + vec2(0.71, 0.05)); float rag = (D.r - 0.5) * 1.5 + (D.g - 0.4) * 0.22 + (D2.r - 0.5) * 1.1;      // мелкий рваный край
	float sp = max(B.g, A.g * 0.85) + rag * 0.42, w = 0.003 + 0.011 * A.g; float k = sp - mix(1.02, 0.30, chip * exp(-e / w)) + 0.10 * chip * smoothstep(0.75, 1.0, A.g) * B.g;
	float aa = clamp(fwidth(k) * 0.7, 0.015, 0.2); float pr = chip > 0.0 ? smoothstep(-0.20 - aa, -0.02 + aa, k) : 0.0; float ch = chip > 0.0 ? smoothstep(-aa, aa, k) : 0.0; if (hurt > 0.0) { pr = max(pr, smoothstep(0.05, 0.30, hurt + rag * 0.25)); ch = max(ch, smoothstep(0.35, 0.55, hurt + rag * 0.35)); }      // удар сдирает краску до металла
	al = mix(al, mix(al * 0.9, vec3(0.20, 0.165, 0.135), 0.4), pr * 0.6); r = mix(r, 0.85, pr);
	vec3 rs = mix(vec3(0.098, 0.050, 0.029), vec3(0.046, 0.032, 0.025), smoothstep(0.30, 0.70, B.r + rag * 0.35)) * (1.0 + 0.55 * rag); vec3 stl = vec3(0.30, 0.295, 0.285) * (1.0 + 0.5 * gr);
	float br = clamp(bare + (1.0 - rust) * 0.5, 0.0, 1.0) * smoothstep(0.75, 0.35, A.g - 0.4 * bare); al = mix(al, mix(rs, stl, br), ch); r = mix(r, mix(0.90, 0.36, br), ch); me = mix(me, 0.85 * br, ch);
	// ржавчина проступает пятнами внизу стенок и у кромок
	float h = hy / dirt_h; float rz = max(1.0 - smoothstep(0.0, 0.55, h), exp(-e / 0.04) * 0.8) * wall; float rk = rust * rz * smoothstep(0.55, 1.0, A.g * 0.6 + B.g * 0.4 + C.b * 0.3 + rag * 0.35);
	al = mix(al, al * vec3(0.62, 0.44, 0.30) + vec3(0.012, 0.005, 0.002), clamp(rk * 0.8, 0.0, 0.8)); r = mix(r, 0.88, rk);
	if (metal > 0.5) { float o = rust * smoothstep(0.40, 0.95, A.g * 0.6 + B.g * 0.4 + rag * 0.45); al = mix(al, rs * 1.3, o); me *= 1.0 - o; r = mix(r, 0.9, o); }
	// пыль и грязь: снизу плёнка гуще, на полках осевшая, в углах у кромок набита
	float grn = clamp(0.5 + gr * 0.9 + (A.r - 0.5) * 0.5, 0.0, 1.2); float low = 1.0 - smoothstep(0.02, 0.78, h + (A.r - 0.5) * 0.30 + (B.r - 0.5) * 0.22);      // грязь — понизу: крупный шум давал на борту тёмные кляксы
	float film = (0.055 + 0.56 * low * low) * (0.72 + 0.56 * grn); float top = smoothstep(0.35, 0.95, g.y) * (0.22 + 0.45 * grn) * (1.0 - 0.4 * smoothstep(0.9, 1.9, h));
	float crev = exp(-e / 0.012) * 0.22 * (0.4 + low); float spl = smoothstep(0.80, 0.97, B.g) * low * 0.35;
	float m = clamp((max(film, top) + crev + spl) * (dirt_k + 0.15) * dusty, 0.0, 0.9);
	float mw = clamp(ground_wet * (low + spl) * 1.2, 0.0, 1.0); m = clamp(m * (1.0 + 0.5 * mw), 0.0, 0.92); vec3 du = mix(vec3(0.335, 0.280, 0.208) * (0.80 + 0.40 * grn), vec3(0.158, 0.119, 0.082) * (0.78 + 0.44 * grn), mw);
	m = mix(m, 1.0 - pow(1.0 - m, 1.8), smoothstep(0.35, 0.70, Y) * low);      // на белой краске та же пыль заметнее: низ борта сереет
	vec3 al0 = al; float wz = smoothstep(0.25, 0.8, ground_wet) * dusty * clamp(dirt_k + 0.25, 0.0, 1.0), dz = 0.0;      // сырая дорога: брызги жидкой грязи из-под колёс — внизу сплошь, выше реже и мельче
	if (wz > 0.01 && ground_freeze < 0.5) { float hz = h / max(splash, 0.05) + (A.r - 0.5) * 0.45, zn = 1.0 - smoothstep(0.10, 1.35, hz); for (int k = 0; k < 3; k++) { float cs = k == 0 ? 0.034 : (k == 1 ? 0.0145 : 0.0062); float ra = 0.55 + 1.17 * float(k); vec2 q = mat2(vec2(cos(ra), sin(ra)), vec2(-sin(ra), cos(ra))) * (uv + (vec2(rf_n(uv * 3.1 + 7.0), rf_n(uv * 3.1 + 19.0)) - 0.5) * 0.10) / cs + float(k) * 7.3, i = floor(q), o = q - i - 0.5;      // каждый слой повёрнут: ряды клеток не читаются
		 float rr = rf_h(i + 3.1), rd = 0.07 + 0.33 * rr * rr * rr; o += (vec2(rf_h(i + 11.0), rf_h(i + 23.0)) - 0.5) * (0.9 - 2.0 * rd); o.y *= 0.62 + 0.30 * rf_h(i + 57.0); o *= 1.0 + 0.55 * (rf_n(q * 3.1 + rr * 9.0) - 0.5);      // мелкие неровные шлепки, крупных мало
		float far_ = smoothstep(0.25, 0.8, length(fwidth(q))), on_ = step(rf_h(i + 41.0), zn * zn * (k == 0 ? 0.42 : 0.80)); dz = max(dz, mix((1.0 - smoothstep(rd * 0.55, rd, length(o))) * on_, zn * zn * 0.10, far_) * (0.55 + 0.45 * rr)); }
		float sheet = (1.0 - smoothstep(0.05, 0.62, hz + (B.r - 0.5) * 0.35)) * (0.70 + 0.3 * grn); dz = max(dz * 0.88, sheet * 0.90) * wz; mw = max(mw, dz * ground_wet); m = max(m, dz); du = mix(du, vec3(0.158, 0.119, 0.082) * (0.78 + 0.44 * grn), clamp(dz * 1.4, 0.0, 1.0)); }
	al = mix(al, du, m); r = mix(r, mix(0.95, 0.40, mw), m); me *= 1.0 - m; s = mix(s, 0.25, m);
	if (soil_film > 0.01 && ground_freeze < 0.5) {      // дождь смывает пыль полосами, поверхность мокнет, по стенкам бегут струйки, на полках стоит вода с кругами
		float run = smoothstep(0.30, 0.70, C.b * 0.6 + B.r * 0.4), rn = clamp(rain_mm / 6.0, 0.0, 1.0); al = mix(al, al0, (1.0 - smoothstep(0.25, 0.8, m)) * soil_film * rn * mix(0.35 + 0.5 * run, 0.75, up) * mix(1.0, smoothstep(0.45, 1.2, h), 0.8));
		vec3 wr = mat3(MODEL_MATRIX) * lp, nw = g; float px = length(fwidth(wr)); rain_on(wr, g, 0.10 + 0.55 * m, soil_film, anim_time, px, al, r, nw); s = mix(s, 0.5, soil_film * 0.8); NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	}
	float sn = 0.0;
	if (snow_on > 0.0005 || snow_side.w > 0.01) {
		vec3 wq = mat3(MODEL_MATRIX) * lp, nq = g; sn = ms_snow(lp, wq, g, e, length(fwidth(wq)), al, r, me, s, nq); if (sn > 0.0) NORMAL = normalize((VIEW_MATRIX * vec4(nq, 0.0)).xyz);
	}
#ifdef COAT
	CLEARCOAT = 0.45 * (1.0 - sn) * (1.0 - fd) * (1.0 - pr) * (1.0 - m) * (1.0 - m); CLEARCOAT_ROUGHNESS = 0.25;
#endif
	ALBEDO = al; ROUGHNESS = clamp(r, 0.075, 1.0); METALLIC = me; SPECULAR = s; EMISSION = emit * (1.0 - 0.7 * m) * (1.0 - sn);
}
