shader_type spatial;
// Дым и пар из труб (ExhaustFx). Плотность — живой трёхмерный шум, укрывистость — по массе пыли на луче (закон Бугера), свет — рассеяние вперёд к солнцу и тень.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, specular_disabled;
global uniform sampler3D soil_noise : repeat_enable, filter_linear_mipmap;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform float life = 8.0;
uniform vec3 soot : source_color = vec3(0.135, 0.128, 0.122); uniform vec3 vapor : source_color = vec3(0.93, 0.94, 0.95);
uniform float sky = 0.55; uniform vec3 amb = vec3(0.30, 0.34, 0.42);               // свет неба: задаёт DustClouds по времени суток
varying float tau; varying float seed; varying float age; varying float rad; varying float sno;
void vertex() {
	sno = COLOR.r; float t = INSTANCE_CUSTOM.y * life; rad = INSTANCE_CUSTOM.x + COLOR.b * t / (1.0 + 0.10 * t); age = t; seed = INSTANCE_CUSTOM.w;
	tau = INSTANCE_CUSTOM.z * pow(INSTANCE_CUSTOM.x / rad, 2.0) * exp(-t / mix(30.0, 3.0, sno)) * smoothstep(1.0, 0.6, INSTANCE_CUSTOM.y) * 2.4;      // сажа не исчезает, а разбавляется; пар ещё и испаряется
	float a = seed * 6.283 + t * (seed - 0.5) * 0.35; mat2 R = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
	VERTEX = vec3(R * VERTEX.xy * rad * 2.0, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]); MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0; float r2 = dot(q, q); if (r2 >= 1.0) discard;
	vec3 p = vec3(q * 0.16 + seed * 7.0, seed * 3.0 + age * 0.018);
	float n = texture(soil_noise, p).r * 0.62 + texture(soil_noise, p * 2.7 + 0.3).r * 0.38;
	float body = sqrt(1.0 - r2); float d = max(0.0, body * body * 1.55 - 0.42 + (n - 0.5) * 2.3); d *= smoothstep(0.0, 0.75, body);      // край рвётся шумом, а не обрезан кругом
	float z = texture(depth_tex, SCREEN_UV).r; vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0); float gap = VERTEX.z - v.z / v.w;      // мягкое касание земли и машины
	d *= clamp(gap / (rad * 0.5), 0.0, 1.0) * smoothstep(0.2, 1.5, -VERTEX.z);
	vec3 dc = mix(soot, vapor, sno); ALPHA = 1.0 - exp(-tau * d); ALBEDO = dc; NORMAL = normalize(vec3(q.x, -q.y, body + 0.25)); ROUGHNESS = 1.0;
	EMISSION = dc * amb * sky * (0.8 + 0.2 * NORMAL.y);
}
void light() {
	float c = dot(LIGHT, VIEW); float g = 0.55; float hg = (1.0 - g * g) / pow(1.0 + g * g + 2.0 * g * c, 1.5);                        // Хеньи — Гринстейн: против солнца пыль светится
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (0.16 * (0.5 + 0.5 * dot(NORMAL, LIGHT)) + 0.10 * hg);
}
