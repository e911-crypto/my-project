shader_type spatial;
// Обломки породы на грунте отвала: фотоскан скола (rock030, CC0) по трём осям мира, пыль на верхних гранях, у основания — налипший грунт и тень,
// в сырость темнеют и глаже, под снегом белеют сверху. Начало координат камня — на 0,06 поперечника выше грунта (DumpSite, Terrain._dump_rocks).
render_mode diffuse_burley, specular_schlick_ggx;
global uniform float ground_wet;
#include "res://shaders/stone_look.gdshaderinc"

void vertex() {
	float sz = max(length(MODEL_MATRIX[0].xyz), 0.01), dy = 0.0; vec2 o = MODEL_MATRIX[3].xz; tone = stone_tone(o);
	if (sf_in(o)) {                                                  // камень лежит на грунте: осел вместе с колеёй, а где прошло колесо — вдавлен почти вровень
		float h = sf_height(o); vec4 c = sf_cell(o); dy = h - sz * 0.30 * clamp(abs(c.a), 0.0, 1.0) * smoothstep(0.002, 0.015, -h);
	}
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	rel = (wp.y - MODEL_MATRIX[3].y) / sz + 0.06 - (dy == 0.0 ? 0.0 : (sf_height(o) - dy) / sz); wp.y += dy; VERTEX += inverse(mat3(MODEL_MATRIX)) * vec3(0.0, dy, 0.0);
}
