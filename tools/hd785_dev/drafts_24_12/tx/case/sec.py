"""sec.py <blend> <имя файла> [u0 u1 v0 v1] — сечение w = 0 модели (красным корпус, синим задний корпус) поверх разреза 9JB04221."""
import bpy, sys, numpy as np
sys.path.insert(0, "/tmp/claude-0/s/980377828174/scratchpad/w520/tx")
import uv
from PIL import Image, ImageDraw
f, out = sys.argv[1:3]; u0, u1, v0, v1 = map(float, sys.argv[3:7]) if len(sys.argv) > 6 else (0, 1060, -380, 380); s = 1.7 if len(sys.argv) < 7 else 3.2
b = (uv.X0 + u0 * uv.K, uv.YA - v1 * uv.K, uv.X0 + u1 * uv.K, uv.YA - v0 * uv.K); c = uv.im.transform((int((u1 - u0) * s), int((v1 - v0) * s)), Image.EXTENT, b, Image.BICUBIC).convert("RGB"); d = ImageDraw.Draw(c)
bpy.ops.wm.open_mainfile(filepath=f)
for o in bpy.data.objects:
    if o.type != "MESH": continue
    me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3) * 1e3; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    y = V[:, 1][T] - 0.013; m = (y.min(1) < 0) & (y.max(1) > 0); T, y = T[m], y[m]; col = (225, 0, 0) if o.name == "tx_case" else (0, 70, 230)
    for t, q in zip(T, y):
        p = []
        for i in range(3):
            j = (i + 1) % 3
            if (q[i] < 0) != (q[j] < 0):
                k = q[i] / (q[i] - q[j]); g = V[t[i]] + (V[t[j]] - V[t[i]]) * k; p.append(((g[0] - u0) * s, (v1 - g[2]) * s))
        d.line(p, fill=col, width=3)
c.save(out)
