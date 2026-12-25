class_name GroundMaps
## Карты рельефа для шейдеров: высота, цвет зоны и доля рыхлой породы в узлах сетки 2 м — те же данные, что в сетках Terrain.
## По ним строятся подробный рельеф вблизи (NearRelief) и трава (SteppeGrass); правка рельефа техникой обновляет карты не чаще 4 раз в секунду.

var T: Terrain
var hgt: ImageTexture
var col: ImageTexture
var aux: ImageTexture
var geo: ImageTexture
var img_col: Image
var img_aux: Image
var mats: Array[ShaderMaterial] = []      # материалы местности, которым нужны дымка и отражённый свет
var scan: Array = []      # материалы скальных сканов: им нужен и цвет дымки
var _late := false
var _t := 0.0

func setup(t: Terrain) -> void:
	T = t; var n := T.n
	img_col = Image.create(n, n, false, Image.FORMAT_RGBA8); img_aux = Image.create(n, n, false, Image.FORMAT_RG8)
	for P: Dictionary in T.patches: _patch(P)
	if T.land != null and T.land.rock.size() == n * n:
		var g := PackedByteArray(); g.resize(n * n * 2)
		for k in n * n: g[k * 2] = T.land.rock[k]; g[k * 2 + 1] = T.land.silt[k]
		geo = ImageTexture.create_from_image(Image.create_from_data(n, n, false, Image.FORMAT_RG8, g))
	hgt = ImageTexture.create_from_image(_height()); col = ImageTexture.create_from_image(img_col); aux = ImageTexture.create_from_image(img_aux)
	bind(T.material); mats = [T.material, RockMat.ground_stone()]

func bind(m: ShaderMaterial) -> void:
	m.set_shader_parameter("dg_taps", 6 if RenderingServer.get_video_adapter_type() == RenderingDevice.DEVICE_TYPE_CPU else 1)      # пробы вдоль вытянутого отпечатка — только программному рендеру
	m.set_shader_parameter("lf_hgt", hgt); m.set_shader_parameter("lf_col", col); m.set_shader_parameter("lf_aux", aux)
	if geo != null: m.set_shader_parameter("lf_geo", geo)

func _height() -> Image: return Image.create_from_data(T.n, T.n, false, Image.FORMAT_RF, T.h.to_byte_array())

## Цвет и рыхлость участка сетки → карта (узлы 6 м растягиваются до 2 м так же, как их интерполирует видеокарта)
func _patch(P: Dictionary) -> void:
	var c := Image.create_from_data(P.ni, P.nj, false, Image.FORMAT_RGBAF, (P.cols as PackedColorArray).to_byte_array()); c.convert(Image.FORMAT_RGBA8)
	var a := Image.create_from_data(P.ni, P.nj, false, Image.FORMAT_RGF, (P.uv as PackedVector2Array).to_byte_array()); a.convert(Image.FORMAT_RG8)
	var st: int = P.step; var at := Vector2i(P.i0, P.j0)
	if st > 1:
		c.resize(int(P.ni) * st, int(P.nj) * st, Image.INTERPOLATE_BILINEAR); a.resize(int(P.ni) * st, int(P.nj) * st, Image.INTERPOLATE_BILINEAR)
		at -= Vector2i(st / 2, st / 2)
	img_col.blit_rect(c, Rect2i(Vector2i.ZERO, c.get_size()), at); img_aux.blit_rect(a, Rect2i(Vector2i.ZERO, a.get_size()), at)

func color_at(x: float, z: float) -> Color:
	return img_col.get_pixel(clampi(roundi((x - Layout.WORLD_MIN) / Terrain.RES), 0, T.n - 1), clampi(roundi((z - Layout.WORLD_MIN) / Terrain.RES), 0, T.n - 1))

func touch(P: Dictionary) -> void: _patch(P); _late = true      # участок перестроен
func tick(dt: float) -> void:
	_t += dt
	if not _late or _t < 0.25: return
	_t = 0.0; _late = false; hgt.update(_height()); col.update(img_col); aux.update(img_aux)

## Цвет дальней дымки — как у неба над горизонтом (sky.gdshader), плотность — по погоде, sun — доля солнца 0…1 (EnvironmentCtrl каждый кадр)
func air(hor: Color, dens: float, sun: float) -> void:
	var c := hor.srgb_to_linear(); var h := Vector3(c.r, c.g, c.b)          # небо у горизонта уже посчитано атмосферой (WeatherFront.light)
	for m in mats: m.set_shader_parameter("sun_k", sun)
	for m in [T.material] + scan: m.set_shader_parameter("haze_col", h); m.set_shader_parameter("haze_d", dens)
