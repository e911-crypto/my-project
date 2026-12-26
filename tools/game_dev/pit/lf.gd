extends RefCounted
static func run(m, a) -> void:
	var l: LeafFall = LeafFall.me; print("== листья: всего ", l.total(), " день ", l.doy, " сейчас ", LeafFall.me._day(), " дата ", G.date(), " видимость ", l.get_children().map(func(c: Node) -> bool: return c.visible if c is Node3D else false))
