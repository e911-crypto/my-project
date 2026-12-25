"""geo.pkl → сжатые массивы для просмотра (view.py): slim.py <geo.pkl> <вывод.npz>"""
import sys, pickle, numpy as np, rm_mats, rm_tools, rm_shop_parts
try: import rm_store_parts
except ImportError: pass
R = pickle.load(open(sys.argv[1], "rb"))["R"]; P, N, F, M, U = [], [], [], [], []; n = 0
for c in R.items: P.append(np.asarray(c["P"], "f4")); F.append(c["F"].astype("i4") + n); M.append(c["M"].astype("i4")); U.append(np.asarray(c["UV"], "f4")); n += len(c["P"])
np.savez(sys.argv[2], P=np.concatenate(P), F=np.concatenate(F), M=np.concatenate(M), U=np.concatenate(U), names=np.array(R.mats)); print("ок", n)
