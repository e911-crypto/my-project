class_name SiteCablesPlan
extends RefCounted
## Где какой прибор и откуда он питается (SiteCables — чем рисуется). Схема, ОЦЕНКА:
## КТП-1 → СИП на КПП, РМУ и склад; кабели в земле с пикетами → АЗС, мойка, шиномонтаж;
## КТП-630 → дробильный комплекс и конвейер. Координаты приборов взяты из сценариев, которые их ставят.

const X := Vector3.RIGHT
const Y := Vector3.UP
const Z := Vector3.BACK


static func all(s: SiteCables) -> void:
	_kpp(s)
	_wash(s)
	_tyre(s)
	_fuel(s)
	_rmu(s)
	_store(s)
	_crusher(s)
	_yard(s)
	_trunks(s)
	_ac(s)
	s.flush()


# ---------------------------------------------------------------- КПП
static func _kpp(s: SiteCables) -> void:
	s.area("КПП")
	var c: Vector3 = Vector3(345.0, s.g(345.0, 149.6), 149.6)
	var hx: float = 2.3
	var hz: float = 1.6
	var top_y: float = 2.93
	var B: Array = s.board(c + Vector3(0.85, 1.45, hz), Z, 0.42, 0.58, "ЩР-КПП", 5)
	var up: Vector3 = s.riser(c + Vector3(0.70, 0, hz), Z, 0.024, 0.75)
	s.cab([up, up + Vector3(0, 0.12, 0), B[1] - Vector3(0, 0.10, 0), B[1]], 0.014)
	s.fed("КПП: ввод")
	# вверх под карниз: кондиционер, антенна, прожекторы, камера
	var px: float = 1.20
	s.cab([B[4], B[4] - Vector3(0, 0.07, 0), c + Vector3(px, 1.02, hz + 0.05), c + Vector3(px, 1.12, hz + 0.02)], 0.010, 0.05)
	s.pipe([c + Vector3(px, 1.10, hz + 0.018), c + Vector3(px, 2.66, hz + 0.018), c + Vector3(-hx + 0.03, 2.66, hz + 0.018)], Z)
	s.jbox(c + Vector3(-0.62, 2.66, hz + 0.03), Z, 0.085)
	s.cab([c + Vector3(-0.62, 2.62, hz + 0.05), c + Vector3(-0.62, 2.42, hz + 0.06), c + Vector3(-0.70, 2.30, hz + 0.12), c + Vector3(-0.79, 2.28, hz + 0.20)], 0.008, 0.05)
	s.fed("КПП: кондиционер")
	s.cab([c + Vector3(1.95, 5.5, hz + 0.085), c + Vector3(1.95, 2.72, hz + 0.085), c + Vector3(1.90, 2.62, hz + 0.05), c + Vector3(1.90, 2.56, hz - 0.01)], 0.006, 0.05)
	s.fed("КПП: антенна")
	s.pipe([c + Vector3(-hx - 0.018, 2.66, hz - 0.02), c + Vector3(-hx - 0.018, 2.66, -hz + 0.12)], -X)
	s.jbox(c + Vector3(-hx - 0.03, 2.66, -hz + 0.12), -X, 0.085)
	s.cab([c + Vector3(-hx - 0.05, 2.70, -hz + 0.08), c + Vector3(-hx - 0.06, 2.72, -hz - 0.04), c + Vector3(-hx - 0.16, 2.70, -hz - 0.10)], 0.006, 0.04)
	s.fed("КПП: камера")
	s.pipe([c + Vector3(-hx + 0.06, top_y, -hz - 0.018), c + Vector3(hx - 0.27, top_y, -hz - 0.018)], -Z, 0.010)
	for x: float in [-hx + 0.25, hx - 0.25]:
		s.cab([c + Vector3(x, top_y, -hz - 0.03), c + Vector3(x, top_y - 0.03, -hz - 0.12), c + Vector3(x, top_y + 0.0, -hz - 0.22)], 0.007, 0.04)
		s.fed("КПП: прожектор")
	# шлагбаум: стальная труба от стены по земле в тумбу привода
	var tz: float = s.top(343.6, 147.75)
	var w: Vector3 = Vector3(343.75, 0, 149.6 - hz)
	s.pipe([Vector3(w.x, c.y + 0.62, w.z - 0.02), Vector3(w.x, tz + 0.03, w.z - 0.02), Vector3(w.x, tz + 0.03, 147.62)], -Z, 0.016)
	s.jbox(Vector3(w.x, c.y + 0.66, w.z), -Z, 0.09)
	s.gland(Vector3(w.x, tz + 0.03, 147.60), Z, 0.013)
	s.fed("шлагбаум: привод")
	# турникет: от щита вниз и по плитке к стойке проходной, вверх в ригель
	var ty: float = s.top(345.55, 151.4)
	var q: Vector3 = Vector3(345.06, ty, 151.55)
	s.cab([B[0], B[0] - Vector3(0, 0.20, 0), Vector3(B[0].x, c.y + 0.55, 151.24)], 0.009, 0.05)
	s.pipe([Vector3(B[0].x, c.y + 0.60, 151.22), Vector3(B[0].x, ty + 0.03, 151.22), Vector3(B[0].x, ty + 0.03, 151.56), Vector3(q.x, ty + 0.03, 151.56), Vector3(q.x, ty + 2.35, 151.56)], Z, 0.013)
	s.jbox(Vector3(345.045, ty + 1.05, 151.58), X, 0.075)
	s.fed("турникет")


# ---------------------------------------------------------------- мойка техники
static func _wash(s: SiteCables) -> void:
	s.area("мойка")
	var y: float = s.g(190.0, 42.0) + 0.30
	var B: Array = s.post_board(199.6, 36.75, -Z, "НАСОС МОЙКИ")
	var gy: float = s.top(199.6, 36.9)
	# к двигателю насоса: в полу короткая труба, сальник в торце станции
	s.cab([B[2], Vector3(B[2].x, gy + 0.12, B[2].z), Vector3(199.75, gy + 0.04, 37.1), Vector3(199.75, y + 0.05, 37.6), Vector3(199.75, y + 0.35, 37.86)], 0.017, 0.12)
	s.gland(Vector3(199.75, y + 0.35, 37.90), -Z, 0.017)
	s.fed("мойка: насос")
	# подсветка рамки: труба по торцу стены, два прожектора под кровлей
	var x: float = 197.95
	s.cab([B[3], Vector3(B[3].x, gy + 0.10, B[3].z), Vector3(198.6, gy + 0.03, 35.4), Vector3(x + 0.12, gy + 0.03, 34.9)], 0.011, 0.12)
	s.pipe([Vector3(x, gy + 0.05, 34.98), Vector3(x, y + 7.9, 34.98), Vector3(182.2, y + 7.9, 34.98)], -Z)
	for fx: float in [195.0, 185.0]:
		_flood(s, Vector3(fx, y + 7.72, 34.92), Vector3(0, -0.75, 0.65), Vector3(fx, y + 7.9, 34.97))
		s.fed("мойка: прожектор")


# ---------------------------------------------------------------- шиномонтаж
static func _tyre(s: SiteCables) -> void:
	s.area("шиномонтаж")
	var y: float = s.g(160.0, 43.0) + 0.30
	var f: float = 45.945
	var B: Array = s.board(Vector3(159.21, y + 1.45, f), -Z, 0.38, 0.55, "ЩР-ШМ", 5)
	var up: Vector3 = s.riser(Vector3(159.37, 0, f), -Z, 0.022, 0.80)
	s.cab([up, up + Vector3(0, 0.10, 0), B[0] - Vector3(0, 0.08, 0), B[0]], 0.013, 0.04)
	s.fed("шиномонтаж: ввод")
	s.cab([B[2], Vector3(B[2].x, y + 0.12, B[2].z - 0.02), Vector3(B[2].x, y + 0.02, 45.6)], 0.014, 0.08)
	s.lay([Vector2(B[2].x, 45.6), Vector2(158.6, 43.6)], 0.014, 3)
	s.bridge(Vector2(158.6, 43.5), Vector2(158.6, 40.7))
	s.lay([Vector2(158.6, 40.7), Vector2(158.7, 39.2), Vector2(159.2, 38.9)], 0.014, 4)
	s.cab([Vector3(159.2, y + 0.02, 38.9), Vector3(159.3, y + 0.05, 38.72), Vector3(159.35, y + 0.95, 38.70), Vector3(159.35, y + 1.20, 38.63)], 0.014, 0.08)
	s.gland(Vector3(159.35, y + 1.20, 38.625), Z, 0.014)
	s.fed("шиномонтаж: компрессор")
	s.cab([B[4], B[4] - Vector3(0, 0.06, 0), Vector3(159.45, y + 1.06, f - 0.05), Vector3(159.45, y + 1.2, f - 0.02)], 0.009, 0.04)
	s.pipe([Vector3(159.45, y + 1.15, f - 0.02), Vector3(159.45, y + 2.78, f - 0.02), Vector3(154.2, y + 2.78, f - 0.02)], -Z)
	for x: float in [158.0, 154.4]:
		_flood(s, Vector3(x, y + 2.92, f - 0.16), Vector3(0, -0.6, -0.8), Vector3(x, y + 2.78, f - 0.03))
		s.fed("шиномонтаж: прожектор")


# ---------------------------------------------------------------- АЗС
static func _fuel(s: SiteCables) -> void:
	s.area("АЗС")
	var y: float = s.g(55.0, 8.0)
	var t: float = y + 0.30
	var b: Vector3 = Vector3(36.8, t, -4.2)
	var n: float = b.z - 1.18
	var B: Array = s.board(Vector3(37.2, t + 1.50, n), -Z, 0.50, 0.65, "ЩР-АЗС", 5)
	var up: Vector3 = s.riser(Vector3(37.0, 0, n), -Z, 0.026, 0.80)
	s.cab([up, up + Vector3(0, 0.1, 0), B[3] - Vector3(0, 0.08, 0), B[3]], 0.015, 0.05)
	s.fed("АЗС: операторская")
	# на навес: по торцу будки под кровлю, гофрой на колонну, вверх и по подшивке к светильникам
	s.cab([B[0], B[0] - Vector3(0, 0.08, 0), Vector3(37.66, t + 1.05, n - 0.04), Vector3(37.66, t + 1.2, n - 0.02)], 0.012, 0.05)
	s.pipe([Vector3(37.66, t + 1.15, n - 0.02), Vector3(37.66, t + 2.62, n - 0.02), Vector3(38.36, t + 2.62, n - 0.02)], -Z, 0.015)
	var cx: float = 39.0
	var cz: float = -2.5
	var fx: float = cx - 0.53
	s.sag(Vector3(38.36, t + 2.62, n - 0.02), Vector3(fx - 0.02, t + 2.9, cz - 0.40), 0.10, 0.014)
	s.pipe([Vector3(fx - 0.016, t + 2.85, cz - 0.40), Vector3(fx - 0.016, y + 8.86, cz - 0.40)], -X, 0.015)
	var u: float = y + 8.90
	s.tray(Vector3(fx, u, 3.0), Vector3(68.0, u, 3.0), Y, 0.10, 3, false)
	s.tray(Vector3(fx, u, cz - 0.40), Vector3(fx, u, 3.0), Y, 0.10, 3, false)
	for lx: float in [45.0, 55.0, 65.0]:
		s.pipe([Vector3(lx, u - 0.01, 3.0), Vector3(lx, u - 0.01, 13.0)], -Y, 0.010)
		for lz: float in [3.0, 13.0]:
			s.jbox(Vector3(lx + 0.12, u + 0.012, lz), -Y, 0.08)
			s.fed("АЗС: светильник навеса")
	# колонки: труба по оси островка, взрывозащищённые коробки, стойка аварийного отключения
	var i: float = t + 0.18
	s.pipe([Vector3(53.45, i + 0.035, 8.0), Vector3(54.62, i + 0.035, 8.0)], Y, 0.020)
	s.pipe([Vector3(55.38, i + 0.035, 8.0), Vector3(56.55, i + 0.035, 8.0)], Y, 0.020)
	for px: float in [53.40, 56.60]:
		s.gland(Vector3(px, i + 0.035, 8.0), X if px < 55.0 else -X, 0.018)
		s.fed("АЗС: колонка")
	var e: Vector3 = Vector3(54.62, i, 8.0)
	s._box(s.M.yellow, Vector3(0.10, 1.15, 0.10), e + Vector3(0, 0.575, 0))
	s._box(s.M.red, Vector3(0.16, 0.16, 0.13), e + Vector3(0, 1.20, 0))
	for sd: float in [-1.0, 1.0]:
		s.k._append(s.M.red, MachineKit.tube([e + Vector3(0, 1.20, sd * 0.065), e + Vector3(0, 1.20, sd * 0.095)], 0.034, 20), Transform3D.IDENTITY)
		var pl: Node3D = Kit.plate("АВАРИЙНОЕ ОТКЛЮЧЕНИЕ", 0.30, 0.06, Color(0.93, 0.93, 0.91), Color(0.6, 0.03, 0.03))
		pl.position = e + Vector3(0, 1.36, sd * 0.052)
		pl.rotation.y = 0.0 if sd > 0.0 else PI
		s.add_child(pl)


# ---------------------------------------------------------------- РМУ: щит, лотки, лампы, кран, сварка, компрессор
## Лоток вдоль стен, щитки на колоннах и шнуры кабинетов уже есть в отделке помещения (rmu_shop.scn): здесь — только то, чего в ней нет.
## Места сверены с предметами отделки (tools_py/cabchk.py): ни одна трасса не идёт через окно, шкаф, щит инструмента или вытяжку.
static func _rmu(s: SiteCables) -> void:
	s.area("РМУ")
	var o: Vector3 = Vector3(140.0, s.g(140.0, 98.0), 98.0)
	var x0: float = o.x - 12.94
	var zb: float = o.z + 8.94
	var f: float = o.y + 0.205
	var ty: float = o.y + 5.30                                # дно лотка отделки
	# вводной щит — на свободном простенке за компрессором, лоток от него вверх к магистральному
	var B: Array = s.board(Vector3(x0, f + 1.55, o.z + 8.05), X, 0.60, 0.85, "ЩР-РМУ", 6)
	s.tray(Vector3(x0 + 0.03, f + 2.02, o.z + 8.05), Vector3(x0 + 0.03, ty - 0.03, o.z + 8.05), X, 0.14, 5, false)
	# светильники: подъём от лотка по стене, лёгкий лоток под кровлей поперёк цеха, спуск к каждому блоку питания
	for q: Array in [[-9.5, -9.72], [-3.2, -3.66], [3.1, 3.30], [9.4, 9.60]]:
		var lx: float = o.x + float(q[0])
		var rx: float = o.x + float(q[1])
		var ry: float = o.y + 9.50
		s.pipe([Vector3(rx, ty + 0.05, zb - 0.018), Vector3(rx, ry + 0.02, zb - 0.018), Vector3(rx, ry + 0.02, zb - 0.16)], -Z, 0.014)
		s.tray(Vector3(rx, ry, zb - 0.12), Vector3(rx, ry, o.z - 5.75), Y, 0.08, 2, false)
		for z: float in [-5.2, -2.8, 0.4, 2.8, 5.2, 7.6]:
			s.line(s.M.steel, [Vector3(rx, ry, o.z + z), Vector3(rx, o.y + 10.04, o.z + z)], 0.004, 0.06, 6)
		for z: float in [-5.6, 0.0, 5.6]:
			s.cab([Vector3(rx, ry + 0.02, o.z + z + 0.10), Vector3(lx, ry - 0.10, o.z + z + 0.02), Vector3(lx, o.y + 8.96, o.z + z)], 0.006, 0.08)
			s.fed("РМУ: светильник")
	# щитки колонн: кабель от верха опуска к лотку светильников
	for e: float in [-1.0, 1.0]:
		s.cab([Vector3(o.x, o.y + 6.79, o.z + e * 8.30), Vector3(o.x, o.y + 9.46, o.z + e * 8.30), Vector3(o.x + 0.4, o.y + 9.50, o.z + e * 5.9), Vector3(o.x + 3.26, o.y + 9.52, o.z + e * 5.7)], 0.013, 0.12)
	# кран-балка: рубильник на стене, гирлянда вдоль подкранового пути и по мосту до шкафа тали
	var cx: float = o.x + 1.35
	s.jbox(Vector3(x0, f + 1.95, o.z + 7.24), X, 0.20)
	s.pipe([Vector3(x0 + 0.018, f + 2.05, o.z + 7.24), Vector3(x0 + 0.018, o.y + 7.78, o.z + 7.24)], X, 0.014)
	s.cab([B[1], B[1] - Vector3(0, 0.07, 0), Vector3(x0 + 0.04, f + 0.98, o.z + 7.60), Vector3(x0 + 0.03, f + 1.40, o.z + 7.24), Vector3(x0 + 0.03, f + 1.85, o.z + 7.24)], 0.012, 0.07)
	s.festoon(Vector3(x0 + 0.06, o.y + 7.78, o.z + 7.24), Vector3(cx - 1.02, o.y + 7.78, o.z + 7.24), 14, 0.55)
	s.festoon(Vector3(cx - 0.34, o.y + 8.10, o.z + 7.24), Vector3(cx - 0.34, o.y + 8.10, o.z - 3.0), 10, 0.45)
	s.cab([Vector3(cx - 1.02, o.y + 7.72, o.z + 7.24), Vector3(cx - 0.70, o.y + 7.86, o.z + 7.24), Vector3(cx - 0.34, o.y + 8.06, o.z + 7.22)], 0.012, 0.06)
	s.cab([Vector3(cx - 0.34, o.y + 8.04, o.z - 3.0), Vector3(cx - 0.32, o.y + 7.70, o.z - 3.22), Vector3(cx - 0.14, o.y + 7.46, o.z - 3.22)], 0.012, 0.07)
	s.fed("РМУ: кран-балка")
	# сварочный аппарат: розетка на задней стене за столом, опуск от лотка между вытяжкой и её коробом
	var wx: float = o.x + 1.80
	s.jbox(Vector3(wx, f + 1.35, zb), -Z, 0.17)
	s.pipe([Vector3(wx, f + 1.43, zb - 0.017), Vector3(wx, ty - 0.02, zb - 0.017)], -Z, 0.013)
	s.cab([Vector3(wx, f + 1.27, zb - 0.03), Vector3(wx, f + 0.40, zb - 0.05), Vector3(wx + 0.10, f + 0.05, zb - 0.14), Vector3(o.x + 2.16, f + 0.10, zb - 0.26), Vector3(o.x + 2.16, f + 0.46, zb - 0.45)], 0.012, 0.09)
	s.gland(Vector3(o.x + 2.16, f + 0.46, zb - 0.45), Z, 0.012)
	s.fed("РМУ: сварочный аппарат")
	# компрессор: вдоль стены за ресивером к реле давления
	var kz: float = o.z + 5.80
	s.cab([B[0], B[0] - Vector3(0, 0.10, 0), Vector3(x0 + 0.05, f + 0.72, o.z + 7.5), Vector3(x0 + 0.05, f + 0.72, kz), Vector3(x0 + 0.40, f + 0.95, kz), Vector3(o.x - 12.30, f + 0.97, kz + 0.02), Vector3(o.x - 12.30, f + 1.03, kz + 0.10)], 0.012, 0.06)
	s.fed("РМУ: компрессор")
	# верстаки: опуск между светильниками и часами, коробка, розетки под щитами инструмента
	var vz: float = o.z - 4.10
	s.pipe([Vector3(x0 + 0.016, ty - 0.02, vz), Vector3(x0 + 0.016, f + 3.05, vz), Vector3(x0 + 0.016, f + 3.05, o.z - 4.65), Vector3(x0 + 0.016, f + 1.24, o.z - 4.65)], X, 0.011)
	for e: Array in [[-5.60, -5.34, "a"], [-3.55, -3.96, "b"]]:
		s.pipe([Vector3(x0 + 0.016, f + 1.24, o.z - 4.65), Vector3(x0 + 0.016, f + 1.24, o.z + float(e[0]))], X, 0.010)
		for dz: float in [-0.06, 0.06]:
			s.jbox(Vector3(x0, f + 1.24, o.z + float(e[0]) + dz), X, 0.09)
		s.fed("РМУ: розетки верстака")
	s.cab([Vector3(x0 + 0.03, f + 3.05, vz), Vector3(x0 + 0.05, f + 2.95, o.z - 4.02), Vector3(x0 + 0.05, f + 2.90, o.z - 3.96)], 0.005, 0.04)
	s.cab([Vector3(x0 + 0.03, f + 3.05, o.z - 4.65), Vector3(x0 + 0.05, f + 2.95, o.z - 5.05), Vector3(x0 + 0.05, f + 2.90, o.z - 5.34)], 0.005, 0.04)
	# ванна для мойки деталей: розетка над баком для ветоши, шнур к насосу
	s.pipe([Vector3(x0 + 0.016, ty - 0.02, o.z + 0.34), Vector3(x0 + 0.016, f + 1.38, o.z + 0.34)], X, 0.011)
	s.jbox(Vector3(x0, f + 1.32, o.z + 0.34), X, 0.10)
	s.cab([Vector3(x0 + 0.06, f + 1.30, o.z + 0.34), Vector3(x0 + 0.10, f + 0.90, o.z + 0.32), Vector3(x0 + 0.12, f + 0.42, o.z + 0.30), Vector3(x0 + 0.30, f + 0.44, o.z - 0.08), Vector3(x0 + 0.44, f + 0.48, o.z - 0.25)], 0.006, 0.08)
	s.fed("РМУ: мойка деталей")


# ---------------------------------------------------------------- склад
## Щит, магистральный лоток и вся проводка кабинета кладовщика — в отделке (store_in.scn). Здесь — отводы к светильникам зала и весы.
static func _store(s: SiteCables) -> void:
	s.area("склад")
	var o: Vector3 = Vector3(178.0, s.g(178.0, 100.0), 100.0)
	var f: float = o.y + 0.205
	for x: float in [-12.0, -4.0, 4.0, 12.0]:
		var rx: float = o.x + x + 0.20
		var ry: float = o.y + 6.42
		s.tray(Vector3(rx, ry, o.z + 5.98), Vector3(rx, ry, o.z - 5.35), Y, 0.08, 2, false)
		for z: float in [-4.6, -2.4, 0.3, 2.4, 4.6]:
			s.line(s.M.steel, [Vector3(rx, ry, o.z + z), Vector3(rx, o.y + 8.05 - 0.150 * absf(z), o.z + z)], 0.004, 0.06, 6)
		for z: float in [-5.2, -0.5, 3.5]:
			s.cab([Vector3(rx, ry + 0.02, o.z + z + 0.08), Vector3(rx - 0.18, ry - 0.06, o.z + z + 0.02), Vector3(rx - 0.20, o.y + 6.11, o.z + z)], 0.006, 0.06)
			s.fed("склад: светильник")
	# весы: шнур от стойки в напольном канале к розетке на наружной стене кабинета (между окном выдачи и дверью)
	s.jbox(Vector3(o.x + 9.23, f + 0.38, o.z - 5.80), -X, 0.085)
	s.cab([Vector3(o.x + 8.05, f + 0.93, o.z - 5.885), Vector3(o.x + 8.05, f + 0.60, o.z - 5.865), Vector3(o.x + 8.05, f + 0.05, o.z - 5.865), Vector3(o.x + 8.10, f + 0.012, o.z - 5.80), Vector3(o.x + 8.30, f + 0.012, o.z - 5.80)], 0.004, 0.03)
	s._box(s.M.dark_grey, Vector3(0.90, 0.014, 0.07), Vector3(o.x + 8.72, f + 0.007, o.z - 5.80))
	s.cab([Vector3(o.x + 9.10, f + 0.012, o.z - 5.80), Vector3(o.x + 9.18, f + 0.02, o.z - 5.80), Vector3(o.x + 9.17, f + 0.36, o.z - 5.80)], 0.004, 0.03)
	s.fed("склад: весы")


# ---------------------------------------------------------------- дробильный комплекс
static func _crusher(s: SiteCables) -> void:
	s.area("дробилка")
	var x0: float = CrusherPlant.X0
	var x1: float = CrusherPlant.X1
	var z0: float = CrusherPlant.Z0
	var z1: float = CrusherPlant.Z1
	var g0: float = s.g((x0 + x1) * 0.5, (z0 + z1) * 0.5)
	# три шкафа управления под навесом у восточной стены
	var cx: float = x1 + 0.06
	var G: Array = []
	for i: int in 3:
		G.append(s.board(Vector3(cx, g0 + 1.45, z1 - 2.0 - i * 0.78), X, 0.70, 1.55, ["ПИТАТЕЛЬ", "ДРОБИЛКА", "КОНВЕЙЕР"][i], 5))
	s._box(s.M.steel_light, Vector3(0.95, 0.02, 2.75), Vector3(cx + 0.45, g0 + 2.55, z1 - 2.78), Basis(Vector3.BACK, -0.12))
	for z: float in [z1 - 1.45, z1 - 4.10]:
		s.line(s.M.steel, [Vector3(cx, g0 + 2.15, z), Vector3(cx + 0.80, g0 + 2.48, z)], 0.016)
	# лоток по восточной стене: к вентилятору аспирации и к углу
	var ty: float = g0 + 0.42
	s.tray(Vector3(cx + 0.12, ty, z1 - 1.3), Vector3(cx + 0.12, ty, z0 + 5.6), X, 0.20, 5)
	for i: int in 3:
		for j: int in 2:
			var p: Vector3 = G[i][1 + j * 2]
			s.cab([p, Vector3(p.x, ty + 0.10, p.z), Vector3(cx + 0.12, ty + 0.03, p.z - 0.22)], 0.014, 0.10)
	var v: Vector3 = Vector3(215.4, g0, -259.9)
	s.cab([Vector3(cx + 0.14, ty + 0.03, -258.4), Vector3(cx + 0.9, ty - 0.10, -258.0), Vector3(cx + 1.2, g0 + 0.14, -257.7)], 0.018, 0.2)
	s.lay([Vector2(cx + 1.2, -257.7), Vector2(212.6, -256.9), Vector2(214.7, -257.1)], 0.018, 11)
	s.cab([Vector3(214.7, s.top(214.7, -257.1, 0.4) + 0.02, -257.1), Vector3(214.75, v.y + 0.40, -257.5), Vector3(214.98, v.y + 1.05, -257.85), Vector3(215.10, v.y + 1.30, -257.98)], 0.018, 0.15)
	s.gland(Vector3(215.12, v.y + 1.33, -258.0), Vector3(-0.3, 0, 1.0).normalized(), 0.018)
	s.fed("дробилка: вентилятор")
	# бункер: кабель питателя и прожектора по эстакаде галереи
	var h: Vector3 = Vector3(CrusherPlant.HOP.x, g0, CrusherPlant.HOP.z)
	var post: Array = s.post_board(h.x - 3.9, h.z + 0.6, -X, "ПИТАТЕЛЬ", 0.42, 0.55)
	s.cab([post[2], Vector3(post[2].x + 0.05, s.top(post[2].x, post[2].z) + 0.35, post[2].z), Vector3(h.x - 3.2, h.y + 0.80, h.z + 0.6), Vector3(h.x - 2.62, h.y + 1.30, h.z + 0.6)], 0.016, 0.2)
	s.fed("дробилка: питатель")
	# наружные прожекторы на южной стене
	for x: float in [x0 + 5.5, x0 + 13.0]:
		s.pipe([Vector3(x, g0 + 8.25, z1 + 0.06), Vector3(x, g0 + 8.55, z1 + 0.06), Vector3(x1 - 0.3, g0 + 8.55, z1 + 0.06)] if x > x0 + 10.0 else [Vector3(x, g0 + 8.25, z1 + 0.06), Vector3(x, g0 + 8.62, z1 + 0.06), Vector3(x1 - 0.3, g0 + 8.62, z1 + 0.06)], Z, 0.012)
		s.fed("дробилка: прожектор")
	s.pipe([Vector3(x1 - 0.30, g0 + 8.62, z1 + 0.06), Vector3(x1 - 0.30, g0 + 2.4, z1 + 0.06)], Z, 0.020)
	s.jbox(Vector3(x1 - 0.30, g0 + 2.30, z1 + 0.05), Z, 0.16)


# ---------------------------------------------------------------- шкафы, табло, остановка
static func _yard(s: SiteCables) -> void:
	s.area("двор")
	# распределительные шкафы у зданий: три трубы с кабелями из земли
	for q: Array in [[185.36, 170.2, PI / 2.0], [238.4, 171.6, PI / 2.0], [217.55, 170.0, -PI / 2.0]]:
		var b: Basis = Basis(Vector3.UP, q[2])
		var n: Vector3 = b * Z
		for i: int in 3:
			var c: Vector3 = Vector3(q[0], 0, q[1]) + b * Vector3(-0.16 + i * 0.16, 0, 0)
			var y: float = s.top(c.x + n.x * 0.30, c.z + n.z * 0.30)
			s.pipe([Vector3(c.x, y - 0.15, c.z) + n * 0.045, Vector3(c.x, y + 0.36, c.z) + n * 0.045], n, 0.022)
		s.fed("шкаф распределительный")
	# табло безопасности и остановка: кабель из земли в трубе по стойке
	for q: Array in [[Vector3(188.30, 0, 160.9), 2.0, "табло безопасности"], [Vector3(249.95, 0, 151.20), 2.35, "остановка: светильник"]]:
		var p: Vector3 = q[0]
		var y: float = s.top(p.x, p.z + 0.12)
		s.pipe([Vector3(p.x, y - 0.15, p.z + 0.075), Vector3(p.x, y + q[1], p.z + 0.075)], Z, 0.012)
		s.jbox(Vector3(p.x, y + 0.55, p.z + 0.062), Z, 0.08)
		s.fed(q[2])


# ---------------------------------------------------------------- наружные блоки кондиционеров: кабель питания и дренаж у каждого
static func _ac(s: SiteCables) -> void:
	for t: Transform3D in AcUnits.all:      # кабель, трасса и слив — в самой модели и в AcUnits
		s.fed("кондиционер")


# ---------------------------------------------------------------- кабели в земле: пикеты по трассе
static func _trunks(s: SiteCables) -> void:
	s.area("трассы")
	var E: Array = [
		[Vector2(207.0, 118.0), Vector2(200.6, 36.5), "КАБЕЛЬ 0,4 кВ\nМОЙКА"],
		[Vector2(200.6, 36.5), Vector2(161.0, 46.0), "КАБЕЛЬ 0,4 кВ\nШИНОМОНТАЖ"],
		[Vector2(161.0, 46.0), Vector2(37.5, -6.2), "КАБЕЛЬ 0,4 кВ\nАЗС"],
		[Vector2(258.0, -263.5), Vector2(210.0, -254.0), "КАБЕЛЬ 0,4 кВ\nДРОБИЛКА"],
		[Vector2(210.0, -254.0), Vector2(198.0, -202.6), "КАБЕЛЬ 0,4 кВ\nПИТАТЕЛЬ"]]
	for e: Array in E:
		var P: Array = route(s, e[0], e[1])
		if P.is_empty():
			s.report.append("трасса %s: пути нет" % str(e[2]).replace("\n", " "))
			continue
		s.buried(P, e[2])


## Трасса в земле в обход дорог и построек: сетка 4 м, дорогу — только поперёк и в самом узком месте
static func route(s: SiteCables, a: Vector2, b: Vector2) -> Array:
	var C: float = 4.0
	var lo: Vector2 = a.min(b) - Vector2(48, 48)
	var hi: Vector2 = a.max(b) + Vector2(48, 48)
	var nx: int = int((hi.x - lo.x) / C) + 1
	var nz: int = int((hi.y - lo.y) / C) + 1
	var A: AStarGrid2D = AStarGrid2D.new()
	A.region = Rect2i(0, 0, nx, nz)
	A.cell_size = Vector2(C, C)
	A.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_NEVER
	A.default_compute_heuristic = AStarGrid2D.HEURISTIC_MANHATTAN
	A.default_estimate_heuristic = AStarGrid2D.HEURISTIC_MANHATTAN
	A.update()
	var sp: PhysicsDirectSpaceState3D = s.get_world_3d().direct_space_state
	for j: int in nz:
		for i: int in nx:
			var p: Vector2 = lo + Vector2(i, j) * C
			if s.T.zone_at(p.x, p.y) == 3:
				A.set_point_weight_scale(Vector2i(i, j), 9.0)
			elif p.distance_to(a) > 8.0 and p.distance_to(b) > 8.0:
				var y: float = s.g(p.x, p.y)
				var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(Vector3(p.x, y + 12.0, p.y), Vector3(p.x, y + 0.9, p.y))
				if not sp.intersect_ray(q).is_empty():
					A.set_point_solid(Vector2i(i, j), true)
	var ia: Vector2i = Vector2i(((a - lo) / C).round())
	var ib: Vector2i = Vector2i(((b - lo) / C).round())
	var I: Array[Vector2i] = A.get_id_path(ia, ib)
	if I.is_empty():
		return []
	var P: Array = [a]
	for i: int in range(1, I.size() - 1):
		if I[i] - I[i - 1] != I[i + 1] - I[i]:
			P.append(lo + Vector2(I[i]) * C)
	P.append(b)
	return P


## Небольшой светодиодный прожектор на скобе с кабелем до коробки
static func _flood(s: SiteCables, p: Vector3, d: Vector3, from: Vector3) -> void:
	var z: Vector3 = d.normalized()
	var x: Vector3 = Vector3.UP.cross(z).normalized()
	var B: Basis = Basis(x, z.cross(x), z)
	s._box(s.M.black_paint, Vector3(0.30, 0.22, 0.045), p, B)
	s._box(s.M.white, Vector3(0.26, 0.18, 0.006), p + z * 0.024, B)
	for i: int in 7:
		s._box(s.M.black_paint, Vector3(0.006, 0.20, 0.03), p - z * 0.035 + x * (-0.12 + i * 0.04), B)
	for e: float in [-1.0, 1.0]:
		s.line(s.M.steel, [p + x * e * 0.16, from + x * e * 0.16], 0.007, 0.03)
	s.cab([p - z * 0.05, p - z * 0.10 - Vector3(0, 0.04, 0), from + Vector3(0, -0.04, 0), from], 0.006, 0.04)
