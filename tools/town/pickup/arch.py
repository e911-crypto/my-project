import sys; sys.argv=["x","../game/assets/models/pazn/paz.glb","body,salon"]
src=open("probe_in.py").read().split('print("стены x:")')[0]; exec(src)
for x in (.55,.7,.9,1.0): print(x,[(z,(ray((x,1.2,z),(0,-1,0)) or [0,0])[1]) for z in (-1.30,-1.35,-1.4,-1.5,-1.55,-1.6,-1.7,-1.8,-1.9,-2.0,-2.05,-2.1,-2.2,-2.3)])
import bpy
