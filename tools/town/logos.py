import cv2,numpy as np,base64,json,sys,glob
sys.path.insert(0,os.environ['S']+'/scan/logo/py')
import potrace
A=os.environ['S']+'/merge/game/assets/'
f64=lambda p:base64.b64encode(open(glob.glob(p,recursive=True)[0],'rb').read()).decode()
FF=''.join(f"@font-face{{font-family:'{n}';font-weight:{w};font-style:{st};src:url(data:font/woff2;base64,{f64(p)}) format('woff2');unicode-range:{u}}}" for n,w,st,p,u in [
 ('Ar',700,'italic','**/arimo-cyrillic-700-italic.woff2','U+0400-04FF'),('Ar',700,'italic','**/arimo-latin-700-italic.woff2','U+0000-00FF,U+2000-206F'),('Ar',700,'normal','**/arimo-latin-700-normal.woff2','U+0000-00FF'),
 ('Mo',700,'normal','**/montserrat-latin-700-normal.woff2','U+0000-00FF,U+2000-206F,U+02BB-02BC'),('Mo',600,'normal','**/montserrat-latin-600-normal.woff2','U+0000-00FF,U+2000-206F,U+02BB-02BC')])
Y='#fdf650'; SK='#3f93db'; NV='#251568'
L1=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1431 993"><defs><style>{FF}</style><clipPath id="r"><rect width="1431" height="993" rx="46"/></clipPath><linearGradient id="g" x1="0" x2="1"><stop offset=".24" stop-color="{SK}"/><stop offset=".45" stop-color="#2d65b3"/><stop offset=".62" stop-color="#253d92"/><stop offset=".78" stop-color="{NV}"/></linearGradient></defs>
<g clip-path="url(#r)"><rect width="1431" height="993" fill="{NV}"/><path fill="{SK}" d="M0 0H910L760 130 690 300 650 480 560 520 515 556 490 590 480 640 350 720V770H0z"/>
<g fill="{Y}"><path d="M328 242H348V224H592V120H722C740 80 752 48 775 32 800 17 830 10 865-2H956C982 6 998 22 1010 46L1069 162 1071 126 1086 128 1106 127C1130 140 1142 160 1158 188L1198 232 1238 215Q1252 214 1247 225L1181 300Q1162 319 1131 321 1102 320 1086 308L1044 282 1055 205 1034 198 886 55 797 180 764 250V398L750 437H716V475L741 483 770 499V463H831V577H770V548L755 546 716 530H580L546 546 523 548V577H462V463H523V500L546 485 577 475V437H328z"/>
<path d="M745 448L785 366H1172L1222 313H1368L1379 298V333H1255L1209 411H1237L1271 343H1333L1343 393H1355L1362 429H1385L1416 570H1425V598H1362L1272 640 1179 572H1158V610H1094L1087 587H1051L958 640 945 497 950 484z"/><circle cx="958" cy="583" r="93"/><circle cx="1272" cy="585" r="92.5"/>
<path d="M30 513H137V117H210V513L253 588H345V563H498V615H567V600H628V615H654V681H483V697C505 699 518 712 518 733S506 768 492 768H193C178 766 167 752 167 733S181 698 201 697V681H48V617z"/></g>
<rect y="766" width="1431" height="42" fill="#fff"/><rect y="808" width="1431" height="185" fill="url(#g)"/><text x="24" y="935" font-family="Ar" font-weight="700" font-style="italic" font-size="109" fill="#fff" textLength="1370" lengthAdjust="spacingAndGlyphs">Горно-рудные технологии</text></g></svg>'''
L3=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 897 636"><defs><style>{FF}</style><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#0a9ae2"/><stop offset=".5" stop-color="#1259ae"/><stop offset=".78" stop-color="#1f2c86"/><stop offset="1" stop-color="#26126b"/></linearGradient></defs><g fill="#1f1a19"><path d="M5 0H70V147L205 0H292L168 130 298 333H215L123 178 70 231V333H5z"/><path d="M333 0H575V55H398V130H564V185H398V277H582V333H333z"/><path d="M638 0H702L837 226V0H897V333H832L697 115V333H638z"/></g><rect y="371" width="897" height="265" rx="28" fill="url(#g)"/><text x="48" y="591" font-family="Ar" font-weight="700" font-size="240" fill="#fff" textLength="822" lengthAdjust="spacingAndGlyphs">GROUP</text></svg>'''
open('l1.svg','w').write(L1); open('l3.svg','w').write(L3)
# GRT: контуры трассировкой по маске ×4, заливка — сглаженный цвет самих фигур
im=cv2.imread(A+'logo_yoshlik.jpg').astype(np.float32); im[:40][im[:40].min(-1)>235]=255; h,w=im.shape[:2]; K=4
up=cv2.resize(im,None,fx=K,fy=K,interpolation=cv2.INTER_CUBIC); d=np.clip((250-up.min(-1))/255,0,1); hsv=cv2.cvtColor(np.clip(up,0,255).astype('u1'),cv2.COLOR_BGR2HSV); Hh,Ss=hsv[...,0].astype(int),hsv[...,1]
txt=np.zeros((h*K,w*K),bool); txt[588*K:778*K,440*K:742*K]=1; txt[588*K:600*K,440*K:742*K]&=~((Hh>40)&(Hh<85)&(Ss>70))[588*K:600*K,440*K:742*K]
txt&=~((Hh<32)&(Ss>55)&(up.max(-1)<200)&(np.arange(h*K)[:,None]>764*K))
# порог: половина контраста с фоном своей фигуры
loc=cv2.dilate(cv2.GaussianBlur(d,(0,0),3),np.ones((41,41))); m=(d>np.clip(loc*0.5,0.12,0.45))&~txt; m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_OPEN,np.ones((3,3),'u1')); n,lab,st,_=cv2.connectedComponentsWithStats(m)
for i in range(1,n):
    if st[i,4]<700: m[lab==i]=0
m=(cv2.GaussianBlur(m.astype(np.float32),(0,0),2.6)>0.5)
pl=potrace.Bitmap(~m.astype(bool)).trace(turdsize=200,alphamax=1.15,opttolerance=0.6); D=''
for c in pl:
    D+=f'M{c.start_point.x/K:.2f} {c.start_point.y/K:.2f}'
    for s in c.segments:
        D+=(f'L{s.c.x/K:.2f} {s.c.y/K:.2f}L{s.end_point.x/K:.2f} {s.end_point.y/K:.2f}' if s.is_corner else f'C{s.c1.x/K:.2f} {s.c1.y/K:.2f} {s.c2.x/K:.2f} {s.c2.y/K:.2f} {s.end_point.x/K:.2f} {s.end_point.y/K:.2f}')
    D+='z'
print('контуров',len(pl))
# цвет: только внутренность фигур, наружу продолжается ближайшим
inn=cv2.erode(m.astype('u1'),np.ones((17,17),'u1')); mm=cv2.resize(inn,(w*2,h*2),interpolation=cv2.INTER_AREA); src=cv2.resize(im,(w*2,h*2),interpolation=cv2.INTER_CUBIC); src=cv2.bilateralFilter(src,9,22,5)
from scipy import ndimage as nd
lb=cv2.resize(cv2.connectedComponents(m.astype('u1'))[1].astype(np.float32),(w*2,h*2),interpolation=cv2.INTER_NEAREST); idx=nd.distance_transform_edt(mm==0,return_distances=False,return_indices=True); src=src[idx[0],idx[1]]
num=cv2.GaussianBlur(src*mm[...,None],(0,0),2.2); den=cv2.GaussianBlur(mm.astype(np.float32),(0,0),2.2)[...,None]; q=np.where(den>.05,num/np.maximum(den,.05),src); q=q[idx[0],idx[1]]*(mm==0)[...,None]+q*(mm>0)[...,None]; q=cv2.medianBlur(np.clip(q,0,255).astype('u1'),5); cv2.imwrite('fill.png',q); F=base64.b64encode(open('fill.png','rb').read()).decode()
L2=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}"><defs><style>{FF}</style><clipPath id="c"><path fill-rule="evenodd" clip-rule="evenodd" d="{D}"/></clipPath></defs><image xlink:href="data:image/png;base64,{F}" width="{w}" height="{h}" preserveAspectRatio="none" clip-path="url(#c)"/><g font-family="Mo" fill="#26324f" text-anchor="middle"><text x="590" y="668" font-size="102" font-weight="700" textLength="238">GRT</text><text x="594" y="716" font-size="42.5" font-weight="600" textLength="287">O‘ZBEKISTON</text><text x="594" y="763" font-size="42.5" font-weight="600" textLength="186">YOSHLIK</text></g></svg>'''
open('l2.svg','w').write(L2)
