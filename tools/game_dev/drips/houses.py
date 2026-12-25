"""Капель с нижних кромок зданий — прямо по моделям .glb (карнизы, козырьки, поручни крылец, подоконники, блоки на фасаде).
python houses.py <папка с .glb> <таблица машин.bin> <куда.bin> имя … — строки «дом имя» дописываются к таблице машин."""
import json, os, struct, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, H + '/../../town')
import drips, glb_cut
from concurrent.futures import ProcessPoolExecutor


def tris(path):
    J, B = glb_cut.load(path)
    out = []
    for p in glb_cut.prims(J, B):
        a = [x for x in p if isinstance(x, np.ndarray) and x.ndim == 2 and x.shape[1] == 3]
        V = [x for x in a if x.dtype.kind == 'f'][0]
        F = [x for x in a if x.dtype.kind == 'i'][0]
        out.append(V[F])
    return np.concatenate(out).astype('f4')


def one(q):
    d, n = q
    T = tris(d + '/' + n + '.glb')
    P, G, fall, flow = drips.solve(T, np.zeros(len(T), int), np.random.default_rng(len(n)), 0.0, 12000)
    return n, len(T), np.column_stack([P, fall, flow]).astype('f4')


if __name__ == '__main__':
    d, src, out = sys.argv[1:4]
    r = open(src, 'rb').read()
    n = struct.unpack('<I', r[:4])[0]
    head, data = json.loads(r[4:4 + n]), [r[4 + n:]]
    head = {k: v for k, v in head.items() if not k.startswith('дом ')}
    at = max(a + c for v in head.values() for _, a, c in v)
    data = [data[0][:at * 20]]
    with ProcessPoolExecutor(2) as ex:
        for nm, nt, a in ex.map(one, [(d, x) for x in sys.argv[4:]]):
            head['дом ' + nm] = [['', at, len(a)]]
            at += len(a)
            data.append(a.tobytes())
            print(nm, 'граней', nt, 'точек', len(a), 'до земли', int((a[:, 3] < 0).sum()), 'высоты', np.round(np.percentile(a[:, 1], [1, 50, 99]), 2) if len(a) else '')
    h = json.dumps(head, ensure_ascii=False).encode('utf8')
    open(out + '.tmp', 'wb').write(struct.pack('<I', len(h)) + h + b''.join(data))
    os.replace(out + '.tmp', out)
    print('всего точек', at, os.path.getsize(out) // 1024, 'КБ')
