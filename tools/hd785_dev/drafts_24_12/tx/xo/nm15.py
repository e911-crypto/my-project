import bpy,os,re,collections
R=os.environ["R"]
with bpy.data.libraries.load(R+"/show/show_v15.blend") as (a,b): N=list(a.objects)
open(R+"/show/names_v15.txt","w").write("\n".join(N))
C=collections.Counter(re.sub(r"\.\d{3}$","",n) for n in N if re.search(r"@(J3630-009002|J3100-118001|H3410-03600[1-6])|frame_steer|сварные швы короб",n))
for k,v in sorted(C.items(), key=lambda t:t[0].split("@")[-1]):
    if not re.search("H3410-03600[13]$",k) or "НЕТ" in k: print("Ы",v,k[:150])
