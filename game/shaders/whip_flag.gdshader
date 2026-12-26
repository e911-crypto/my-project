shader_type spatial;
// Гибкая мачта с флажком. UV2.x: 0 — прут, 0,5 — огонёк на конце, 1 — полотнище; UV у прута: y — доля длины; у полотнища: x — от мачты к краю, y — по высоте.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
const float len = 2.3;                // длина прута, м
uniform vec3 pt[17];                  // точки прута в осях машины, м: считает WhipFlag
uniform float fa = 0.0;               // куда тянет полотнище, рад (в осях машины)
uniform float open = 0.0;             // 0 — висит, 1 — вытянуто потоком
uniform float ph = 0.0;               // фаза волны
uniform float lamp = 0.0;             // огонёк горит
const vec2 FL = vec2(0.40, 0.30);
varying float kind;
vec3 rod(float t) {
	float f = clamp(t, 0.0, 1.0) * 16.0; int i = min(int(f), 15); float u = f - float(i); vec3 b = pt[i], c = pt[i + 1], a = i > 0 ? pt[i - 1] : 2.0 * b - c, d = i < 15 ? pt[i + 2] : 2.0 * c - b;
	return b + 0.5 * u * (c - a + u * (2.0 * a - 5.0 * b + 4.0 * c - d + u * (3.0 * (b - c) + d - a)));
}
vec3 cloth(vec2 q) {
	float t = 1.0 - (0.05 + (1.0 - q.y) * FL.y) / len, g = 1.0 - open, a = q.x * FL.x; vec3 h = vec3(cos(fa), 0.0, sin(fa)), l = vec3(-h.z, 0.0, h.x);
	vec3 p = rod(t) + h * a * (open + 0.20 * g) - vec3(0.0, a * g * (0.94 - 0.25 * q.y), 0.0);
	return p + l * (0.036 * q.x * open * sin(7.0 * q.x - ph * 6.2832 + q.y * 1.3) + 0.013 * open * q.x * sin(15.0 * q.x - ph * 11.0 - q.y * 2.4) + 0.030 * g * q.x * sin(q.y * 11.0 + q.x * 3.0 + ph));
}
void vertex() {
	kind = UV2.x;
	if (UV2.x > 0.75) {
		vec2 e = vec2(0.02, 0.0); vec3 p = cloth(UV); NORMAL = normalize(cross(cloth(UV + e.xy) - cloth(UV - e.xy), cloth(UV + e.yx) - cloth(UV - e.yx))); VERTEX = p;
	} else {
		vec3 d = normalize(rod(min(UV.y + 0.01, 1.0)) - rod(max(UV.y - 0.01, 0.0))); vec3 x = normalize(cross(d, vec3(0.0, 0.0, 1.0))), z = cross(x, d); mat3 m = mat3(x, d, z);
		VERTEX = rod(UV.y) + m * vec3(VERTEX.x, VERTEX.y, VERTEX.z); NORMAL = normalize(m * NORMAL);
	}
}
void fragment() {
	if (kind > 0.75) {
		if (!FRONT_FACING) { NORMAL = -NORMAL; }
		vec2 q = UV; float x = min(abs(q.x - q.y), abs(q.x + q.y - 1.0)) * 0.62, w = fwidth(x) + 0.001, st = 1.0 - smoothstep(0.058 - w, 0.058 + w, x), hem = 1.0 - smoothstep(0.012, 0.018, min(min(q.x * 1.33, 1.0 - q.x) * 1.0, min(q.y, 1.0 - q.y)));
		vec3 c = mix(vec3(0.86, 0.150, 0.012), vec3(0.80, 0.78, 0.30), st) * mix(1.0, 0.72, hem); c *= 0.92 + 0.08 * sin(q.x * 900.0) * sin(q.y * 700.0) * (1.0 - clamp(fwidth(q.x) * 900.0, 0.0, 1.0));
		ALBEDO = c; ROUGHNESS = mix(0.82, 0.34, st); SPECULAR = 0.35; BACKLIGHT = c * mix(0.55, 0.12, max(st, hem));
	} else if (kind > 0.25) { ALBEDO = vec3(0.55, 0.02, 0.015); ROUGHNESS = 0.12; EMISSION = vec3(1.0, 0.05, 0.02) * lamp; }
	else { ALBEDO = mix(vec3(0.62, 0.075, 0.018), vec3(0.030), step(UV.y, 0.06)); ROUGHNESS = 0.34; SPECULAR = 0.45; }
}
