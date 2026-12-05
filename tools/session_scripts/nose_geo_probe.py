import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/figure_head_fix.blend")
face = bpy.data.objects["face"]; me = face.data
V = np.array([(face.matrix_world @ v.co)[:] for v in me.vertices])
print("n", len(V), "bbox x", V[:,0].min().round(4), V[:,0].max().round(4), "y", V[:,1].min().round(4), V[:,1].max().round(4), "z", V[:,2].min().round(4), V[:,2].max().round(4))
eyeL = bpy.data.objects["eye_L"].matrix_world.translation; eyeR = bpy.data.objects["eye_R"].matrix_world.translation
print("eyeL", np.round(eyeL[:],4), "eyeR", np.round(eyeR[:],4))
mx = (eyeL.x + eyeR.x) / 2
# нос: передняя часть лица (минимальный Y) между глазами и ртом
m = (V[:,2] > -0.07) & (V[:,2] < 0.0) & (abs(V[:,0] - mx) < 0.03)
Vn = V[m]
print("nose region verts", len(Vn))
ymin = Vn[:,1].min()
tip = Vn[Vn[:,1] < ymin + 0.0025]
print("tip cap n", len(tip), "ymin", round(float(ymin),4), "tip centroid x,z", round(float(tip[:,0].mean()),4), round(float(tip[:,2].mean()),4), "mid x", round(mx,4))
for z in np.arange(0.0, -0.065, -0.005):
    band = Vn[(Vn[:,2] < z) & (Vn[:,2] >= z - 0.005)]
    if len(band) == 0: continue
    f = band[band[:,1] < band[:,1].min() + 0.003]
    print("z %.3f  front-most x %.4f  y %.4f  width x[%.4f..%.4f]" % (z, f[:,0].mean(), f[:,1].mean(), band[:,0].min(), band[:,0].max()))
