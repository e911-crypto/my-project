import bpy,sys,re
from collections import Counter
C=[]
for f in sys.argv[1:3]:
    with bpy.data.libraries.load(f) as (a,d): C.append(Counter(re.sub(r"\.\d+$","",n) for n in a.objects))
for k in sorted(set(C[0])|set(C[1])):
    if C[0][k]!=C[1][k]: print(k,C[0][k],"→",C[1][k])
