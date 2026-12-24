import os
import re,math
src=open('mk.py').read(); ns={}
exec(src[:src.index("Y='#fdf650'")],ns); FF=ns['FF']
O=[(477,79,360,153,25),(368,99,300,203,36),(291,160,255,277,36),(236,233,238,354,34),(196,317,238,434,38),(182,404,243,516,42),(187,497,268,590,42),(209,587,313,664,44),(248,671,367,729,46),(304,744,437,768,46)]
I=[(396,163,322,203,22),(338,219,268,275,25),(301,283,247,344,27),(283,350,240,420,30),(279,422,250,502,31),(293,490,276,572,28),(312,556,318,642,30),(345,614,363,697,31),(395,661,432,742,33)]
def leaf(tx,ty,bx,by,w,inner):
    dx,dy=bx-tx,by-ty; L=math.hypot(dx,dy); ux,uy=dx/L,dy/L; nx,ny=-uy,ux; k=0.57*w; bx-=dx*.055; by-=dy*.055; dx*=.945; dy*=.945
    P=lambda t,o:f'{tx+dx*t+nx*o:.1f} {ty+dy*t+ny*o:.1f}'
    s=1 if inner else -1; a,b=k*1.12,k*0.88
    if s<0: a,b=b,a
    return f'M{tx} {ty}C{P(.28,a*.95)} {P(.74,a*1.05)} {bx} {by}C{P(.80,-b*1.05)} {P(.34,-b*.95)} {tx} {ty}z'
lv=''.join(leaf(*q,False) for q in O)+''.join(leaf(*q,True) for q in I)
stem='M338 182C262 262 236 344 238 420C241 560 326 700 440 762C490 788 540 794 589 795'
# ветвь, утолщающаяся к основанию, и хвост за перекрестьем
base='M432 754C486 782 540 790 589 789C628 791 660 797 678 812C690 824 680 842 662 841C640 838 628 806 589 801C538 800 484 790 430 763z'
half=f'<path d="{lv}" fill="url(#gd)"/><path d="{stem}" fill="none" stroke="url(#gd)" stroke-width="4.6" stroke-linecap="round"/><path d="{base}" fill="url(#gd)"/>'
BB='M606 194C560 204 519 255 520 316C521 362 539 392 539 432C539 466 520 485 491 485C460 485 428 474 393 454C424 500 468 546 526 546C580 546 611 512 610 462C609 398 556 350 556 282C555 242 575 210 606 194z'
BR='M606 194C575 210 555 242 556 282C556 350 609 398 610 462'
GB='M629 213C627 262 640 300 664 335C692 375 709 405 711 452C742 424 765 370 765 303C795 366 790 440 750 500C706 566 625 598 535 578C600 572 653 535 654 470C655 395 603 342 604 274C604 246 614 226 629 213z'
GR='M629 213C614 226 604 246 604 274C603 342 655 395 654 470C653 535 600 572 535 578'
gr=lambda i,y0,y1,st:f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="0" y1="{y0}" x2="0" y2="{y1}">'+''.join(f'<stop offset="{o}" stop-color="{c}"'+(f' stop-opacity="{a}"' if a<1 else '')+'/>' for o,c,a in st)+'</linearGradient>'
D=gr('gd',79,842,[(0,'#86704f',1),(.18,'#a5834f',1),(.34,'#c9a35c',1),(.46,'#e6c27a',1),(.55,'#c8a35d',1),(.70,'#94733f',1),(.84,'#6d5232',1),(1,'#46301f',1)])
D+=gr('b1',194,546,[(0,'#55baf4',1),(.35,'#3b8af0',1),(.62,'#1f49ee',1),(.85,'#0606f2',1),(1,'#0202e6',1)])+gr('b2',194,546,[(0,'#1f4366',1),(.3,'#24548c',.95),(.52,'#2f6fd0',.7),(.74,'#3f93ec',.95),(1,'#49a5ee',1)])+gr('b3',362,444,[(0,'#3f9ef2',1),(.55,'#1c4bee',1),(1,'#0404e8',1)])
D+=gr('g1',213,590,[(0,'#5dc04a',1),(.45,'#4fa94a',1),(1,'#3f9145',1)])+gr('g2',213,580,[(0,'#3a8a3f',1),(.4,'#3f9443',.95),(.62,'#4fae48',.6),(.8,'#63c552',1),(1,'#3f9145',.3)])+gr('g3',263,346,[(0,'#60c34d',1),(1,'#3f9145',1)])+gr('o1',40,190,[(0,'#f0b03c',1),(1,'#eda436',1)])+gr('o2',40,190,[(0,'#e8823a',1),(1,'#e39a45',1)])
s=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1179 917"><defs><style>{FF}</style>{D}<clipPath id="cb"><path d="{BB}"/></clipPath><clipPath id="cg"><path d="{GB}"/></clipPath><filter id="s" filterUnits="userSpaceOnUse" x="350" y="150" width="500" height="480"><feGaussianBlur stdDeviation="2.2"/></filter><filter id="s1" filterUnits="userSpaceOnUse" x="350" y="150" width="500" height="480"><feGaussianBlur stdDeviation=".9"/></filter></defs>
<g>{half}</g><g transform="translate(1178 0) scale(-1 1)">{half}</g>
<path d="{BB}" fill="url(#b1)"/><g clip-path="url(#cb)"><path d="{BR}" fill="none" stroke="url(#b2)" stroke-width="25" filter="url(#s)"/><path d="M604 405C628 500 592 547 526 547C500 547 480 539 462 529C495 540 524 540 546 531C588 515 603 470 604 405z" fill="#459fee" filter="url(#s1)"/></g><ellipse cx="457" cy="403" rx="34.5" ry="42" transform="rotate(-17 457 403)" fill="url(#b3)"/>
<path d="{GB}" fill="url(#g1)"/><g clip-path="url(#cg)"><path d="{GR}" fill="none" stroke="url(#g2)" stroke-width="25" filter="url(#s)"/></g><ellipse cx="713" cy="304.500" rx="34.5" ry="42" transform="rotate(-17 713 304.500)" fill="url(#g3)"/>
<path fill="url(#o1)" d="M543 54Q573 45 603 40C597 86 603 140 632 186C607 172 588 144 575 112Q560 82 543 54z"/><path fill="url(#o2)" d="M611 41Q630 44 648 53C636 82 625 114 621 149C608 116 605 78 611 41z"/><path fill="url(#o1)" d="M576 128Q585 144 598 156Q594 172 595 189L570 195Q577 162 576 128z"/><path fill="url(#o2)" d="M602 160Q610 172 622 185L600 189Q600 174 602 160z"/>
<g font-family="Mo" fill="#26324f" text-anchor="middle"><text x="590" y="668" font-size="102" font-weight="700" textLength="238">GRT</text><text x="594" y="716" font-size="42.5" font-weight="600" textLength="287">O‘ZBEKISTON</text><text x="594" y="763" font-size="42.5" font-weight="600" textLength="186">YOSHLIK</text></g></svg>'''
open('l2.svg','w').write(s)
