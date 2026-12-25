shader_type spatial;
// Глаз зверька: тёмная радужка под влажной роговицей; отражает комнату и лампы
render_mode diffuse_burley, specular_schlick_ggx, ambient_light_disabled;      // клетка всегда в комнате: карта неба движка давала белёсый, «слепой» глаз. Блики — от настоящих ламп
varying vec3 on;
void vertex() { on = NORMAL; }
void fragment() {
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0); ALBEDO = mix(vec3(0.010, 0.005, 0.0035), vec3(0.030, 0.016, 0.011), f); ROUGHNESS = 0.045; SPECULAR = 0.62; 
}
