shader_type particles;
// Газ из трубы: выходит струёй, тормозится за доли секунды, горячий — всплывает, остывает, разбавляясь; дальше его несёт ветер.
// CUSTOM: x — радиус струи, м; y — возраст 0…1; z — оптическая толщина; w — случайное число. COLOR: r — доля пара, g — начальный нагрев 0…1, b — темп роста, м/с
#include "res://shaders/wind_global.gdshaderinc"
uniform float life = 8.0;
void start() { CUSTOM.y = 0.0; }
void process() {
	CUSTOM.y += DELTA / life; float t = CUSTOM.y * life; float r = CUSTOM.x + COLOR.b * t / (1.0 + 0.10 * t);
	float heat = COLOR.g * CUSTOM.x / max(r, 0.01);      // нагрев падает, как разбавляется струя
	vec3 w = wind_vec * mix(0.55, 1.0, smoothstep(0.0, 2.0, t)); w.y += 3.4 * sqrt(max(heat, 0.0)) * smoothstep(0.0, 0.25, t) + 0.12;
	w += vec3(sin(t * 2.1 + CUSTOM.w * 40.0), 0.5 * sin(t * 2.7 + CUSTOM.w * 71.0), cos(t * 1.8 + CUSTOM.w * 23.0)) * (0.16 + 0.10 * length(wind_vec)) * smoothstep(0.1, 1.2, t);
	VELOCITY += (w - VELOCITY) * (1.0 - exp(-DELTA / (0.10 + 0.5 * smoothstep(0.1, 1.0, t)))); if (CUSTOM.y > 1.0) ACTIVE = false;
}
