extends SceneTree
## Сверка текстур собранных помещений: сцена собрана раньше импорта картинок — ссылки на них пустые. Проверяет каждую сцену по описанию материалов
## (<имя>.json из упаковки) и с ключом fix дописывает недостающие. -s scripts/dev/room_tex.gd -- [fix] <имя>=<путь к .json> …
func _init() -> void: _go.call_deferred()
func mats(n: Node, out: Dictionary) -> void:
	if n is MeshInstance3D and n.mesh != null:
		for i in n.mesh.get_surface_count():
			for m in [n.mesh.surface_get_material(i), n.get_surface_override_material(i), n.material_override]: if m is ShaderMaterial: out[m] = true
	for c in n.get_children(): mats(c, out)
func _go() -> void:
	await process_frame
	var fix := false; var left := 0
	for a in OS.get_cmdline_user_args():
		if a == "fix": fix = true; continue
		var nm := a.get_slice("=", 0); var js: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a.get_slice("=", 1))).mats; var pt := "res://assets/rooms/" + nm + ".scn"
		var ps: PackedScene = load(pt); var root3 := ps.instantiate(); var ms := {}; mats(root3, ms); var need := 0; var miss := {}; var done := 0; var unk := {}
		for m: ShaderMaterial in ms:
			var d: Variant = js.get(m.resource_name)
			if d == null: unk[m.resource_name] = 1; continue
			if d.has("glass"): continue
			for q in [["d", "t_d"], ["n", "t_n"], ["q", "t_q"]]:
				if not d.has(q[0]): continue
				need += 1
				if m.get_shader_parameter(q[1]) is Texture2D: continue
				miss[str(d[q[0]]).get_file()] = 1; var t: Texture2D = load(d[q[0]])
				if t == null: left += 1; print("  нет картинки ", d[q[0]])
				elif fix: m.set_shader_parameter(q[1], t); done += 1
				else: left += 1
		print(nm, ": материалов ", ms.size(), ", текстур нужно ", need, ", не хватало ", miss.size(), " ", miss.keys(), ", вписано ", done, ", без описания ", unk.keys())
		root3.free()
		if fix and done > 0:
			var tmp := "res://assets/rooms/" + nm + ".new.scn"; var er := ResourceSaver.save(ps, tmp, ResourceSaver.FLAG_COMPRESS)
			if er == OK: DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp), ProjectSettings.globalize_path(pt))
			print("  сохранено, код ", er)
	print("ОСТАЛОСЬ БЕЗ ТЕКСТУР ", left); quit(mini(left, 100))
