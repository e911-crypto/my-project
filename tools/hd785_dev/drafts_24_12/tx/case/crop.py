import sys,os
from PIL import Image,ImageDraw
R=os.environ["R"]+"/tx/"
def view(nm,org,sx,sy,a0,a1,v0,v1,out,k=5,grid=20):
    im=Image.open(R+nm).convert("L"); s=.9555; X=lambda a:org[0]+sx*a*s; Y=lambda v:org[1]-v*s
    x0,x1=sorted((X(a0),X(a1))); y0,y1=sorted((Y(v0),Y(v1))); c=im.crop((int(x0),int(y0),int(x1),int(y1))).resize((int(x1-x0)*k,int(y1-y0)*k),Image.LANCZOS).convert("RGB"); d=ImageDraw.Draw(c)
    for a in range(int(min(a0,a1)//grid*grid),int(max(a0,a1))+1,grid):
        x=(X(a)-int(x0))*k; d.line((x,0,x,c.size[1]),fill=(255,150,150)); d.text((x+2,2),str(a),fill=(200,0,0))
    for v in range(int(min(v0,v1)//grid*grid),int(max(v0,v1))+1,grid):
        y=(Y(v)-int(y0))*k; d.line((0,y,c.size[0],y),fill=(150,150,255)); d.text((2,y+2),str(v),fill=(0,0,200))
    c.save(R+"case/"+out); print(out,c.size)
view("v_K.png",(365,582),1,0,170,400,-300,-190,"cK2.png")
view("v_S.png",(642,582),-1,0,250,410,-310,40,"cS2.png",k=3)
view("v_Z.png",(642,598),1,0,250,410,-310,40,"cZ2.png",k=3)
