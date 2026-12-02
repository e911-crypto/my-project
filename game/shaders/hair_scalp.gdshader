shader_type spatial;
// Короткие волосы на затылке и висках под каской: рисуются на коже черепа (зона scalp и кожа затылка) и на верху шеи.
// Текстура отдельных волосков (tools/heads/nape_hair_tex.py, плитка 4 × 4 см) берётся по развёртке «дуга вокруг головы ×
// высота»; линия роста — плавная кривая (на затылке — на уровне мочек ушей, к ушам поднимается, огибает ухо сзади),
// у кромки волоски редеют поодиночке и просвечивает кожа. Волосы матовые, без запечённого света.
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
uniform vec3 hair_color : source_color = vec3(0.06, 0.045, 0.035);
uniform vec3 skin_color : source_color = vec3(0.75, 0.58, 0.48);
uniform float skin_rough = 0.6;
uniform sampler2D hair_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float line_back = -0.060;    // высота линии роста на середине затылка (оси головы)
uniform float line_rise = 0.058;     // подъём линии к ушам
uniform float a0 = 0.25;             // начало подъёма (угол от середины затылка, рад)
uniform float a1 = 1.2;              // конец подъёма
uniform float a_max = 1.9;           // дальше (лицо, лоб) волос нет
varying vec3 hp;

void vertex() { hp = VERTEX; }

void fragment() {
	float th = atan(hp.x, -hp.z);
	float a = abs(th);
	float line = a > a_max ? 1.0 : line_back + line_rise * smoothstep(a0, a1, a);
	vec2 uv = vec2(th * 0.085 / 0.04, -hp.y / 0.04);                 // дуга (радиус головы ≈ 8,5 см) и высота, в плитках по 4 см
	vec4 t = texture(hair_tex, uv);
	// плотность: выше линии — густо, у линии — отдельные волоски (порог по покрытию волоска)
	float dens = smoothstep(line - 0.003, line + 0.014, hp.y);
	float hair = smoothstep(1.0 - dens, 1.0 - dens + 0.12, t.a) * step(0.02, dens);
	// кожа под волосами темнее (корни и тень от волос); у кромки — лёгкая тень щетины
	vec3 skin = skin_color * (1.0 - 0.35 * dens);
	vec3 hc = hair_color * (0.45 + 1.1 * t.rgb) + vec3(0.01);
	ALBEDO = mix(skin, hc, hair);
	// короткие волосы матовые: блик слабый и широкий (без «хрома»)
	ROUGHNESS = mix(skin_rough, 0.78, hair);
	SPECULAR = mix(0.35, 0.22, hair);
}
