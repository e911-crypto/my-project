shader_type particles;
// Движение облачка пыли: выброс гаснет о воздух, дальше облачко несёт ветер и растёт от турбулентности; крупная пыль оседает.
// CUSTOM: x — начальный радиус, м; y — возраст 0…1; z — оптическая толщина в начале; w — случайное число. COLOR: r — подъём воздуха на склоне, м/с; g — высота земли, м

#include "res://shaders/wind_global.gdshaderinc"

uniform float life = 14.0;
float h(float a) { return fract(sin(a * 91.17) * 43758.55); }
void start() { CUSTOM.y = 0.0; }
void process() {
	CUSTOM.y += DELTA / life; float t = CUSTOM.y * life; float z = clamp((TRANSFORM[3].y - COLOR.g) / 10.0, 0.0, 1.0);
	vec3 w = wind_vec * mix(0.35, 1.0, sqrt(z)); w.y += COLOR.r * (1.0 - z) + 0.35 * exp(-t / 2.5) - mix(0.06, 0.45, COLOR.b);                 // у земли ветер слабее; тёплый воздух за машиной поднимает пыль, потом она оседает
	w += vec3(sin(t * 0.9 + CUSTOM.w * 40.0), 0.35 * sin(t * 1.3 + CUSTOM.w * 71.0), cos(t * 0.8 + CUSTOM.w * 23.0)) * (0.25 + 0.10 * length(wind_vec));
	VELOCITY += (w - VELOCITY) * (1.0 - exp(-DELTA / 0.55));
	float r = CUSTOM.x * (1.0 + 1.35 * sqrt(max(t, 0.0)));
	if (TRANSFORM[3].y < COLOR.g + r * 0.30) TRANSFORM[3].y += (COLOR.g + r * 0.30 - TRANSFORM[3].y) * min(1.0, DELTA * 4.0);
	if (CUSTOM.y > 1.0) ACTIVE = false;
}
