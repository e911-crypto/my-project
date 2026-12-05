import json, urllib.request, os, sys
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) game-texture-fetch"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120)
IDS = ["linoleum_brown", "old_linoleum_flooring_01", "floor_tiles_06", "interior_tiles", "long_white_tiles", "anti_skid_tiles",
       "hinoki_planks", "coated_pine", "laminate_floor_02", "plaster_grey_04", "painted_plaster_wall", "hangar_concrete_floor",
       "painted_concrete", "metal_plate", "fabric_pattern_05", "brown_leather", "corrugated_iron_02", "granite_tile"]
OUT = "game/assets/textures"
for i in IDS:
    d = json.load(get("https://api.polyhaven.com/files/" + i))
    os.makedirs(os.path.join(OUT, i), exist_ok=True)
    for key, name, res in (("Diffuse", "diff", "2k"), ("nor_gl", "nor", "2k"), ("Rough", "rough", "1k")):
        if key not in d: print("нет", i, key); continue
        url = d[key][res]["jpg"]["url"]
        dst = os.path.join(OUT, i, name + ".jpg")
        if not os.path.exists(dst): open(dst, "wb").write(get(url).read())
    print("ок", i, sum(os.path.getsize(os.path.join(OUT, i, f)) for f in os.listdir(os.path.join(OUT, i))) // 1024, "КБ")
