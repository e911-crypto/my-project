import bpy, os, re, collections
R=os.environ["R"]; fig=lambda n: (re.sub(r"\.\d{3}$","",n).split("@")+["","",""])[2][:22]
with bpy.data.libraries.load(R+"/show/show_v12.blend") as (s,d): F=collections.Counter(fig(n) for n in s.objects)
print("в самосвале гидр./баки:",{k:v for k,v in sorted(F.items()) if re.match(r"H|D0|L|J36",k)})
for f in ("hydraulics","rear_axle_v3","rear_v3","front_v3"):
    with bpy.data.libraries.load("assets_src/hd785_scene/wip/%s.blend"%f) as (s,d): c=collections.Counter(fig(n) for n in s.objects); print(f,list(s.collections),sum(c.values()),dict(c.most_common(16)))
