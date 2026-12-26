extends RefCounted
## run cabgain.gd <яркость> — подбор дневного света в салонах на работающем сервере
static func run(_m, args) -> void:
	for c: CabinLight in CabinLight.all:
		c.gain = float(args[0])
		c._t = 0.0
	print("СВЕТ САЛОНОВ ", CabinLight.all.size(), " × ", args[0])
