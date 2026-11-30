shader_type spatial;
// Флаг на ветру: полотнище (X — от древка 0…L, Y — по высоте −H/2…H/2) с бегущими волнами; размах и частота растут с силой ветра,
// у свободного края полощется сильнее, при слабом ветре полотнище провисает вдоль флагштока. Разворот по ветру — в скрипте.
// Нормали — по конечным разностям смещения (правильный свет на складках), ткань просвечивает на контровом свете.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
global uniform float anim_time;   // время анимации (в пошаговой съёмке — ровный шаг)

uniform sampler2D flag_tex : source_color, filter_linear_mipmap;
uniform float L = 1.8;
uniform float H = 1.1;
instance uniform float wind_s = 4.0;      // скорость ветра у флага, м/с (сглажена в скрипте, с порывами)
instance uniform float phase = 0.0;

vec3 disp(vec2 p) {
	float e = clamp(wind_s / 7.5, 0.0, 1.0);
	float xs = clamp(p.x / L, 0.0, 1.0);
	float ang = (1.0 - e) * 1.25 * pow(xs, 0.85);                  // провисание к свободному краю
	vec3 q = vec3(p.x * cos(ang * 0.6), p.y - p.x * sin(ang * 0.6), 0.0);
	float t = anim_time;
	float w = 2.6 + wind_s * 0.75;                                  // частота полоскания
	float amp = (0.03 + 0.12 * e) * pow(xs, 1.1);
	q.z += amp * sin(xs * 7.0 - t * w + phase)
		+ amp * 0.38 * sin(xs * 12.5 + p.y * 3.6 - t * w * 1.65 + phase * 1.3)
		+ amp * 0.18 * sin(xs * 23.0 - p.y * 7.0 - t * w * 2.4 + phase * 0.7);
	q.y += amp * 0.22 * sin(xs * 5.5 - t * w * 0.85 + phase);       // кромка «дышит» по высоте
	q.x -= amp * 0.35 * (1.0 - cos(xs * 7.0 - t * w + phase)) * 0.5; // полотнище укорачивается при сильной волне
	return q;
}

void vertex() {
	vec2 p = VERTEX.xy;
	vec3 q = disp(p);
	vec3 qx = disp(p + vec2(0.02, 0.0));
	vec3 qy = disp(p + vec2(0.0, 0.02));
	VERTEX = q;
	NORMAL = normalize(cross(qx - q, qy - q));
}

void fragment() {
	vec3 c = texture(flag_tex, UV).rgb;
	ALBEDO = c;
	ROUGHNESS = 0.88;
	SPECULAR = 0.25;
	BACKLIGHT = c * 0.4;
	if (!FRONT_FACING) NORMAL = -NORMAL;
}
