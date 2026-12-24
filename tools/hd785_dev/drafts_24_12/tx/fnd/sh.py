import sys,os,json
sys.path.insert(0,'/home/user/my-project/tools/blender'); sys.path.insert(0,'/home/user/my-project/tools/hd785_dev/show')
import bpy,bmesh,numpy as np
import hd785_frame_dims as D
if sys.argv[1]=='old': D.ARM_TAB_R=(-1.406,-1.293,1.855,1.691,3.108,0.045,0.060,((-1.358,1.8315),(-1.358,1.714)),0.014,None)
import hd785_frame_v3 as F
bm=bmesh.new(); F.tapped(bm,F.flanges,F.ARM_TAP); F.arm_tabs(bm); import sync_frame as SF
S=SF.shells(bm); json.dump([list(map(float,k)) for k,_ in S],open(sys.argv[2],'w')); print(len(S))
for k,c in S: print(len(c),np.round(k,3))
