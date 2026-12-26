// Снег на технике: лежит на всём, что смотрит вверх, рваным краем; в метель налипает на наветренные борта; над горячим двигателем тает.
// Толщину ведёт MachineSnow (scripts/world/machine_snow.gd). Подключать после rain_film.gdshaderinc (rf_n).
instance uniform float snow_on : instance_index(13) = 0.0;               // слой на машине, м
instance uniform vec4 snow_hot : instance_index(14) = vec4(0.0);         // горячее место в осях детали: центр и радиус, м
instance uniform vec4 snow_side : instance_index(15) = vec4(0.0);        // xyz — откуда метёт (мир), w — налипло на борта 0…1
// q — точка в осях мира, но от начала машины; g — нормаль мира; e — до острой кромки, м. Возвращает покрытие 0…1
float ms_snow(vec3 lp, vec3 q, vec3 g, float e, float px, inout vec3 al, inout float r, inout float me, inout float s, inout vec3 nw) {
	if (snow_on < 0.0005 && snow_side.w < 0.01) return 0.0;
	vec2 u = q.xz; float a = rf_n(u * 1.7 + q.y), b = rf_n(u * 7.3 + 5.0), c = rf_n(u * 29.0 + q.y * 11.0);
	float n = a * 0.45 + b * 0.35 + c * 0.20, hot = 1.0; if (snow_hot.w > 0.01) hot = smoothstep(0.72, 1.18, length(lp - snow_hot.xyz) / snow_hot.w + (n - 0.5) * 0.7);
	float t = snow_on * hot * (0.55 + 0.9 * n) * smoothstep(-0.004, 0.020, e + (b - 0.5) * 0.012);      // у кромки слой тоньше: сдувает и осыпается
	float cv = smoothstep(0.46, 0.80, g.y + (n - 0.5) * 0.45) * smoothstep(0.0015, 0.0085, t);
	float sd = 0.0; if (snow_side.w > 0.01) { vec2 v = vec2(g.y > 0.9 ? 0.0 : q.x + q.z, q.y); float m = rf_n(v * 1.3 + 9.0) * 0.5 + rf_n(v * 5.1) * 0.3 + rf_n(v * 23.0) * 0.2; sd = snow_side.w * smoothstep(0.25, 0.9, dot(g, snow_side.xyz)) * smoothstep(0.62, 0.42, m) * hot; }
	cv = max(cv, sd * 0.92); if (cv < 0.003) return 0.0;
	float fn = 1.0 - smoothstep(0.004, 0.03, px); vec2 h = vec2(rf_n((u + vec2(0.03, 0.0)) * 7.3 + 5.0) - b, rf_n((u + vec2(0.0, 0.03)) * 7.3 + 5.0) - b) * 0.55 + vec2(rf_n((u + vec2(0.008, 0.0)) * 29.0 + q.y * 11.0) - c, rf_n((u + vec2(0.0, 0.008)) * 29.0 + q.y * 11.0) - c) * 0.40;
	nw = normalize(mix(nw, normalize(g + vec3(-h.x, 0.25, -h.y) * fn), cv)); al = mix(al, mix(vec3(0.80, 0.82, 0.85), vec3(0.87, 0.88, 0.90), a) * (0.94 + 0.10 * c * fn), cv); r = mix(r, 0.86, cv); me *= 1.0 - cv; s = mix(s, 0.25, cv);
	return cv;
}
