#ifndef ROAD_ROUGH_INC
#define ROAD_ROUGH_INC
// Неровности дорог (scripts/world/road_rough.gd): rr_map — весь мир, шаг 1 м, высота, м; rr_town — асфальт городка, шаг 0,25 м: высота и глубина низин, м.
global uniform sampler2D rr_map : filter_linear, repeat_disable;
global uniform sampler2D rr_town : filter_linear, repeat_disable;
vec2 rr_uvt(vec2 p) { return (p - vec2(96.0, 88.0)) / 0.25 / vec2(1296.0, 656.0) + 0.5 / vec2(1296.0, 656.0); }
bool rr_in(vec2 p) { vec2 q = rr_uvt(p); return min(q.x, q.y) > 0.002 && max(q.x, q.y) < 0.998; }
float rr_h(vec2 p) { float h = textureLod(rr_map, (p + 1000.5) / 2001.0, 0.0).r; if (rr_in(p)) h += textureLod(rr_town, rr_uvt(p), 0.0).r; return h; }
// асфальт: xy — уклон, z — глубина низины, м
vec3 rr_asph(vec2 p, float px) {
	if (!rr_in(p)) return vec3(0.0);
	float e = max(0.25, px); vec2 u = rr_uvt(p), d = vec2(e, 0.0);
	return vec3(textureLod(rr_town, rr_uvt(p + d.xy), 0.0).r - textureLod(rr_town, rr_uvt(p - d.xy), 0.0).r, textureLod(rr_town, rr_uvt(p + d.yx), 0.0).r - textureLod(rr_town, rr_uvt(p - d.yx), 0.0).r, 0.0) / (2.0 * e) + vec3(0.0, 0.0, textureLod(rr_town, u, 0.0).g);
}
#endif
