extends Node
## Карта высот без запуска игры: рельеф и дороги строятся, высоты и зоны пишутся в папку --out=…
func _ready() -> void:
	var o := "/tmp"; for a in OS.get_cmdline_user_args(): if a.begins_with("--out="): o = a.substr(6)
	var r := Roads.new(); var t := Terrain.new(); t.generate(r); var f := FileAccess.open(o + "/h.bin", FileAccess.WRITE); f.store_buffer(t.h.to_byte_array()); f.close(); f = FileAccess.open(o + "/zone.bin", FileAccess.WRITE); f.store_buffer(t.zone); f.close()
	print("ВЫСОТЫ ", t.n); OS.kill(OS.get_process_id())
