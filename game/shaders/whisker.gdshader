shader_type spatial;
// Усы: тонкая упругая лента всегда лицом к камере, на кончике сходит на нет
render_mode cull_disabled, shadows_disabled;
uniform float half_w = 0.000062;      // полутолщина у корня, м
varying float tt;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, T = normalize(mat3(MODEL_MATRIX) * TANGENT), V = CAMERA_POSITION_WORLD - w; float s = sign(dot(BINORMAL, cross(NORMAL, TANGENT))), px = length(V) * 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y), h = max(half_w * (1.0 - 0.85 * UV.x), px * 0.32);
	w += normalize(cross(T, V)) * s * h; VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz; tt = UV.x;
}
void fragment() { ALBEDO = pow(COLOR.rgb, vec3(2.2)); ROUGHNESS = 0.35; SPECULAR = 0.5; BACKLIGHT = ALBEDO * 0.5; }
