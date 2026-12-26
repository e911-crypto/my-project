import re,sys,math
L=open('/tmp/claude-0/s/718508550657/scratchpad/m48/log/ssn_srv.txt',encoding='utf8',errors='ignore').read()
i=L.rindex('ЖИВОЙ КАРЬЕР'); P={}
for m in re.finditer(r'^ГДЕ (\S+) \(([-\d.]+), ([-\d.]+), ([-\d.]+)\) курс (-?\d+) \| (.*)$',L[i:],re.M):
    P[m[1]]=(float(m[2]),float(m[3]),float(m[4]),int(m[5]),m[6])
def view(no,dyaw,pitch,dist,up=2.6,side=0.0,fov=55):
    x,y,z,h,_=P[no]; r=math.radians(h); return '%.1f,%.1f,%.1f,%d,%g,%g,%g'%(x+math.sin(r)*side,y+up,z+math.cos(r)*side,(h+dyaw+180)%360-180,pitch,dist,fov)
if __name__=='__main__':
    for k,v in P.items(): print(k,v)
