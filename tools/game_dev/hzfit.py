# подбор цвета многократного рассеяния: горизонт и зенит против дневной линии (D-иллюминанты)
import numpy as np
BR=np.array([5.8e-6,13.5e-6,33.1e-6]);BO=np.array([.65e-6,1.88e-6,.085e-6]);RE=6.371e6;H=2.2e-5
def chap(X,h,cz):
    c=np.sqrt(X+h)
    if cz>=0: return c/(c*cz+1)*np.exp(-h)
    x0=np.sqrt(max(1-cz*cz,0))*(X+h); return max(2*np.sqrt(x0)*np.exp(min(X-x0,50))-c/(1-c*cz)*np.exp(-h),0)
def trans(a,cz,hz): return np.exp(-((BR+BO)*chap(RE/8000,a/8000,cz)*8000+hz*1.1*chap(RE/1200,a/1200,cz)*1200))
def sky(d,s,hz,M,n=12):
    R=RE+300;b=R*d[1];top=RE+6e4;L=-b+np.sqrt(b*b+top*top-R*R);mu=d@s;g=.76
    pr=.0597*(1+mu*mu);pm=.1194*(1-g*g)*(1+mu*mu)/((2+g*g)*(1+g*g-2*g*mu)**1.5);S=0;od=np.zeros(3);t0=0
    for i in range(n):
        k=(i+1)/n;t1=L*k*k;t=.5*(t0+t1);ds=t1-t0;t0=t1;r=np.sqrt(R*R+t*t+2*R*t*d[1]);h=r-RE;cz=(R*s[1]+t*mu)/r
        rr=np.exp(-h/8000);rm=np.exp(-h/1200)*hz;e=((BR+BO)*rr+rm*1.1)*ds;tv=np.exp(-(od+e*.5));od=od+e
        ts=trans(h,cz,hz);ms=trans(h+4000,cz*.88+.1,hz)*np.exp(min(cz-.07,0)*30)
        S=S+tv*((BR*rr*pr+rm*pm)*ts+(BR*rr+rm)*ms*M)*ds
    return S*np.pi*4.1
for M in (np.array([.052]*3),np.array([.075,.052,.052]),np.array([.085,.054,.056]),np.array([.10,.056,.060])):
    print(M)
    for hs in (57,20):
        s=np.array([0,np.sin(np.radians(hs)),np.cos(np.radians(hs))])
        for el in (1.2,12,45,80):
            c=0
            for az in (60,120,180,240,300): a=np.radians(az);e=np.radians(el);c=c+sky(np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]),s,H,M)
            c=c/c[1];print('  солнце %d° взгляд %.0f°: %.2f 1 %.2f'%(hs,el,c[0],c[2]),end='')
        print()
