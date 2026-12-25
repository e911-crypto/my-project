shader_type particles;
// Камешки и снежные комья из-под колёс: баллистика, сопротивление воздуха, падение на землю. Камень отскакивает и катится, снежный ком рассыпается.
// CUSTOM: x — размер, м; y — возраст, с; w — случайное число. COLOR.g — высота земли в месте выброса, м; COLOR.r — плотность, т/м³

#include "res://shaders/wind_global.gdshaderinc"

uniform float soft = 0.0;
uniform float life = 3.0;
void start() { CUSTOM.y = 0.0; }
void process() {
	CUSTOM.y += DELTA; float d = CUSTOM.x, w = CUSTOM.w; vec3 v = VELOCITY - (TRANSFORM[3].y > COLOR.g + d ? wind_vec * 0.6 : vec3(0.0)); float cd = 0.75 * 0.9 * 1.2 / (max(COLOR.r, 0.05) * 1000.0 * d);      // 3/4·Cd·ρв/(ρ·d)
	VELOCITY -= v * min(0.9, cd * length(v) * DELTA); VELOCITY.y -= 9.81 * DELTA; float y = TRANSFORM[3].y + VELOCITY.y * DELTA;
	if (y < COLOR.g + d * 0.35) {
		if (soft > 0.5) ACTIVE = CUSTOM.y < 0.05;
		else { TRANSFORM[3].y = COLOR.g + d * 0.35; VELOCITY.y = abs(VELOCITY.y) * (0.18 + 0.22 * w); VELOCITY.xz *= 0.45 + 0.25 * w; if (length(VELOCITY) < 0.35) VELOCITY = vec3(0.0); }
	}
	float a = length(VELOCITY) * DELTA / max(d, 0.004) * 0.25; vec3 ax = normalize(vec3(w - 0.5, fract(w * 7.3) - 0.5, fract(w * 13.7) - 0.5) + 1e-4); float c = cos(a), s = sin(a), k = 1.0 - c;
	mat3 R = mat3(vec3(c + ax.x * ax.x * k, ax.y * ax.x * k + ax.z * s, ax.z * ax.x * k - ax.y * s), vec3(ax.x * ax.y * k - ax.z * s, c + ax.y * ax.y * k, ax.z * ax.y * k + ax.x * s), vec3(ax.x * ax.z * k + ax.y * s, ax.y * ax.z * k - ax.x * s, c + ax.z * ax.z * k));
	mat3 B = R * mat3(TRANSFORM[0].xyz, TRANSFORM[1].xyz, TRANSFORM[2].xyz); float g = d * (1.0 - smoothstep(life * 0.8, life, CUSTOM.y)) + 1e-5; TRANSFORM[0].xyz = normalize(B[0]) * g; TRANSFORM[1].xyz = normalize(B[1]) * g; TRANSFORM[2].xyz = normalize(B[2]) * g;
	if (CUSTOM.y > life) ACTIVE = false;
}
