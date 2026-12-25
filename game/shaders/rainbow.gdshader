shader_type spatial;
// Радуга: кольцо вокруг точки напротив солнца. Угол каждой точки считается по направлению взгляда, цвет — по углу выхода луча из капли (показатель преломления воды 1,331…1,343).
// Главная дуга 40,6…42,4°, красный снаружи; вторая 50,4…53,6°, порядок обратный; между ними небо темнее (полоса Александра), внутри главной — светлее.
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform vec3 anti = vec3(0.0, -0.3, 1.0);    // куда смотрит тень головы
uniform float power = 0.0;
uniform vec3 sun_c = vec3(1.0);
varying vec3 dir;
void vertex() { dir = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - CAMERA_POSITION_WORLD; }
vec3 spec(float x) {      // 0 — фиолетовый край, 1 — красный; размыто на 0,5° — поперечник солнца
	vec3 c = vec3(exp(-pow((x - 0.93) / 0.24, 2.0)) + 0.22 * exp(-pow((x - 0.05) / 0.16, 2.0)), exp(-pow((x - 0.58) / 0.21, 2.0)), exp(-pow((x - 0.20) / 0.20, 2.0))); return c;
}
void fragment() {
	vec3 d = normalize(dir); float a = degrees(acos(clamp(dot(d, normalize(anti)), -1.0, 1.0)));
	vec3 c = spec((a - 40.5) / 2.0) * 1.0 + spec((53.8 - a) / 3.4) * 0.30 + vec3(0.075) * (1.0 - smoothstep(39.6, 41.6, a));
	float hz = smoothstep(-0.10, 0.02, d.y) * (1.0 - 0.45 * smoothstep(0.35, 0.75, d.y)); ALBEDO = c * sun_c * power * hz;
}
