#[compute]
#version 450
// Одиночные «перегоревшие» точки: блик лампы на водяной плёнке уходит за разрядность буфера (бесконечность, не число) или в сотни раз ярче соседей,
// и свечение раздувает его в белый шар. Такая точка заменяется средним по исправным соседям; лампы, солнце и блики крупнее точки не меняются.
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;
layout(rgba16f, set = 0, binding = 0) uniform image2D img;
layout(push_constant, std430) uniform P { ivec2 size; float lim; float ratio; } p;
bool broken(vec3 c) { uvec3 b = floatBitsToUint(c) & uvec3(0x7f800000u); return b.x == 0x7f800000u || b.y == 0x7f800000u || b.z == 0x7f800000u || max(c.r, max(c.g, c.b)) > 60000.0; }
void main() {
	ivec2 q = ivec2(gl_GlobalInvocationID.xy); if (q.x >= p.size.x || q.y >= p.size.y) return;
	vec4 c = imageLoad(img, q); bool bad = broken(c.rgb); float l = max(c.r, max(c.g, c.b)); if (!bad && l < p.lim) return;
	vec3 s = vec3(0.0); float n = 0.0, m1 = 0.0, m2 = 0.0, m3 = 0.0; int R = bad ? 2 : 1;
	for (int y = -R; y <= R; y++) for (int x = -R; x <= R; x++) {
		if (x == 0 && y == 0) continue; ivec2 k = clamp(q + ivec2(x, y), ivec2(0), p.size - 1); vec3 v = imageLoad(img, k).rgb; if (broken(v)) continue;
		float a = max(v.r, max(v.g, v.b)); if (a > m1) { m3 = m2; m2 = m1; m1 = a; } else if (a > m2) { m3 = m2; m2 = a; } else m3 = max(m3, a);
		if (a < p.lim * 4.0) { s += max(v, vec3(0.0)); n += 1.0; }
	}
	if (!bad && l < m3 * p.ratio) return;      // соседи тоже яркие — это лампа или настоящий блик
	vec3 av = n > 0.0 ? s / n : vec3(min(m3, p.lim)); imageStore(img, q, vec4(bad ? av : av + (c.rgb / l) * min(l, p.lim) * 0.35, clamp(c.a, 0.0, 1.0)));
}
