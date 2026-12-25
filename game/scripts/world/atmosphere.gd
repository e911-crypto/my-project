class_name Atmosphere
## Та же атмосфера, что в shaders/atmosphere.gdshaderinc, для расчёта света Солнца и дымки на процессоре.
const BR := Vector3(5.8e-6, 13.5e-6, 33.1e-6)
const BO := Vector3(0.65e-6, 1.88e-6, 0.085e-6)
const RE := 6.371e6
const SUN := 4.1
static func _chap(X: float, h: float, cz: float) -> float:
	var c := sqrt(X + h)
	if cz >= 0.0: return c / (c * cz + 1.0) * exp(-h)
	var x0 := sqrt(maxf(1.0 - cz * cz, 0.0)) * (X + h); return maxf(2.0 * sqrt(x0) * exp(minf(X - x0, 50.0)) - c / (1.0 - c * cz) * exp(-h), 0.0)
static func trans(alt: float, cz: float, haze: float) -> Vector3:
	var o := (BR + BO) * _chap(RE / 8000.0, alt / 8000.0, cz) * 8000.0 + Vector3.ONE * haze * 1.1 * _chap(RE / 1200.0, alt / 1200.0, cz) * 1200.0; return Vector3(exp(-o.x), exp(-o.y), exp(-o.z))
## Три расчётные длины волн (680, 550, 440 нм) — не три цвета экрана: чувствительность глаза перекрывается, и без пересчёта небо выходит зеленоватым, а Солнце жёлтым
static func rgb(v: Vector3) -> Vector3: return Vector3(v.x * 0.78 + v.y * 0.22, v.y, v.z * 0.94 + v.y * 0.06)
static func _e(v: Vector3) -> Vector3: return Vector3(exp(-v.x), exp(-v.y), exp(-v.z))
static func sky(d: Vector3, s: Vector3, haze: float, y0 := 300.0, n := 12) -> Vector3:
	d.y = maxf(d.y, 0.0); d = d.normalized(); var R := RE + y0; var b := R * d.y; var top := RE + 60000.0; var L := -b + sqrt(maxf(b * b + top * top - R * R, 0.0)); var mu := d.dot(s); var g := 0.76
	var pr := 0.0597 * (1.0 + mu * mu); var pm := 0.1194 * (1.0 - g * g) * (1.0 + mu * mu) / ((2.0 + g * g) * pow(1.0 + g * g - 2.0 * g * mu, 1.5)); var sum := Vector3.ZERO; var od := Vector3.ZERO; var t0 := 0.0
	for i in n:
		var k := (i + 1.0) / n; var t1 := L * k * k; var t := 0.5 * (t0 + t1); var ds := t1 - t0; t0 = t1; var r := sqrt(R * R + t * t + 2.0 * R * t * d.y); var h := r - RE; var cz := (R * s.y + t * mu) / r
		var rr := exp(-h / 8000.0); var rm := exp(-h / 1200.0) * haze; var e := ((BR + BO) * rr + Vector3.ONE * rm * 1.1) * ds; var tv := _e(od + e * 0.5); od += e
		var ts := trans(h, cz, haze); var ms := trans(h + 4000.0, cz * 0.88 + 0.10, haze) * exp(minf(cz - 0.07, 0.0) * 30.0)
		sum += tv * ((BR * rr * pr + Vector3.ONE * rm * pm) * ts + (BR * rr + Vector3.ONE * rm) * ms * 0.052) * ds
	return sum * PI * SUN
## Средняя яркость полусферы с весом косинуса (рассеянная освещённость в единицах движка)
static func diffuse(s: Vector3, haze: float) -> Vector3:
	var o := Vector3.ZERO; var az := atan2(s.x, s.z); var w := 0.0
	for el in [0.12, 0.45, 0.8, 1.2]: for k in 4: var a: float = az + PI * (0.25 + 0.5 * k); var q: float = sin(el) * cos(el); o += sky(Vector3(sin(a) * cos(el), sin(el), cos(a) * cos(el)), s, haze, 300.0, 8) * q; w += q
	return o / w
