import os,io,contextlib,numpy as np
from scipy.optimize import fsolve
R=os.environ["R"]; g={}
src=open(R+"/tx/ac/plt.py").read().split("C=[(")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src,g)
pr=g["pr"]
P=lambda x,y:(2820+x/3,1700+y/3)
def sheet(p,w=0.0): return fsolve(lambda q:pr(q[0],w,q[1])-np.array(p),[-250,2080])
def plate(p,y=2308): return fsolve(lambda q:pr(q[0],q[1],y)-np.array(p),[-250,50])
print("лист (u, y) в плоскости наружной грани:")
for n,p in (("задний верх",(25,1010)),("прямая кромка",(300,935)),("начало подъёма",(510,880)),("середина",(585,850)),("у плиты",(640,800))): print("  %-16s"%n,sheet(P(*p)).round(0))
print("плита (u, w) при y верха 2308:")
for n,p in (("зад-лев угол вид.",(490,600)),("зад-наруж",(605,765)),("перед-наруж",(1375,555)),("дуга a",(440,445)),("дуга b",(530,405)),("дуга c",(625,370)),("дуга d",(720,315)),("дуга e",(790,268))): print("  %-16s"%n,plate(P(*p)).round(0))
