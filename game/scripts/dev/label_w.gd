extends SceneTree
## Проверка: ширина надписи по шрифту и по готовой сетке Label3D должны совпасть
func _initialize() -> void:
	for q: Array in [["ОБОГАТИТЕЛЬНАЯ ФАБРИКА № 3", 160, 46.0], ["ОСТОРОЖНО!\nГРУЗ НАТЯЖКИ", 64, 1.0], ["КОНВЕЙЕРНЫЕ ВЕСЫ", 64, 0.5]]:
		var L := Label3D.new(); L.text = q[0]; L.font_size = q[1]; L.outline_size = 0; root.add_child(L); L.pixel_size = 0.004; var a0 := L.get_aabb().size.x
		var f: Font = ThemeDB.fallback_font; var px := f.get_multiline_string_size(L.text, HORIZONTAL_ALIGNMENT_CENTER, -1, L.font_size).x; L.pixel_size = q[2] / maxf(px, 8.0)
		await process_frame; await process_frame; print(q[0].replace("\n", " "), ": сразу ", a0, " м; нужно ", q[2], " м, вышло ", snappedf(L.get_aabb().size.x, 0.001), " м")
	quit()
