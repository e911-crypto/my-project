# Глаза с фото: уточнение радужек, текстуры глазных яблок из пикселей фото,
# «накладка» (фото с прозрачностью там, где виден чистый глаз) — полоса ресниц/подводки, край века, слёзное мясцо.
import cv2, json, numpy as np
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/nw/"
im0=cv2.imread(S+"photo.jpg").astype(np.float32); imf=cv2.imread(S+"photo_fix.jpg").astype(np.float32)
H,W=im0.shape[:2]; d=json.load(open(S+"lm.json")); lm=np.array(d["lm"]); P=lm[:,:2]*[W,H]
V0=np.load(S+"face_V478.npy"); A,*_=np.linalg.lstsq(np.c_[V0[:468],np.ones(468)],lm[:468,:2],rcond=None)
ax=np.array([A[0,0]*W,A[0,1]*H]); az=np.array([A[2,0]*W,A[2,1]*H]); kpx=(np.linalg.norm(ax)+np.linalg.norm(az))/2
sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
g=cv2.GaussianBlur(im0.mean(2),(0,0),1.2); Lum=cv2.GaussianBlur(im0.mean(2),(0,0),0.8)
rb=cv2.GaussianBlur(im0[...,2]-im0[...,0],(0,0),1.0)
e=P[473]-P[468]; a0=np.arctan2(e[1],e[0]); up2=np.array([np.sin(a0),-np.cos(a0)])          # «вверх» в кадре (перпендикуляр линии глаз)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
LOOPS={"imgL":[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246],"imgR":[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]}
alpha=np.ones((H,W),np.float32); out={}; dbg=[]
for nm,ic in (("imgL",468),("imgR",473)):
    c0=P[ic]; best=None; th=np.radians(list(range(-35,36,5))+list(range(145,216,5)))
    for dx in np.arange(-8,8.1,1):
        for dy in np.arange(-8,8.1,1):
            for r in np.arange(27,38.1,0.5):
                cx,cy=c0[0]+dx,c0[1]+dy
                sc=(g[(cy+(r+2)*np.sin(th+a0)).round().astype(int),(cx+(r+2)*np.cos(th+a0)).round().astype(int)]-g[(cy+(r-2)*np.sin(th+a0)).round().astype(int),(cx+(r-2)*np.cos(th+a0)).round().astype(int)]).mean()
                if best is None or sc>best[0]: best=(sc,cx,cy,r)
    _,cx,cy,R=best
    poly=np.zeros((H,W),np.uint8); cv2.fillPoly(poly,[P[LOOPS[nm]].astype(np.int32)],1)
    poly=cv2.dilate(poly,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))>0
    rr=np.hypot(xx-cx,yy-cy)/R; hu=((xx-cx)*up2[0]+(yy-cy)*up2[1])/R      # высота над центром радужки, в радиусах
    disc=rr<1.0
    # эталоны: чистый белок и радужка
    scl_px=poly&~(rr<1.08)&(rb<46)
    Lscl=np.percentile(Lum[scl_px],75); scl_col=np.median(imf[scl_px&(Lum>Lscl-10)],0)
    ir_px=disc&(rr>0.5)&(rr<0.9)&(np.abs(hu)<0.3); Lir=np.median(Lum[ir_px])
    bandL=np.percentile(Lum[poly&(hu>0.45)&(hu<0.8)&(rr<1.3)],25)
    thrI=0.5*(Lir+bandL)
    a_dark=sm((Lscl-12-Lum)/22.0); a_skin=sm((rb-45)/13.0)
    a_out=np.maximum(a_dark,a_skin)
    a_in=sm((thrI+5-Lum)/10.0)*sm((hu-0.22)/0.12)*sm((rr-0.42)/0.1)
    a_in=np.maximum(a_in,sm((hu-0.62)/0.1))                       # выше этого радужка на фото всегда под веком/ресницами
    w_d=sm((1.04-rr)/0.08); a=a_in*w_d+a_out*(1-w_d)
    a=np.where(poly,a,1.0); alpha=np.minimum(alpha,cv2.GaussianBlur(a.astype(np.float32),(0,0),0.9))
    print(nm,"iris c (%.1f,%.1f) r %.1f | L sclera %.0f iris %.0f band %.0f | sclera rgb"%(cx,cy,R,Lscl,Lir,bandL),scl_col[::-1].round(0))
    Pl=V0[LOOPS[nm]]; oc=Pl.mean(0); R0=0.0135; rad2=R0**2-(Pl[:,0]-oc[0])**2-(Pl[:,2]-oc[2])**2; okk=rad2>(0.55*R0)**2
    ce=np.array([oc[0],float(np.median(Pl[okk,1]+np.sqrt(rad2[okk])))+0.0004/1.0917668,oc[2]])
    A2=np.array([[A[0,0],A[2,0]],[A[0,1],A[2,1]]]); xz=np.linalg.solve(A2,np.array([cx/W,cy/H])-A[3]-A[1]*(ce[1]-R0))
    gx=xz[0]-ce[0]; gz=(xz[1]-ce[2])*0.42                     # на фото она смотрит вверх в камеру; в анфас оставляем 60% этого подъёма
    gm=np.hypot(gx,gz); kk=min(1.0,0.35*R0/max(gm,1e-9)); gx*=kk; gz*=kk
    gd=np.array([gx,-np.sqrt(R0**2-gx*gx-gz*gz),gz])/R0; f0=np.array([0,-1.0,0]); vv=np.cross(f0,gd); cc=float(f0@gd)
    Kx=np.array([[0,-vv[2],vv[1]],[vv[2],0,-vv[0]],[-vv[1],vv[0],0]]); Rg=np.eye(3)+Kx+Kx@Kx/(1+cc)
    # ---- текстура глазного яблока (512, радиус радужки = 128 px), оси текстуры = оси модели (x вправо, z вверх)
    TS=1024; ty,tx=np.mgrid[0:TS,0:TS].astype(np.float32); ux=(tx-TS/2+0.5)/(TS/4); uz=(TS/2-ty-0.5)/(TS/4)
    rm=R/kpx; mx=(cx+rm*(ux*ax[0]+uz*az[0])).astype(np.float32); my=(cy+rm*(ux*ax[1]+uz*az[1])).astype(np.float32)
    tex=cv2.remap(imf,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    vis=cv2.remap(((a<0.25)&poly&(hu>-0.74)&(rr<0.97)).astype(np.float32),mx,my,cv2.INTER_LINEAR)>0.9
    rad=np.hypot(ux,uz); ang=np.arctan2(uz,ux)
    # заполнение скрытых частей радужки: по окружности из видимых
    NR,NT=150,360; pr=np.linspace(0,1.12,NR); pt=np.linspace(-np.pi,np.pi,NT,endpoint=False)
    PX=(TS/2-0.5+pr[:,None]*np.cos(pt)[None]*(TS/4)).astype(np.float32); PY=(TS/2-0.5-pr[:,None]*np.sin(pt)[None]*(TS/4)).astype(np.float32)
    pol=cv2.remap(tex,PX,PY,cv2.INTER_LINEAR); pv=cv2.remap(vis.astype(np.float32),PX,PY,cv2.INTER_LINEAR)>0.95
    for i in range(NR):
        v=pv[i]
        if v.sum()<8:
            if i>0: pol[i]=pol[i-1]
            continue
        idx=np.nonzero(v)[0]; ext=np.r_[idx-NT,idx,idx+NT]
        for ch in range(3): pol[i,:,ch]=np.interp(np.arange(NT),ext,np.tile(pol[i,idx,ch],3))
    pol=cv2.GaussianBlur(pol,(0,0),sigmaX=1.0,sigmaY=0.6)
    ri=np.clip(rad/1.12*(NR-1),0,NR-1).astype(np.float32); ti=((ang+np.pi)/(2*np.pi)*NT).astype(np.float32)%NT
    fill=cv2.remap(np.hstack([pol,pol[:,:2]]),ti,ri,cv2.INTER_LINEAR)
    visf=cv2.GaussianBlur(vis.astype(np.float32),(0,0),3)[...,None]
    iris=tex*visf+fill*(1-visf)
    # гибрид: цвета с фото (кольцевой профиль + сама картинка), чёткая структура — синтетическая
    prof=np.array([[np.median(pol[i,pv[i],ch]) if pv[i].sum()>8 else np.nan for ch in range(3)] for i in range(NR)])
    for ch in range(3):
        ok=~np.isnan(prof[:,ch]); prof[:,ch]=np.interp(np.arange(NR),np.nonzero(ok)[0],prof[ok,ch])
    prof=cv2.GaussianBlur(prof[None].astype(np.float32),(0,0),sigmaX=2.0,sigmaY=0.01)[0]
    ring=np.stack([np.interp(rad/1.12*(NR-1),np.arange(NR),prof[:,ch]) for ch in range(3)],-1)
    g_=np.random.default_rng(5 if nm=="imgL" else 6)
    fib=sum(np.sin(ang*f+g_.random()*6.28+2.0*rad*g_.normal())*a_ for f,a_ in ((23,0.5),(41,0.35),(67,0.3),(9,0.3),(97,0.2)))/1.2
    iris=(0.88*iris+0.12*ring)*(1+0.015*fib*sm((rad-0.3)/0.15)*sm((0.97-rad)/0.1))[...,None]      # почти целиком пиксели фото
    iris=np.clip(iris+0.7*(iris-cv2.GaussianBlur(iris,(0,0),16)),0,255)                              # лёгкая резкость
    PHOTO_IRIS=True
    # --- резкость: цвета и пятна — с фото, мелкие детали (волокна, край зрачка, лимб, блик) дорисованы поверх
    g_=np.random.default_rng(5 if nm=="imgL" else 6)
    nz=g_.normal(size=(96,900)).astype(np.float32); nz=cv2.GaussianBlur(np.hstack([nz,nz[:,:60]]),(0,0),sigmaX=1.1,sigmaY=14)[:,:900]
    nz2=g_.normal(size=(96,240)).astype(np.float32); nz2=cv2.GaussianBlur(np.hstack([nz2,nz2[:,:30]]),(0,0),sigmaX=1.6,sigmaY=22)[:,:240]
    nz/=nz.std(); nz2/=nz2.std()
    rI=np.clip(rad/1.05*95,0,95).astype(np.float32)
    F=cv2.remap(nz,((ang+np.pi)/(2*np.pi)*900).astype(np.float32)%899,rI,cv2.INTER_LINEAR)+0.8*cv2.remap(nz2,((ang+np.pi)/(2*np.pi)*240).astype(np.float32)%239,rI,cv2.INTER_LINEAR)
    wF=sm((rad-0.24)/0.08)*sm((0.98-rad)/0.06)
    iris=iris*(1+0.030*np.clip(F,-2.2,2.2)*wF)[...,None]
    col_w=np.exp(-((rad-0.40-0.03*np.sin(ang*7+1.3)-0.02*np.sin(ang*13))/0.035)**2); iris=iris*(1+0.035*col_w)[...,None]; iris=iris*0.94        # воротничок радужки
    lumI=iris.mean(2); cen=(rad<0.42)
    # зрачок: по самому тёмному месту фото возле центра, чёткий край
    lb=cv2.GaussianBlur(lumI,(0,0),10); lb2=np.where(rad<0.30,lb,1e9); py_,px_=np.unravel_index(np.argmin(lb2),lb2.shape)
    pux,puz=ux[py_,px_]*0.6,uz[py_,px_]*0.6; pr=np.hypot(ux-pux,uz-puz)
    pcol=np.percentile(iris[rad<0.25].reshape(-1,3),8,axis=0)*0.55
    pk=(0.90*sm((0.20-pr)/0.022))[...,None]; iris=iris*(1-pk)+pcol*pk
    # блик: там же, где самое светлое пятно на фото рядом со зрачком
    lb3=np.where((rad<0.5),cv2.GaussianBlur(lumI,(0,0),5),-1); hy,hx_=np.unravel_index(np.argmax(lb3),lb3.shape); hux,huz=0.12,0.27
    hk=(0.92*np.exp(-(((ux-hux)/0.055)**2+((uz-huz)/0.045)**2)**1.5))[...,None]; iris=iris*(1-hk)+np.array([252,250,248.])*hk
    lim=(0.16*sm((rad-0.86)/0.07)*sm((1.005-rad)/0.012))[...,None]; iris=iris*(1-lim)                                         # тонкий тёмный лимб
    iris=np.clip(iris+0.35*(iris-cv2.GaussianBlur(iris,(0,0),2.5)),0,255)
    print("   pupil at (%.2f,%.2f), highlight at (%.2f,%.2f)"%(pux,puz,hux,huz))
    # тон радужки — как на фото (медиана по видимому кольцу), оттенок — голубоватый
    rk=(rad>0.5)&(rad<0.9); cur=np.median(iris[rk].mean(1)); tgt=np.median(imf[ir_px].mean(1))
    print("   iris tone: was %.0f -> photo %.0f"%(cur,tgt), "rgb now", np.median(iris[rk],0)[::-1].round(0))
    dark=np.percentile(imf[poly].reshape(-1,3).mean(1),3); pc=np.array([0.80,0.84,0.90])*dark*0.86       # «чёрный» этого фото (с дымкой), BGR
    pk=0.0*sm((0.245-rad)/0.07)[...,None]; iris=iris*(1-pk)+pc*pk
    lk=(0.0*sm((rad-0.80)/0.12)*sm((1.03-rad)/0.05))[...,None]; iris=iris*(1-lk)                           # лимб чуть плотнее
    hx,hz=0.13,0.10; hk=(0.0*np.exp(-(((ux-hx)/0.07)**2+((uz-hz)/0.06)**2)))[...,None]; iris=iris*(1-hk)+np.array([250,248,246.])*hk   # блик
    hk2=(0.0*np.exp(-(((ux+0.33)/0.06)**2+((uz+0.30)/0.05)**2)))[...,None]; iris=iris*(1-hk2)+np.array([250,248,246.])*hk2
    out_prof=prof
    scl=scl_col[None,None,:]*(1-0.10*sm((rad-1.3)/1.2))[...,None]
    # белок — с фото там, где он виден (тени, блики, сосуды), иначе базовый цвет
    Xl=rm*ux; Zl=rm*uz; q2=np.clip(R0**2-Xl**2-Zl**2,1e-8,None); pl3=np.stack([Xl,-np.sqrt(q2),Zl],-1)@Rg.T+ce
    uvp=pl3@A[:3]+A[3]; sx=(uvp[...,0]*W).astype(np.float32); sy=(uvp[...,1]*H).astype(np.float32)
    sph=cv2.remap(imf,sx,sy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    sv=cv2.remap(((a<0.2)&poly&(rr>1.10)).astype(np.float32),sx,sy,cv2.INTER_LINEAR)
    sv=(cv2.GaussianBlur(cv2.erode(sv,np.ones((5,5),np.uint8)),(0,0),5)*sm((rad-1.04)/0.08)*sm((1.95-rad)/0.15)*(Xl**2+Zl**2<R0**2*0.9))[...,None]
    scl=scl*(1-sv)+sph*sv
    k=sm((rad-0.985)/0.04)[...,None]; full=iris*(1-k)+scl*k
    cv2.imwrite(S+"eye_tex_%s.png"%nm,np.clip(full,0,255).astype(np.uint8))
    out[nm]={"c":[float(cx),float(cy)],"r":float(R),"r_m":float(rm),"sclera":scl_col[::-1].tolist(),"ce":ce.tolist(),"g":[float(gx),float(gz)]}
    x0,y0=int(cx-80),int(cy-55); crop=imf[y0:y0+110,x0:x0+160]; al=alpha[y0:y0+110,x0:x0+160,None]
    comp=crop*al+np.array([0,255,0],np.float32)*(1-al)
    dbg.append(np.vstack([cv2.resize(x.astype(np.uint8),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC) for x in (crop,comp)]))
import os
if os.path.exists(S+"photo_fix_hd.jpg"):
    hd=cv2.imread(S+"photo_fix_hd.jpg"); a2=cv2.resize((alpha*255).astype(np.float32),(hd.shape[1],hd.shape[0]),interpolation=cv2.INTER_CUBIC)
    rgba=np.dstack([hd,np.clip(a2,0,255)]).astype(np.uint8)
else: rgba=np.dstack([imf,alpha*255]).astype(np.uint8)
cv2.imwrite(S+"eye_decal.png",rgba)
json.dump(out,open(S+"eye_fix.json","w"))
cv2.imwrite(S+"eye_dbg.jpg",np.hstack(dbg),[cv2.IMWRITE_JPEG_QUALITY,88])
t=[cv2.resize(cv2.imread(S+"eye_tex_%s.png"%n)[192:832,192:832],(560,560),interpolation=cv2.INTER_AREA) for n in ("imgL","imgR")]; cv2.imwrite(S+"eye_tex_dbg.jpg",np.hstack(t))
