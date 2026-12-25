class_name WorldOccluders
extends Node3D
## Отсев заслонённого: стены, перекрытия и крыши зданий и грубый рельеф складываются в заслонки, и движок не рисует то, что целиком
## стоит за ними (улицу и карьер — из помещений, комнаты — с улицы, забой — из-за отвала). Подвижное и просвечивающее в заслонки не входит.
const CELL := 160.0; const AREA := 1.2          # клетка сборки, м; наименьшая грань, м²
static var me: WorldOccluders = null
static var _sc := {}
var stat := {"faces": 0, "cells": 0, "ms": 0}

static func ensure(world: Node3D) -> void:
	if me != null and is_instance_valid(me): return
	me = WorldOccluders.new(); me.name = "WorldOccluders"; world.add_child(me); me.build(world)

## 0 — просвечивает, 1 — глухая с одной стороны, 2 — глухая с двух сторон
static func solid(mt: Material) -> int:
	if mt == null: return 1
	if _sc.has(mt): return _sc[mt]
	var r := 0
	if mt is BaseMaterial3D: r = 0 if mt.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or mt.cull_mode == BaseMaterial3D.CULL_FRONT else (2 if mt.cull_mode == BaseMaterial3D.CULL_DISABLED else 1)
	elif mt is ShaderMaterial and mt.shader != null:
		var c: String = RenderingServer.shader_get_code(mt.shader.get_rid()); if c.is_empty(): c = mt.shader.code
		var o := PackedStringArray()
		for l in c.split("\n"): o.append(l.get_slice("//", 0))
		c = "\n".join(o); r = 0 if c.contains("ALPHA") or c.contains("discard") or c.contains("blend_") or c.contains("cull_front") else (2 if c.contains("cull_disabled") else 1)
	_sc[mt] = r; return r

## Глухие грани не мельче заданной площади в мировых осях; q = [вершины, номера, место, с двух сторон]
static func faces(q: Array, area: float) -> PackedVector3Array:
	var v: PackedVector3Array = q[0]; var x: Transform3D = q[2]; var ix := PackedInt32Array(); if q[1] != null: ix = q[1]
	var w: PackedVector3Array = x * v; var id := not ix.is_empty(); var n := ix.size() if id else w.size(); var o := PackedVector3Array(); var flip := x.basis.determinant() < 0.0; var two: bool = q[3]; var lim := 4.0 * area * area
	for t in range(0, n - 2, 3):
		var a := w[ix[t]] if id else w[t]; var b := w[ix[t + 1]] if id else w[t + 1]; var c := w[ix[t + 2]] if id else w[t + 2]
		if (b - a).cross(c - a).length_squared() < lim: continue
		if flip or two: o.append(a); o.append(c); o.append(b)
		if not flip or two: o.append(a); o.append(b); o.append(c)
	return o

func build(world: Node3D) -> void:
	var t0 := Time.get_ticks_msec(); var job: Array = []
	for r in ["Infrastructure", "Mining"]:
		var root := world.get_node_or_null(r); if root != null: _walk(root, job)
	var out: Array = []; out.resize(job.size()); var id := WorkerThreadPool.add_group_task(func(i: int) -> void: out[i] = faces(job[i], AREA), job.size(), -1, false, "заслонки")
	while not WorkerThreadPool.is_group_task_completed(id): await get_tree().process_frame
	WorkerThreadPool.wait_for_group_task_completion(id); var by := {}
	for P: PackedVector3Array in out:
		for t in range(0, P.size(), 3):
			var c := (P[t] + P[t + 1] + P[t + 2]) / 3.0; var k := Vector2i(floori(c.x / CELL), floori(c.z / CELL)); if not by.has(k): by[k] = PackedVector3Array()
			by[k].append(P[t]); by[k].append(P[t + 1]); by[k].append(P[t + 2])
	var T = world.get("terrain"); if T != null: _ground(T, by)
	for k: Vector2i in by:
		var V: PackedVector3Array = by[k]; var I := PackedInt32Array(); I.resize(V.size())
		for i in I.size(): I[i] = i
		var a := ArrayOccluder3D.new(); a.set_arrays(V, I); var n := OccluderInstance3D.new(); n.occluder = a; add_child(n); stat.faces += V.size() / 3; stat.cells += 1
	stat.ms = Time.get_ticks_msec() - t0; get_viewport().use_occlusion_culling = true; print("ЗАСЛОНКИ мира: граней ", stat.faces, ", клеток ", stat.cells, ", ", stat.ms, " мс")

func _walk(n: Node, job: Array) -> void:
	if n is AnimatableBody3D or n is RigidBody3D or n is VehicleBody3D or n is Skeleton3D or n.has_meta("dyn"): return
	if n is Node3D and not (n as Node3D).visible: return
	if n is MeshInstance3D and n.mesh is ArrayMesh and (n as MeshInstance3D).skin == null and n.visibility_range_begin == 0.0 and (n.visibility_range_end == 0.0 or n.visibility_range_end >= 300.0):
		var bb: AABB = n.global_transform * n.get_aabb()
		if bb.size.length() > 5.0:
			for s in n.mesh.get_surface_count():
				var k := solid(n.get_active_material(s)); if k == 0 or n.mesh.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES: continue
				var A: Array = n.mesh.surface_get_arrays(s); job.append([A[0], A[12], n.global_transform, k == 2])
	for c in n.get_children(): _walk(c, job)

## Рельеф: сетка 10 м по наименьшей высоте вокруг узла, ниже настоящего на 0,6 м — лишнего не закроет
func _ground(T, by: Dictionary) -> void:
	const D := 10.0; const N := 96; var H := PackedFloat32Array(); H.resize((N + 1) * (N + 1)); var o := -N * D * 0.5
	for j in N + 1:
		for i in N + 1:
			var h := INF
			for q: Vector2 in [Vector2.ZERO, Vector2(5, 0), Vector2(-5, 0), Vector2(0, 5), Vector2(0, -5), Vector2(10, 10), Vector2(-10, 10), Vector2(10, -10), Vector2(-10, -10)]: h = minf(h, T.height_at(o + i * D + q.x, o + j * D + q.y))
			H[j * (N + 1) + i] = h - 0.6
	var V := PackedVector3Array()
	for j in N:
		for i in N:
			var a := Vector3(o + i * D, H[j * (N + 1) + i], o + j * D); var b := Vector3(a.x + D, H[j * (N + 1) + i + 1], a.z); var c := Vector3(a.x, H[(j + 1) * (N + 1) + i], a.z + D); var d := Vector3(b.x, H[(j + 1) * (N + 1) + i + 1], c.z)
			V.append(a); V.append(b); V.append(c); V.append(b); V.append(d); V.append(c)
	by[Vector2i(9999, 0)] = V
