# одиночные тёмные/светлые пиксели на тонких кромках (сглаживание 2x) → медиана соседей; пятна больше 3 пикселей не трогаются
import cv2, numpy as np, sys, glob, os
from multiprocessing import Pool
src, dst = sys.argv[1:3]; os.makedirs(dst, exist_ok=True)
def f(p):
    a = cv2.imread(p); g = a.max(2).astype(np.int16); m = cv2.medianBlur(a, 5); mg = m.max(2).astype(np.int16); s = (np.abs(mg - g) > 34).astype(np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(s, connectivity=8); k = np.zeros(n, bool); k[1:] = st[1:, 4] <= 3; q = k[l]; a[q] = m[q]
    cv2.imwrite(os.path.join(dst, os.path.basename(p)), a, [1, 97]); return int(q.sum())
if __name__ == '__main__':
    with Pool(2) as P: r = P.map(f, sorted(glob.glob(src)))
    print('кадров', len(r), 'пикселей на кадр', int(np.mean(r)))
