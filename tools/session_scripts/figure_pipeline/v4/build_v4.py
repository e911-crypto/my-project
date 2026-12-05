import sys, json
sys.path.insert(0, "/home/user/my-project/tools/blender")
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/v4/"
UP = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/"
import heads2 as H
import heads_game as G
H.U = UP; H.TEX = S; G.OUT = S
H.PEOPLE["head_a4"] = dict(H.PEOPLE["head_a"])
data = json.load(open(S + "landmarks_v4.json"))
lmk = json.load(open("/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/landmarks.json"))
data["_tess"] = lmk["_tess"]; data["_oval"] = lmk["_oval"]
G.make_game("head_a4", data)
