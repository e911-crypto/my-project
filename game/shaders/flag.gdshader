shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Полотнище флага — настоящая ткань: движение посчитано симуляцией (tools/cloth/flag.c: сетка 49 × 25, ветер по треугольникам, вихри от штока, вес, столкновение
// со штоком) для семи скоростей ветра 0,3…18 м/с и записано в текстуру: строка — кадр (по 96 на скорость, 24 к/с, петля), столбец — узел сетки.
// Скрипт (SiteProps.cloth) выбирает скорость по ветру у флага и плавно переводит полотнище с одной на другую.
uniform sampler2D cloth : filter_nearest, repeat_disable;
uniform sampler2D flag_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 size = vec2(2.4, 1.2);
uniform bool twin = false;      // двухслойный флаг: надпись читается с обеих сторон
instance uniform vec4 st = vec4(2.0, 2.0, 0.0, 0.0);      // скорость А, скорость Б, доля Б, кадр
varying vec2 pm;

vec3 at(ivec2 q, float lv) {
	q = clamp(q, ivec2(0), ivec2(48, 24)); int i = q.y * 49 + q.x, r = int(lv + 0.5) * 96; float f = mod(st.w, 96.0); int a = int(f) % 96;
	return mix(texelFetch(cloth, ivec2(i, r + a), 0).xyz, texelFetch(cloth, ivec2(i, r + (a + 1) % 96), 0).xyz, fract(f));
}
vec3 pt(ivec2 q) { vec3 p = at(q, st.x); if (st.z > 0.001) p = mix(p, at(q, st.y), st.z); return p * vec3(size / vec2(2.4, 1.2), size.x / 2.4); }
void vertex() {
	ivec2 q = ivec2(round(UV * vec2(48.0, 24.0))); VERTEX = pt(q); vec3 dx = pt(q + ivec2(1, 0)) - pt(q - ivec2(1, 0)), dy = pt(q - ivec2(0, 1)) - pt(q + ivec2(0, 1));
	NORMAL = normalize(cross(dx, dy) + vec3(0.0, 0.0, 1e-6)); TANGENT = normalize(dx + vec3(1e-6, 0.0, 0.0)); BINORMAL = normalize(cross(NORMAL, TANGENT)); pm = UV * size;
}
void fragment() {
	vec2 uv = UV; if (twin && !FRONT_FACING) uv.x = 1.0 - uv.x; vec3 c = texture(flag_tex, uv).rgb;
	float px = max(length(dFdx(pm)), length(dFdy(pm))); vec2 e = min(pm, size - pm); float hem = 1.0 - smoothstep(0.014, 0.017, min(e.x, e.y)), slv = 1.0 - step(0.035, pm.x);
	float st1 = (1.0 - smoothstep(0.0006, 0.0016, abs(min(e.x, e.y) - 0.012))) * step(0.35, fract((e.x < e.y ? pm.y : pm.x) / 0.005)) * (1.0 - smoothstep(0.0008, 0.003, px));      // строчка подгиба
	c = mix(c, vec3(0.78), slv); c *= 1.0 - 0.12 * hem; c *= 1.0 - 0.25 * st1;
	float wv = 1.0 - smoothstep(0.0003, 0.0012, px); vec2 w = pm / 0.0011 * 3.14159; float th = sin(w.x) * sin(w.y); c *= 1.0 + 0.10 * th * wv;      // полотняное переплетение вблизи
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL; n = normalize(n + (TANGENT * cos(w.x) * sin(w.y) + BINORMAL * sin(w.x) * cos(w.y)) * 0.10 * wv);
	c = mix(vec3(dot(c, vec3(0.30, 0.59, 0.11))), c, 0.86) * 0.80;      // краска на ткани тусклее, чем цвет на экране: выгорание и пыль
	ALBEDO = c; NORMAL = n; ROUGHNESS = 0.74; SPECULAR = 0.32; RIM = 0.18; RIM_TINT = 0.7; BACKLIGHT = c * mix(0.26, 0.10, max(hem, slv));      // флажный полиэстер просвечивает, подгиб вдвое плотнее
}
