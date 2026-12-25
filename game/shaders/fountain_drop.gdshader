shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx, shadows_disabled;
// Брызги: каждая капля летит по своей параболе. INSTANCE_CUSTOM: направление, скорость вверх, скорость в сторону, сдвиг по времени.
global uniform float anim_time;
void vertex() {
	float vy = INSTANCE_CUSTOM.y, T = 2.0 * vy / 9.81, t = mod(anim_time + INSTANCE_CUSTOM.w * 7.0, T), a = INSTANCE_CUSTOM.x * TAU;
	vec3 v = vec3(cos(a) * INSTANCE_CUSTOM.z, vy - 9.81 * t, sin(a) * INSTANCE_CUSTOM.z);
	vec3 o = vec3(cos(a) * INSTANCE_CUSTOM.z * t, vy * t - 4.905 * t * t, sin(a) * INSTANCE_CUSTOM.z * t);
	VERTEX = VERTEX + normalize(v) * dot(VERTEX, normalize(v)) * min(length(v) * 0.5, 1.6) + o / max(length(MODEL_MATRIX[0].xyz), 1e-5);
}
void fragment() {
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
	ALBEDO = vec3(0.82, 0.88, 0.90); ROUGHNESS = 0.05; SPECULAR = 0.6; ALPHA = mix(0.28, 0.85, fr);
}
