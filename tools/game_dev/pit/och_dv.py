"""Очередь кадров дождя с дворниками: печатает строки для runq2.sh"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/718508550657/scratchpad/m48/pit')
from cabv import C, cab
def ln(tag, v, name, h=13, w='rain'): v = v.split(','); print('|%s:6:20:%d:%s:0:0:0:1:%s:4|%s' % (tag, h, w, ','.join(v), name))
R = [k for k, v in C.items() if v[5].startswith('true true')]; by = {}
for k in R: by.setdefault(C[k][0], []).append(k)
print({k: v for k, v in by.items()}, file=sys.stderr)
if 'haul' in by or None in by or True:
    for kind, tag, name, a in (('haul', 'd_hd', '129_kabina_HD785_dozhd', (18, 6, 4.6, 48)), ('excavator', 'd_ex', '130_kabina_PC1250_dozhd', (-22, 5, 4.2, 48)), ('grader', 'd_gr', '131_greyder_dozhd', (24, 5, 5.5, 50)), ('dozer', 'd_dz', '132_buldozer_dozhd', (24, 5, 5.0, 50))):
        k = by.get(kind) or [q for q in C if C[q][0] == kind]
        if k: ln(tag, cab(k[0], *a), name)
