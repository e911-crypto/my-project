"""Виды на лобовые стёкла по строкам КАБИНА: cabv.py → список; cab(no, dyaw, pitch, dist, fov, dy) — вид спереди от нормали стекла"""
import re, math
L = open('/tmp/claude-0/s/718508550657/scratchpad/m48/log/ssn_srv.txt', encoding='utf8', errors='ignore').read()
C = {}
for m in re.finditer(r'^КАБИНА (\S+) \| (\S+) \| \(([-\d.]+), ([-\d.]+), ([-\d.]+)\) \| (-?\d+) \| (.*)$', L, re.M): C[m[1]] = (m[2], float(m[3]), float(m[4]), float(m[5]), int(m[6]), m[7])
def cab(no, dyaw=20, pitch=4, dist=5.0, fov=45, dy=0.0):
    k, x, y, z, h, _ = C[no]; return '%.2f,%.2f,%.2f,%d,%g,%g,%g' % (x, y + dy, z, (h + dyaw + 180) % 360 - 180, pitch, dist, fov)
if __name__ == '__main__':
    for k, v in C.items(): print(k, v)
