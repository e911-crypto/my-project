class_name WheelTest
extends RefCounted
## Колёса и камни без картинки (mini_world --what=wheel --full=1): совпадение счёта камней, ход колёс и кузова на дороге с камнями и без, след наезда, сохранение, время шага
static func run(m) -> void:
	var ss := StoneSense.get_me(); var tree: SceneTree = m.get_tree(); if ss == null: print("КОЛЕСО: нет StoneSense"); return
	if m.arg("vm") != "": ss._vm = FileAccess.get_file_as_bytes(m.arg("vm")); print("карта густоты ", ss._vm.size())
	var a: PackedStringArray = m.arg("at", "0,0,90").split(","); var x0 := float(a[0]); var z0 := float(a[1]); var yaw := deg_to_rad(float(a[2])); var dir := Vector3(sin(yaw), 0, cos(yaw)); var len_ := float(m.arg("len", "40"))
	var t0 := Time.get_ticks_usec(); var all: Array[StoneSense.Stone] = []; ss.query(x0 - 2, z0 - 2, x0 + 2, z0 + 2, all); print("КАМНИ на 16 м² у точки: ", all.size(), ", мкс ", Time.get_ticks_usec() - t0, ", по слоям ", [0, 1, 2, 3].map(func(q): return all.filter(func(s): return s.l.q == q).size()), " край дороги ", ss.R.side.sd_at(x0, z0))
	for s in all.slice(0, 5): print("   слой ", s.l.q, " место ", s.p, " поперечник ", snappedf(s.d, 0.001), " высота ", snappedf(s.hs, 0.001), " кг ", snappedf(s.kg, 0.001))
	for kd: String in m.arg("kinds", "uaz,hilux,paz,kamaz_bus,grader,loader").split(","):
		for v: String in m.arg("v", "3,11").split(","):
			for pass_ in 2:      # 0 — по нетронутым камням, 1 — вторым проходом по своему следу
				var sp: Dictionary = {}; for f: Dictionary in Fleet.LIST: if f.kind == kd and sp.is_empty(): sp = Fleet.spec(f)
				var A := AuxVehicle.create(sp); m.add_child(A); A.set_physics_process(false); A.set_meta("bodylog", 1); A.place(Vector3(x0, 0, z0), yaw); A.base_xf = A.global_transform; A._bd_log = -1e9; var V := float(v); var dt := 1.0 / 60.0; var n := int(len_ / V / dt); var hw := 0.0; var hb := 0.0; var pr := 0.0; var rr := 0.0; var us := 0; var c := 0; var jm := 0.0; var h0 := ss.n_hit; var wy := []; var lift := 0.0
				for i in n:
					var p := Vector3(x0, 0, z0) + dir * V * dt * i; t0 = Time.get_ticks_usec(); A._pose(p, yaw); A._body_dyn(dt); us += Time.get_ticks_usec() - t0
					if i * dt < 1.0 or A.feel == null or not A.feel.ok: continue
					c += 1; var q := A.feel.w[0]; var e := q.y - q.R - q.g; hw += e * e; hb += pow(A.feel.rel.origin.y, 2.0); pr = maxf(pr, absf(A.feel.p - A.base_xf.basis.get_euler().x)); rr = maxf(rr, absf(A.feel.r - A.base_xf.basis.get_euler(EULER_ORDER_YXZ).z)); jm = maxf(jm, A.feel.jolt); lift = maxf(lift, absf(e))
				print("КОЛЕСО %-9s %4.1f м/с проход %d: камней под колёсами %4d, ход колеса СКО %.1f мм, наибольший %.1f мм, кузов СКО %.1f мм, тангаж до %.2f°, крен до %.2f°, ускорение кузова до %.2f м/с², шаг %d мкс" % [kd, V, pass_, ss.n_hit - h0, sqrt(hw / maxi(1, c)) * 1000.0, lift * 1000.0, sqrt(hb / maxi(1, c)) * 1000.0, rad_to_deg(pr), rad_to_deg(rr), jm, us / maxi(1, n)])
				A.free()
			z0 += float(m.arg("dz", "0.0")); x0 += float(m.arg("dx", "0.0"))
	print("ИТОГ наездов ", ss.n_hit, ", вдавлено ", ss.n_press, ", выбито ", ss.n_kick, ", раздавлено ", ss.n_crush, ", передано глыб ", ss.n_give, ", в полёте ", ss.fly.size(), ", участков с памятью ", ss.lay.map(func(L): return L.own.size()))
	for i in 240: ss._physics_process(1.0 / 60.0)
	var D := ss.to_dict(); var s0 := D.keys().map(func(q): return D[q][0].size() / 3); ss.from_dict(D); var D2 := ss.to_dict(); print("СОХРАНЕНИЕ камней по слоям ", s0, " → ", D2.keys().map(func(q): return D2[q][0].size() / 3), " упали, лежат на новом месте: ", ss.lay.map(func(L): return L.moved.size()))
	await tree.process_frame
