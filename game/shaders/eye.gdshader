shader_type spatial;
// Глаз: влажная роговица (лак с чётким отражением) и блик «ключевого света» — маленькое яркое пятно на роговице, как
// в кино и играх: свет, условно закреплённый у камеры (сверху-слева). Пятно смещается вместе с поворотом глаза, глаз
// выглядит живым даже в тени козырька каски, где отражения неба почти нет.
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec3 color : source_color = vec3(0.8);
uniform float rough = 0.25;
uniform float catch_k = 1.0;          // сила блика (радужка/зрачок — 1, белок — слабее)
uniform vec3 key_dir = vec3(-0.35, 0.55, 0.76);   // направление на «ключевой свет» в осях камеры
void fragment() {
	ALBEDO = color;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	CLEARCOAT = 1.0; CLEARCOAT_ROUGHNESS = 0.03;
	vec3 r = reflect(-VIEW, NORMAL);
	float s = smoothstep(0.9965, 0.9992, dot(normalize(r), normalize(key_dir)));
	EMISSION = vec3(1.0, 0.99, 0.97) * s * 2.2 * catch_k;
}
