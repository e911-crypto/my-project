import bpy, os, re, collections, json
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/show/show_v11.blend"); b=lambda n: re.sub(r"\.\d{3}$","",n)
C={c.name:len(c.objects) for c in bpy.data.collections}; print(C)
ch=collections.Counter(b(o.name) for o in bpy.data.collections["chassis"].objects)
with bpy.data.libraries.load(R+"/frame_b12/frame_v3.blend") as (s,d): F=collections.Counter(b(n) for n in s.objects)
figs=lambda c: collections.Counter(n.split("@")[-1] for n in c.elements() if "@" in n)
print("рама b12:",sum(F.values()),dict(figs(F).most_common(12)),[n for n in F if "@" not in n][:12]); fk=[n for n in ch if n in F]; print("общих имён",len(fk),"в шасси всего",sum(ch.values())); print("в раме, но не в шасси:",[n for n in F if n not in ch][:30])
print("шасси J3100, которых нет в раме b12:",[n for n in ch if "J3100" in n and n not in F][:30]); print("прочие frame:",[n for n in ch if n.startswith("frame") and n not in F][:20])
