extends SceneTree
# Точки мира и высоты — чтобы ставить камеру
func _initialize() -> void:
	var N: Dictionary = Layout.nodes(); for k: String in N: print(k, " ", (N[k] as Vector3).round())
	var F: Dictionary = Layout.faces(); for k: String in F: print(k, " E ", F[k].E.round(), " Q ", F[k].Q.round(), " f ", F[k].f)
	quit()
