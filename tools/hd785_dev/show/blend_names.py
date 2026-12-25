# blend_names.py <файл.blend> <список.txt> — имена объектов без загрузки сцены (файл читается потоком, память ≈ 0; нужен PYTHONPATH с zstandard)
import sys,struct,re,zstandard
raw=open(sys.argv[1],'rb'); z=raw.read(4)==b'(\xb5/\xfd'; raw.seek(0); f=zstandard.ZstdDecompressor().stream_reader(raw,read_across_frames=True,read_size=1<<20) if z else raw
def rd(n):
    o=bytearray()
    while len(o)<n:
        b=f.read(min(n-len(o),1<<20))
        if not b: break
        o+=b
    return bytes(o)
def skip(n):
    while n>0:
        b=f.read(min(n,1<<20))
        if not b: return
        n-=len(b)
h=rd(12); assert h[:7]==b'BLENDER',h; new=h[7:9].isdigit() and h[9:10]==b'-'
if new: rd(int(h[7:9])-12)                  # 5.x: «BLENDER17-01v0501», блоки с 8-байтной длиной
names=[]; n=0
while True:
    b=rd(32 if new else 24)
    if len(b)<24: break
    code=b[:4]
    if new: sdna,old,ln,nr=struct.unpack('<iQqq',b[4:32])
    else: ln,old,sdna,nr=struct.unpack('<iQii',b[4:24])
    if code==b'ENDB': break
    n+=1
    if code==b'OB\0\0':
        d=rd(min(ln,400)); m=re.search(rb'OB([^\0]{2,250})\0',d); names.append(m.group(1).decode() if m else '?'); skip(ln-len(d))
    else: skip(ln)
names.sort(); open(sys.argv[2],'w').write('\n'.join(names)+'\n'); print('блоков',n,'объектов',len(names),'без имени',names.count('?'))
