extends SceneTree
func _init():
	var cam := Vector3(169.48, 1.85, 165.14)
	for p in ["abk_1w","abk_c","abk_1e","abk_2w","abk_2e"]:
		var sc: Node3D = (load("res://assets/rooms/%s.scn" % p) as PackedScene).instantiate(); var n := 0; var L := []
		for z in sc.get_meta("zones"):
			var b: Array = z.box; var s := Vector3(b[3]-b[0], b[4]-b[1], b[5]-b[2]); var cl: bool = z.get("closed", false); var skip: bool = cl or s.x*s.z < 12.0
			if not skip: n += 1; L.append("%s %.0f м² y %.1f" % [z.get("name", "?"), s.x*s.z, b[1]])
		print(p, " зон ", sc.get_meta("zones").size(), " к съёмке ", n, " ", L); sc.free()
	quit()
