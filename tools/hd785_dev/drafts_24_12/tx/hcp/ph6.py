import os,sys; D='/home/user/my-project/tools/hd785_dev/show'; os.chdir(D); sys.path.insert(0,D)
import numpy as np, cam3
c=cam3.c91; print([a for a in dir(c) if a[0]!='_'], 'C',np.round(c.C,2),'f',round(c.v[6]))
Rm=cam3.Ro.from_rotvec(c.v[:3])
def atz(p,z): d=Rm.inv().apply(np.array([(p[0]-1008)/c.v[6],(p[1]-756)/c.v[6],1.]))*[1,-1,-1]; return c.C+d*(z-c.C[2])/d[2]
for n,p in (('угол верх',(582,903)),('болт 1',(588,905)),('болт 2',(622,906)),('край сер.',(566,1020)),('угол низ',(554,1135))):
    print('%-10s'%n,[(z,*np.round(atz(p,z)[:2],3)) for z in (1.00,1.03,1.085)])
print('контроль: зад. обод центр',np.round(c.proj([(-2.357,1.345,-2.10)]),0),'верх',np.round(c.proj([(-2.357,2.069,-2.10)]),0),'низ',np.round(c.proj([(-2.357,.621,-2.10)]),0),'| перед обод',np.round(c.proj([(-2.417,1.345,2.85),(-2.417,2.069,2.85),(-2.417,.621,2.85)]),0))
for n,p in (('скат верх',(640,731)),('скат сер.',(607,828))): print(n,[(z,*np.round(atz(p,z)[:2],3)) for z in (1.3,1.45,1.6)])
print(c.info)
