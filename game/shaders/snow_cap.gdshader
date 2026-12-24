shader_type spatial;
// Снежные шапки на навесах, изгородях, машинах: есть, только когда снег лежит (snow_state — SnowField)
global uniform vec4 snow_state;
void vertex() { if (snow_state.x < 0.02) VERTEX = vec3(0.0, -1.0, 0.0); }
void fragment() { ALBEDO = vec3(0.86, 0.88, 0.91); ROUGHNESS = 0.8; SPECULAR = 0.25; }
