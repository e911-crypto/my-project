class_name VegWater
extends RefCounted
## Зелень по запасу влаги в почве: дождь и талая вода пополняют корневой слой, жара, солнце и ветер расходуют. Весной влаги много — степь зелёная; летом слой высыхает — трава выгорает;
## после дождя в тёплое время трава через дни снова зеленеет, а сам дождь сразу смывает пыль и делает зелень темнее и сочнее. ОЦЕНКА: слой 60 мм, отрастание ≈ 4 суток, увядание ≈ 12 суток.
const CAP := 60.0
const CLIM := [[0, 26.0], [80, 52.0], [110, 56.0], [140, 42.0], [170, 22.0], [210, 10.0], [250, 9.0], [290, 18.0], [320, 27.0], [366, 26.0]]      # обычный запас по дням года, мм
const GREEN := Color(0.355, 0.485, 0.190); const STRAW := Color(0.70, 0.61, 0.39)
static var w := -1.0           ## запас влаги, мм
static var g := 0.5            ## зелёность травостоя 0…1
static var fresh := 0.0        ## мокрая, отмытая листва 0…1
static func clim(d: float) -> float:
	for i in CLIM.size() - 1: if d <= CLIM[i + 1][0]: return lerpf(CLIM[i][1], CLIM[i + 1][1], (d - CLIM[i][0]) / float(CLIM[i + 1][0] - CLIM[i][0]))
	return 26.0
static func want(m: float) -> float: return smoothstep(0.12, 0.72, m / CAP)
static func grow(d: float) -> float: return smoothstep(92.0, 118.0, d) * (1.0 - smoothstep(268.0, 300.0, d))      # пора роста
static func jump(d: float, wet := 0.0) -> void:      # сразу установившееся состояние; wet — недавний дождь
	w = clampf(clim(d) + 30.0 * wet, 0.0, CAP); g = lerpf(want(clim(d)), want(w), 0.75); fresh = wet; push()
## h — прошло часов, rain — мм/ч, sun — солнце 0…1, v — ветер м/с, melt — талая вода, мм/ч
static func step(d: float, h: float, rain: float, t: float, sun: float, v: float, melt := 0.0) -> void:
	if w < 0.0: jump(d)
	if h <= 0.0: return
	var et := maxf(t + 4.0, 0.0) * (0.10 + 0.32 * sun) * (0.75 + 0.05 * minf(v, 10.0)) / 24.0      # испарение, мм/ч: +20°, солнце, 3 м/с ≈ 0,4
	w = clampf(w + (minf(rain, 18.0) * 0.85 + melt) * h - et * (0.12 + 0.88 * w / CAP) * h, 0.0, CAP); var q := want(w); g += (q - g) * (1.0 - exp(-h / (24.0 * (4.0 if q > g else 12.0))))
	fresh = clampf(fresh + (1.6 * smoothstep(0.05, 2.0, rain) - 0.10 * (0.3 + sun) * (1.0 + 0.1 * v)) * h, 0.0, 1.0); push()
static func color(d: float, base: Color) -> Color:
	var k := g - want(clim(d)); var c := base.lerp(GREEN, clampf(k * 1.15, 0.0, 0.85) * grow(d)) if k > 0.0 else base.lerp(STRAW, clampf(-k, 0.0, 0.6) * grow(d)); return c.lerp(GREEN, 0.22 * fresh * grow(d))
static func push() -> void: RenderingServer.global_shader_parameter_set("veg_wet", Vector2(g, fresh))
static func state() -> Array: return [w, g, fresh]
static func restore(a: Array) -> void: if a.size() == 3: w = a[0]; g = a[1]; fresh = a[2]; push()
