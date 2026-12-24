p="/home/user/my-project/tools/blender/hd785_hyd_demand.py"; t=open(p).read()
def r(a,b):
    global t
    assert t.count(a)==1,(t.count(a),a[:70]); t=t.replace(a,b)
r("    return SD.smax(d, -c, 1.5)\n","""    # каналы портов — насквозь до грани (на 1 мм уже расточки): иначе полости — отдельные внутренние оболочки, и отливка берёт только наружную
    for uc, vc in PORT_AB.values():
        c = np.minimum(c, np.maximum(np.hypot(u - uc, v - vc) - 16.0, np.maximum(-9.0 - w, w - 14.0)))
    for uc, wc, rc, v1 in ((PORT_C[0], PORT_C[1], 21.0, 20.0), (PORT_E[0], PORT_E[1], 16.0, 20.0), (PORT_F[0], PORT_F[1], 13.0, 20.0), (PORT_D[0], PORT_D[1], 7.0, 75.0)):
        c = np.minimum(c, np.maximum(np.hypot(u - uc, w - wc) - rc, np.maximum(-9.0 - v, v - v1)))
    return SD.smax(d, -c, 1.5)
""")
# разгрузочный клапан: окна режутся до шестигранника и резьбы
i=t.index("    FST.hex_body(bm, V3(W(-49.0, *RLF))"); j=t.index("    #                                                                                   6 окон слива"); k=t.index('    ob(F8, "relief1"'); h=t[i:j]; t=t[:i]+t[j:k]+h+t[k:]
open(p,"w").write(t)
