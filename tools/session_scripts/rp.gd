extends SceneTree
func _init():
	for t in [0.3, 0.35, 0.4, 0.45]: print("RAMP ", t, " ", Layout.ramp_point(t))
	quit()
