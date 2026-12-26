extends RefCounted
## run cabset.gd <яркость> — включить дневной свет салонов на замороженном сервере
static func run(m: Node, args: PackedStringArray) -> void:
	var L: float = m.env_ctrl.lum_now
	for c: CabinLight in CabinLight.all:
		c.visible = true
		for o: OmniLight3D in c._om:
			o.light_energy = L * float(args[0])
	print("СВЕТ САЛОНОВ ", CabinLight.all.size(), " улица ", snappedf(L, 0.001), " солнце ", m.env_ctrl.sun.light_energy, " выдержка ", m.env_ctrl.env.tonemap_exposure, " в кабине ", m.env_ctrl._cabin, " × ", args[0])
