import bpy, os, json
import sys
import hd785_reservoir as RS, hd785_coolant_pipes as CP
d=json.load(open("tools/blender/data/coolant_hoses.json"))
k=[k for k in d if "res_15" in k]; print(k[:3], type(d[k[0]]).__name__, list(d[k[0]].keys())[:8] if isinstance(d[k[0]],dict) else "")
