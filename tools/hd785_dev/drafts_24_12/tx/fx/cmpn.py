import bpy,os,re,collections
R=os.environ["R"]; base=lambda n:re.sub(r"\.\d{3}$","",n); F=("C0110-019006","C0120-009001","L3200-002001")
def names(f):
    with bpy.data.libraries.load(f) as (a,b): return collections.Counter(base(n) for n in a.objects if base(n).endswith(F))
o=names(R+"/show/show_v13.blend"); n=names(R+"/tx/fx/rs.blend")
print("ИТОГ было",sum(o.values()),"стало",sum(n.values()))
for k in sorted(set(o)|set(n)):
    if o[k]!=n[k]: print("ИТОГ",k,o[k],"→",n[k])
