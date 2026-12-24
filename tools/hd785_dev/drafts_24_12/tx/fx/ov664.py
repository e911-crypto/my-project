import bpy,sys,os,numpy as np
from PIL import Image,ImageDraw
import hd785_frame_dims as D
S=os.environ["S"];R=os.environ["R"]; o_=R+"/tx/fx/"
b=np.array(Image.open(S+"/cat/fig_664.png").convert("L"))<128
import cv2
c=b[800:910,690:755].astype(np.uint8); n,l,st,ce=cv2.connectedComponentsWithStats(c); 
print("ИТОГ пятна плиты:",[(round(ce[i][0]+690,1),round(ce[i][1]+800,1),int(st[i][2]),int(st[i][3])) for i in range(1,n) if 4<st[i][2]<12 and 5<st[i][3]<14])
with bpy.data.libraries.load(R+"/frame_b14/frame_v3.blend") as (a,q): q.objects=[n for n in a.objects if n.startswith("frame_v3")]
o=max((x for x in q.objects if x.type=="MESH"),key=lambda x:len(x.data.vertices)); v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); v=v.reshape(-1,3); X,Y,Z=v[:,0],v[:,2],-v[:,1]
np.save(o_+"fr.npy",np.c_[X,Y,Z]); print("ИТОГ вершин",len(X))
