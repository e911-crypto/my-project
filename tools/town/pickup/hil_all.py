import sys, importlib
import hil_body as B
for m in sys.argv[2:]: importlib.import_module(m)
from body_lib import NODES, export
import os
for k in os.environ.get('SKIP','').split(','): NODES.pop(k,None)
export(sys.argv[1])

import icons
icons.LB and icons.dump(sys.argv[1].replace(".glb", "_icons.json"))
