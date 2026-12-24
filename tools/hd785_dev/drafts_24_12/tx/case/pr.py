import bpy, numpy as np, hd785_tx_case as C, hd785_tx_out as O
h=O.mill_case()+O.case_holes(); n,bad=O.pierced(C.case_field,h); print("отверстий",len(h),"сквозных стенок",n); [print("  спорно",q) for q in bad]
