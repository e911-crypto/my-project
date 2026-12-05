shader_type spatial;
// ВОЛОСЫ ПРЯДЯМИ. Каждая прядь — узкая полоска; развёртка: u — вдоль пряди, v — сторона и полуширина (0,5 ± 0,5·w/width_max).
// Вершинная часть находит ось пряди и разворачивает полоску лицом к камере (прядь видна с любой стороны и не тоньше min_pixels
// точек экрана), световая — освещение волоса: рассеянный свет зависит от угла между волосом и светом, блики идут поперёк прядей
// (два блика: белый и сдвинутый цветной), как у настоящих волос.
render_mode cull_disabled, skip_vertex_transform;

uniform float width_max = 0.00108;        // м: полуширина при |v - 0,5| = 0,5 (в масштабе модели)
uniform float width_scale = 2.4;
uniform float min_pixels = 1.25;
uniform vec3 tint : source_color = vec3(1.0);
uniform float ambient_floor = 0.27;      // свет, проходящий сквозь причёску: глубина не проваливается в черноту (затенение SSAO на тонких прядях слишком сильное)
uniform float gloss = 0.22;
uniform float gloss2 = 0.30;
uniform vec3 flutter = vec3(0.0);         // мелкая рябь от ветра: смещение кончиков, м (в пространстве модели)
uniform float flutter_time = 0.0;

varying vec3 t_view;

void vertex() {
	vec3 n = normalize(NORMAL); vec3 t = normalize(TANGENT);
	float sv = UV.y * 2.0 - 1.0; float w0 = abs(sv) * width_max;
	vec3 c = VERTEX - normalize(cross(t, n)) * sign(sv) * w0;                       // ось пряди
	float ph = c.x * 37.0 + c.z * 23.0 + c.y * 11.0;
	c += flutter * UV.x * UV.x * (0.6 + 0.4 * sin(flutter_time * 9.0 + ph) + 0.25 * sin(flutter_time * 17.0 + ph * 1.7));
	vec4 pv = MODELVIEW_MATRIX * vec4(c, 1.0);
	vec3 tv = normalize((MODELVIEW_MATRIX * vec4(t, 0.0)).xyz);
	bool ortho = PROJECTION_MATRIX[3][3] > 0.5;
	vec3 to_cam = ortho ? vec3(0.0, 0.0, 1.0) : normalize(-pv.xyz);
	vec3 side = cross(tv, to_cam); float sl = length(side); side = sl > 1e-4 ? side / sl : vec3(1.0, 0.0, 0.0);
	float px = (ortho ? 2.0 : -pv.z * 2.0) / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);    // размер точки экрана на этой глубине
	float w = max(w0 * width_scale, 0.5 * min_pixels * px);
	pv.xyz += side * sign(sv) * w;
	VERTEX = pv.xyz;
	NORMAL = normalize((MODELVIEW_MATRIX * vec4(n, 0.0)).xyz);
	t_view = tv;
}

void fragment() {
	ALBEDO = COLOR.rgb * tint;
	ROUGHNESS = 0.7; SPECULAR = 0.0;
	EMISSION = ALBEDO * ambient_floor;
}

void light() {
	vec3 t = normalize(t_view);
	float wrap = mix(0.22, 1.0, clamp((dot(NORMAL, LIGHT) + 0.55) / 1.55, 0.0, 1.0));     // светлые волосы просвечивают: обратная сторона не чёрная                 // причёска освещена со стороны света, с мягким переходом
	float tl = dot(t, LIGHT); float sin_tl = sqrt(max(0.0, 1.0 - tl * tl));
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * wrap * mix(0.5, 1.0, sin_tl) / PI;
	vec3 h = normalize(LIGHT + VIEW);
	vec3 t1 = normalize(t + NORMAL * 0.10); vec3 t2 = normalize(t - NORMAL * 0.12);
	float a1 = dot(t1, h); float a2 = dot(t2, h);
	float s1 = pow(sqrt(max(0.0, 1.0 - a1 * a1)), 120.0); float s2 = pow(sqrt(max(0.0, 1.0 - a2 * a2)), 28.0);
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * wrap * (gloss * s1 + gloss2 * s2 * ALBEDO * 2.0) / PI;
}
