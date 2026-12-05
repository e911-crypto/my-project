import mediapipe as mp, numpy as np, json
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
U="/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/"
files=["2fed85f6","81b24f54","dbcfae0e","eb337e0d","59bcd2ce","bd1bb235","28a5a7dc","8cc1fcc1","51864982","d2c50007"]
opt=vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path="face_landmarker.task"),num_faces=1,output_face_blendshapes=False,output_facial_transformation_matrixes=True)
det=vision.FaceLandmarker.create_from_options(opt)
out={}
for f in files:
    im=np.asarray(Image.open(U+f+"-image.jpg").convert("RGB"))
    r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=im))
    if not r.face_landmarks: print(f,"none"); continue
    lm=np.array([[p.x*im.shape[1],p.y*im.shape[0],p.z*im.shape[1]] for p in r.face_landmarks[0]])
    M=r.facial_transformation_matrixes[0] if r.facial_transformation_matrixes else None
    yaw_ok=None
    # yaw proxy: nose tip x relative to eye-center midpoint, normalized by inter-ocular
    eyeL=lm[33]; eyeR=lm[263]; mid=(eyeL+eyeR)/2
    io=np.linalg.norm(eyeR-eyeL)
    tip=lm[1]
    print(f, im.shape[:2], "tip-off/io %.3f"%((tip[0]-mid[0])/io), "nostrilL %.3f"%((lm[98][0]-tip[0])/io), "nostrilR %.3f"%((lm[327][0]-tip[0])/io), "bridge168-mid %.3f"%((lm[168][0]-mid[0])/io),"roll %.2f"%np.degrees(np.arctan2(eyeR[1]-eyeL[1],eyeR[0]-eyeL[0])))
    out[f]=lm.tolist()
json.dump(out,open("nose_lm.json","w"))
