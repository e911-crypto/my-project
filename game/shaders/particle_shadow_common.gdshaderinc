// Тень мелкой частицы: та же частица, спроецированная на землю вдоль солнца. Умножает уже нарисованную землю:
// на солнце темнит на psh_k, в тени здания или машины (ATTENUATION = 0) не меняет ничего. Трафарет — чтобы
// перекрывающиеся грани одной частицы и соседние частицы не темнили точку дважды.
uniform float psh_k = 0.55;

void fragment() {
#ifdef PSH_CUT
	if (texture(tx_d, UV).a < 0.4) discard;
#endif
	ALBEDO = vec3(1.0); EMISSION = vec3(1.0); ROUGHNESS = 1.0; SPECULAR = 0.0;
	NORMAL = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

void light() {
	if (LIGHT_IS_DIRECTIONAL) DIFFUSE_LIGHT -= vec3(psh_k * ATTENUATION * clamp(dot(LIGHT_COLOR, vec3(0.3333)) / PI, 0.0, 1.0));
}
