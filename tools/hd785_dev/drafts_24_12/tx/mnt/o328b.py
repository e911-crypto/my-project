import numpy as np, os, math, sys
from PIL import Image, ImageDraw
R=os.environ["R"]; D=np.load(R+"/tx/mnt/o328.npy",allow_pickle=True).item(); im=Image.open(R+"/tx/mnt/p328z.png").convert("RGB")
k=float(sys.argv[1]); ox,oy=float(sys.argv[2]),float(sys.argv[3]); a=math.radians(5.07); b=np.array([-math.cos(a),math.sin(a)]); u=np.array([-math.sin(a),-math.cos(a)])
P=lambda q:np.array([ox,oy])+k*((q[...,0:1]-703.5)*b+(q[...,1:2]-79.0)*u)
g=np.array(im); g=(255-(255-g.astype(float))*0.55).astype(np.uint8); im=Image.fromarray(g); d=ImageDraw.Draw(im)
col={"wp_tube18":(220,0,0),"wp_tube5":(200,0,200),"wp_coupling":(230,120,0),"wp_bracket27":(0,140,0),"wp_bracket20":(0,140,0),"wp_bracket11":(0,140,0),"wp_clip":(0,170,120),"rear_support":(0,0,220),"engine_mount":(0,120,220),"bracket@561":(120,120,0)}
for n,L in D.items():
    c=next((v for q,v in col.items() if n.startswith(q)),None)
    if c is None: continue
    for s in P(L): d.line([tuple(s[0]),tuple(s[1])],fill=c,width=2)
im.save(R+"/tx/mnt/o328.png")
