import bpy, hashlib, numpy as np
for im in bpy.data.images:
    px = np.array(im.pixels[:], dtype=np.float32) if im.size[0]>0 else np.zeros(1)
    print(im.name, im.size[:], im.packed_file is not None, im.filepath, hashlib.md5(px.tobytes()).hexdigest()[:8])
