import sys, importlib
import uaz_body as B
for m in sys.argv[2:]: importlib.import_module(m)
from body_lib import NODES, export
NODES.pop("shell_l", None) if False else None
export(sys.argv[1])
