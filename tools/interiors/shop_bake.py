"""Расчёт света в вершинах предмета (Cycles): подсветка изнутри (светящиеся вершины) и затенение от окружения.
Пол и стена позади учитываются как преграды; стекло в расчёт не входит."""
import numpy as np
def bake(P, N, A, F, albedo, wall=-0.373, spp=96, spp_ao=64, floor=0.0, fill=None):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.max_bounces = 5; cy.diffuse_bounces = 4; cy.glossy_bounces = 0; cy.caustics_reflective = False; cy.caustics_refractive = False; cy.use_adaptive_sampling = False; cy.sample_clamp_indirect = 8.0
    B = lambda q: np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1).astype("f4")
    def mesh(name, P, N, F, col, em):
        me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", B(P).ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype("i4").ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype="i4")); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.normals_split_custom_set_from_vertices(B(N).tolist())
        for k, q in (("kc", col), ("ke", em), ("AO", np.zeros((len(P), 3)))): a = me.color_attributes.new(k, "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.hstack([q, np.ones((len(P), 1))]).astype("f4").ravel())
        me.color_attributes.active_color = me.color_attributes["AO"]; me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
    mat = bpy.data.materials.new("m"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); L = nt.links; o_ = nt.nodes.new("ShaderNodeOutputMaterial"); ad = nt.nodes.new("ShaderNodeAddShader"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); e = nt.nodes.new("ShaderNodeEmission")
    for k, n in (("kc", d), ("ke", e)): a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = k; L.new(a.outputs[0], n.inputs[0])
    L.new(d.outputs[0], ad.inputs[0]); L.new(e.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], o_.inputs[0]); em = np.where(A[:, 6:7] > 0, albedo * A[:, 6:7], 0.0); ob = mesh("ob", P, N, F, np.clip(albedo, 0, 0.85), em)
    q = np.array([[-4, floor, wall], [4, floor, wall], [4, floor, 5], [-4, floor, 5], [-4, 3.5, wall], [4, 3.5, wall]], float); mesh("env", q, np.array([[0, 1, 0]] * 4 + [[0, 0, 1]] * 2, float), np.array([[0, 2, 1], [0, 3, 2], [0, 1, 5], [0, 5, 4]]), np.full((6, 3), 0.4), np.zeros((6, 3)))
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); res = []
    for sky in (0, 1):
        bg.inputs[1].default_value = float(sky); e.inputs[1].default_value = 0.0 if sky else 1.0; cy.samples = spp_ao if sky else spp; sc.render.bake.target = "VERTEX_COLORS"; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS", use_clear=True); a = np.empty(len(P) * 4, "f4"); ob.data.color_attributes["AO"].data.foreach_get("color", a); res.append(a.reshape(-1, 4)[:, :3].copy())
    led, ao = res[0], res[1].mean(1); bad = ao < 0.012; good = ~bad; E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.vstack([E, E[:, ::-1]])      # точки, накрытые другой деталью: берём от соседей
    for _ in range(6):
        m = bad[E[:, 0]] & good[E[:, 1]]
        if not m.any(): break
        n = np.bincount(E[m, 0], minlength=len(P)); s = np.bincount(E[m, 0], ao[E[m, 1]], minlength=len(P)); f = n > 0; ao[f] = s[f] / n[f] * 0.8
        for c in range(3): t = np.bincount(E[m, 0], led[E[m, 1], c], minlength=len(P)); led[f, c] = t[f] / n[f]
        good |= f; bad &= ~f
    return led, np.clip(ao, 0, 1)
