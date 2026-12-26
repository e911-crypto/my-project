"""signs.json цеха: раскладка атласа без картинок — sgl.py <сценарий> <вывод> <данные игры>"""
import sys, runpy, subprocess
T = '/tmp/claude-0/s/718508550657/scratchpad/m48/rmu/t'; sys.path.insert(0, T); import rm_signlib
rm_signlib.pit_svg = lambda *a, **k: '<svg></svg>'
if '--png' not in sys.argv: subprocess.run = lambda *a, **k: None
m, out, data = sys.argv[1:4]; st = '/tmp/claude-0/s/718508550657/scratchpad/m48/abk/stub'
sys.argv = [m, out, st, st, data]; runpy.run_path(T + '/' + m, run_name='__main__')
