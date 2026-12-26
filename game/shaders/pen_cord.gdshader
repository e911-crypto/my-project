shader_type spatial;
// Шнурок ручки: сетка — трубка с долей длины в UV.x, форму задают точки, которые считает cab_phys.gd
uniform vec3 pts[16];
uniform float r = 0.0009;
vec3 at(float u) {
	int i = clamp(int(u), 0, 14);
	float t = u - float(i);
	vec3 a = pts[max(i - 1, 0)];
	vec3 b = pts[i];
	vec3 c = pts[i + 1];
	vec3 d = pts[min(i + 2, 15)];
	return 0.5 * (2.0 * b + (c - a) * t + (2.0 * a - 5.0 * b + 4.0 * c - d) * t * t + (3.0 * b - a - 3.0 * c + d) * t * t * t);
}
void vertex() {
	float u = UV.x * 14.999;
	vec3 p = at(u);
	vec3 t = normalize(at(min(u + 0.05, 14.9995)) - at(max(u - 0.05, 0.0)) + vec3(1e-7, 0.0, 0.0));
	vec3 a = normalize(cross(t, abs(t.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
	vec3 n = a * VERTEX.x + cross(a, t) * VERTEX.y;
	VERTEX = p + n * r * (1.0 + 0.10 * sin(u * 60.0 + UV.y * TAU));      // свивка
	NORMAL = n;
}
void fragment() {
	ALBEDO = vec3(0.36, 0.33, 0.27);
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
}
