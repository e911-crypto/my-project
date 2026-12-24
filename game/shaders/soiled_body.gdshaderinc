#include "res://shaders/soil.gdshaderinc"
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform float rough = 0.6; uniform float metal = 0.0; uniform float spec = 0.5; uniform float wheel = 0.0;
uniform vec3 emit : source_color = vec3(0.0);
varying vec3 mp; varying vec3 mn; varying flat vec3 dnw;
void vertex() { mp = VERTEX + part_org; mn = NORMAL; dnw = transpose(mat3(MODEL_MATRIX)) * vec3(0.0, -1.0, 0.0); }
void fragment() {
	vec3 a = albedo.rgb * texture(albedo_tex, UV).rgb; float r = rough; float me = metal; float s = spec; float c; float m; float g;
	vec3 n = normalize(mn) * (FRONT_FACING ? 1.0 : -1.0);
	if (wheel > 0.5) soil_wheel(mp, 0.0, 0.0, c, m, g); else soil_hull(mp, n, c, m, g);
	soil_mix(c, m, g, a, r, me, s);
	if (wheel > 0.5) { vec3 wg; float ww; soil_water(mp, dnw, 0.0, 0.0, c, m, a, r, me, s, wg, ww); NORMAL = normalize(NORMAL - (VIEW_MATRIX * MODEL_MATRIX * vec4(wg, 0.0)).xyz); }
#ifdef COAT
	CLEARCOAT = 0.5 * (1.0 - c) * (1.0 - c) * (1.0 - m); CLEARCOAT_ROUGHNESS = 0.22;
#endif
#ifdef GLASS
	ALPHA = mix(albedo.a, 0.92, clamp(c * 0.75 + m, 0.0, 1.0));
#endif
	ALBEDO = a; ROUGHNESS = r; METALLIC = me; SPECULAR = s; EMISSION = emit * (1.0 - 0.8 * c);
}
