env BLEND=$R/show/show_v12.blend "A=chassis/^frame|J3100|B0100" B=chassis,hyd_sh_filter,hyd_suction,$REST DEPTH=0.4 TOP=300 python3 tools/blender/qa/overlap.py > $R/tx/pm/v12_fr.txt 2>&1
