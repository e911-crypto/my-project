#ifndef BOLT_INC
#define BOLT_INC
// Молния: ломаный канал с ветвями. Отрезки лежат в текстуре (scripts/world/lightning.gd): x0, y0, x1, y1 на картинной плоскости у азимута удара и яркость. Рисуется в небе и в отражениях луж.
// a — направление на удар (x, z), яркость, число отрезков; b — границы картинки: по горизонтали ±, нижняя и верхняя; толщина канала, рад
vec3 bolt_at(sampler2D tex, vec4 a, vec4 b, vec3 d, float px) {
	if (a.z < 0.002) return vec3(0.0); float f = d.x * a.x + d.z * a.y; if (f < 0.15) return vec3(0.0); vec2 p = vec2(d.x * -a.y + d.z * a.x, d.y) / f; if (abs(p.x) > b.x + 0.12 || p.y < b.y - 0.12 || p.y > b.z + 0.12) return vec3(0.0);
	float core = 0.0, halo = 0.0; int n = int(a.w);
	for (int i = 0; i < n; i++) {
		vec4 s = texelFetch(tex, ivec2(i, 0), 0); float k = texelFetch(tex, ivec2(i, 1), 0).r; vec2 e = s.zw - s.xy, q = p - s.xy; float t = clamp(dot(q, e) / max(dot(e, e), 1e-9), 0.0, 1.0), r = length(q - e * t), w = b.w * (0.35 + 0.65 * k), h = max(w, px * 0.6);
		core = max(core, k * (1.0 - smoothstep(h * 0.5, h * 1.6, r)) * min(1.0, w / h + 0.35)); halo += k * k * length(e) * (0.0006 / (r * r + 0.00010) * 0.010 + 0.05 / (r * r + 0.010) * 0.010);      // свечение воздуха и капель вокруг канала
	}
	return (vec3(0.86, 0.90, 1.0) * core * 34.0 + vec3(0.50, 0.58, 1.0) * halo * 6.0 * smoothstep(0.12, 0.03, max(abs(p.x) - b.x, max(p.y - b.z, b.y - p.y)))) * a.z;
}
#endif
