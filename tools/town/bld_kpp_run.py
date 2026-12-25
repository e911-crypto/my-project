import os,sys
T='/tmp/claude-0/s/858335381994/scratchpad/int48/tools'; H='/tmp/claude-0/s/858335381994/scratchpad/m48/kpp'
sys.path[:0]=[H,T]; src=open(T+'/buildings.py').read().replace('os.path.dirname(os.path.abspath(__file__))','"%s"'%T); src=src.replace('REG = {','REG = {"kpp": ("bld_kpp", "kpp", [("", (0.6, 1.5, 0), (6.2, 2.9, -7.2)), ("_w", (0, 1.5, 0), (-6.0, 2.4, -4.5)), ("_in", (0, 1.3, -1.0), (1.6, 2.1, 1.2))]),',1); sys.argv=['x','--',H+'/out','kpp']; exec(compile(src,T+'/buildings.py','exec'))
