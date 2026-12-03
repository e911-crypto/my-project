shader_type spatial;
// Глаз (улучшенный): радужка, зрачок и лимб рисуются одной процедурой по расстоянию от оси глаза (геометрические границы
// частей не видны): тёмный зрачок, радужка с радиальными волокнами и светлым кольцом у зрачка, тёмный лимбальный ободок,
// мягко переходящий в белок. Белок — тёплый, не белый, у век темнее (тень от века и ресниц, глаз — во впадине).
// Роговица — влажная (лак), блик ключевого света маленький. Начало координат — центр глаза, ось взгляда — +z.
render_mode diffuse_burley, specular_schlick_ggx;
uniform int part = 0;                       // 0 — белок, 1 — радужка/зрачок/лимб
uniform vec3 iris_col : source_color = vec3(0.36, 0.46, 0.57);
uniform vec3 sclera_col : source_color = vec3(0.86, 0.82, 0.78);
uniform float iris_r = 0.0063;              // радиус радужки (до лимба), м
uniform float pupil_k = 0.32;               // доля зрачка
uniform float eye_r = 0.0119;
uniform vec3 key_dir = vec3(-0.35, 0.55, 0.76);
varying vec3 lp;
void vertex() { lp = VERTEX; }
float h11(float x) { return fract(sin(x * 127.1) * 43758.5453); }
float vn1(float x) { float i = floor(x); float f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(h11(i), h11(i + 1.0), f); }
void fragment() {
	float rad = length(lp.xy);
	float front = lp.z / eye_r;                                       // 1 — полюс глаза
	vec3 col;
	float rough = 0.2;
	if (part == 1 || (rad < iris_r * 1.12 && lp.z > 0.0)) {
		float t = rad / iris_r;
		float ang = atan(lp.y, lp.x);
		// волокна: несколько октав по углу, разная длина
		float fib = vn1(ang * 38.0) * 0.5 + vn1(ang * 91.0 + 3.0) * 0.3 + vn1(ang * 190.0 + 7.0) * 0.2;
		fib = mix(fib, vn1(ang * 60.0 + t * 9.0), 0.25);
		vec3 ic = iris_col * (0.72 + 0.55 * fib);
		ic = mix(ic * 1.25 + vec3(0.05, 0.04, 0.0), ic, smoothstep(pupil_k, pupil_k + 0.28, t));   // светлое кольцо у зрачка
		ic *= mix(1.0, 0.45, smoothstep(0.78, 0.98, t));                                    // лимбальный ободок
		col = mix(vec3(0.012), ic, smoothstep(pupil_k - 0.03, pupil_k + 0.02, t));          // зрачок
		col = mix(col, sclera_col * 0.8, smoothstep(1.0, 1.1, t));                           // переход в белок
		rough = 0.25;
	} else {
		col = sclera_col;
		float edge = smoothstep(0.55, 0.05, front);                                         // к векам и уголкам — темнее, розоватее
		col = mix(col, col * vec3(0.78, 0.66, 0.64), edge);
	}
	// тень от верхнего века и ресниц: верх глазного яблока темнее
	float lid = smoothstep(-0.2, 0.75, lp.y / eye_r);
	col *= mix(1.0, 0.55, lid);
	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	CLEARCOAT = 1.0; CLEARCOAT_ROUGHNESS = 0.05;
	vec3 r = reflect(-VIEW, NORMAL);
	float s = smoothstep(0.9982, 0.9995, dot(normalize(r), normalize(key_dir)));
	EMISSION = vec3(1.0, 0.99, 0.97) * s * 1.2 * (1.0 - lid * 0.6);
}
