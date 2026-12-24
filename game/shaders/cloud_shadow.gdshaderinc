#ifndef CLOUD_SHADOW_INC
#define CLOUD_SHADOW_INC
// Тени облаков на земле: та же карта облаков, что на небе (CloudField), сдвинута к точке по лучу Солнца.
// Свет Солнца в сцене один на всех — он уже учитывает облако над камерой, поэтому множитель — отношение света здесь к свету у камеры.
global uniform sampler2D cloud_map : filter_linear, repeat_enable;
global uniform vec4 cloud_a;      // снос x, z, м; доля неба под кучевыми; доля солнца у камеры
global uniform float cloud_evo;   // сдвиг второго узора (облака растут и тают), м
global uniform vec4 cloud_b;      // сдвиг тени на 1 м высоты x, z; высота облаков, м; доля прямого света в общем
float cloud_light(vec3 p) {
	if (cloud_b.w < 0.02) return 1.0;
	float t = cloud_b.z - p.y; vec2 q = (p.xz + cloud_b.xy * t + cloud_a.xy) / 20000.0;
	float c = clamp((textureLod(cloud_map, q, 0.0).r + (textureLod(cloud_map, (q + cloud_evo * vec2(0.8, 0.6) / 20000.0) * 1.37, 0.0).r - 0.5) * 0.20 - 1.0 + cloud_a.z) / 0.26, 0.0, 1.0), s = mix(1.0, 0.06, smoothstep(0.12, 0.55, c)) , f = cloud_b.w;
	return clamp((1.0 - f + f * s) / (1.0 - f + f * cloud_a.w), 0.12, 5.0);
}
#endif
