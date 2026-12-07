"""Глаз только с фото: в материале белков убраны старый слой свечения (лысый кадр ИИ) и стеклянная роговица; выход — основной
материал с цветом фото. python eye_clean.py -- in.blend out.blend"""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
for nm in ("ny_sclera", "ny_iris", "ny_pupil", "ny_corner"):
    m = bpy.data.materials.get(nm)
    if m is None: continue
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"]); b.inputs["Roughness"].default_value = 0.45; b.inputs["Specular IOR Level"].default_value = 0.08
    import os
    tx = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith("photo")]
    if tx and os.environ.get("EYEIMG"): tx[0].image = bpy.data.images.load("/tmp/claude-0/s/704453742176/scratchpad/" + os.environ["EYEIMG"])
    if tx and float(os.environ.get("EMIT", 1)):                                    # цвет фото без повторного затенения (тень века на фото уже есть)
        if os.environ.get("EYESHADE", "1") == "1":                              # цвет фото + свет сцены (тень века на белке, влажный блик)
            nt.links.new(tx[0].outputs["Color"], b.inputs["Base Color"]); nt.links.new(tx[0].outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = float(os.environ.get("ES", 0.8)); b.inputs["Roughness"].default_value = 0.25; b.inputs["Specular IOR Level"].default_value = 0.35
            nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
        else:
            em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(os.environ.get("ES", 1.57))
            nt.links.new(tx[0].outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = 0.0
    try: m.blend_method = 'OPAQUE'
    except Exception: pass
    print("глаз: материал %s — только фото" % nm)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
