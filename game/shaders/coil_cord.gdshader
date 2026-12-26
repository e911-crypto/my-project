shader_type spatial;
// Витой шнур тангенты: концы закреплены (гнездо рации x −0.061, тангента x −0.150), середина отклоняется
uniform vec3 sway = vec3(0.0);      // отклонение середины, м
void vertex() {
	float t = clamp((-0.061 - VERTEX.x) / 0.089, 0.0, 1.0);
	float w = sin(t * PI);
	VERTEX.x += sway.x * w * 0.5;
	VERTEX.z += sway.z * w;
	VERTEX.y += (sway.y + dot(sway.xz, sway.xz) * 4.0) * w;
}
void fragment() {
	ALBEDO = vec3(0.018, 0.018, 0.019);
	ROUGHNESS = 0.52;
	SPECULAR = 0.4;
}
