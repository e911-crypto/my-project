import sys, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def stats(p):
    im = Image.open(p).convert("RGB"); a = np.asarray(im).astype(float); r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(im))))
    L = np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]])
    out = {}
    for nm, idx in (("щека", [50, 280]), ("лоб", [151, 9]), ("нос", [4]), ("подбородок", [152, 199])):
        v = [a[int(L[i, 1]) - 3:int(L[i, 1]) + 4, int(L[i, 0]) - 3:int(L[i, 0]) + 4].reshape(-1, 3).mean(0) for i in idx]; out[nm] = np.mean(v, 0)
    return out
A, B = stats(sys.argv[1]), stats(sys.argv[2])
for k in A: print("%-10s фото %s модель %s" % (k, A[k].round(0), B[k].round(0)))
print("отношение модель/фото по щекам: %s" % (B["щека"] / A["щека"]).round(3))
