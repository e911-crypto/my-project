class_name SnapSettle
extends RefCounted
## Снимок остановленного мира: погода включена мгновенно, а вода, грязь и сырость в игре копятся по времени. Здесь они проживают
## нужные минуты: лужи и колеи наполняются, шины и краска мокнут (замечание заказчика к кадру 111: «даже шины тут сухие»).

static func run(m: Node, weather: String, cam: Vector3) -> void:
	var gs: GroundState = GroundState.get_me()
	var e: Node = m.env_ctrl
	e.weather = weather
	e.ground_wet = maxf(0.0, e.wet_fixed) if e.wet_fixed >= 0.0 else e.ground_wet
	if gs != null:
		gs.want(cam, 128.0)
		var t0: int = Time.get_ticks_msec()
		while Time.get_ticks_msec() - t0 < 12000:      # чаши рельефа вокруг камеры считаются в другом потоке
			gs._pump()
			if gs._task < 0 and gs._res.is_empty() and Time.get_ticks_msec() - t0 > 400:
				break
			await m.get_tree().process_frame
		gs.step(0.1)
		gs._dirty = true
		gs._window(cam)
		RenderingServer.global_shader_parameter_set("ground_pond", gs.pond)
	var wet: bool = weather in ["rain", "storm"]
	var n: int = 0
	for v: Node in m.vehicles:
		if not is_instance_valid(v):
			continue
		var so: Soiling = v.get_node_or_null("Soiling")
		if so != null:
			for i: int in (30 if wet else 60):
				so._water(60.0, MachineTracks.wet_at(v.global_position), 1.0 if wet else 0.0, e)
			if wet:
				so.wet = maxf(so.wet, 0.85)
				so.mud = maxf(so.mud, 0.80)
				so.groove = maxf(so.groove, 0.85)
				so.wash = maxf(so.wash, 0.55)
			so._push()
			n += 1
		var md: MachineDirt = v.get_node_or_null("MachineDirt")
		if md != null:
			for i: int in (20 if wet else 60):
				md.step(60.0)
			if wet:
				md.cake = maxf(md.cake, 0.95)
			md._push()
			n += 1
	print("ВОДА: лужи ", snappedf(gs.pond * 1000.0, 1.0) if gs != null else 0.0, " мм в колеях, сырость ", snappedf(e.ground_wet, 0.01), ", намочено или просушено машин ", n)
