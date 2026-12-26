# hl.sh <сценарий.gd> [слова] — выполнить сценарий сервера кадров в мире без экрана (отдельный запуск, ≈ 45 с): static func run(m, args)
cd /tmp/claude-0/s/718508550657/scratchpad/m48; n=${N:-hl}; mkdir -p pic/$n; rm -f pic/$n/cmd.txt; echo "run $PWD/pit/$*" > pic/$n/cmd.txt; echo quit >> pic/$n/cmd.txt
XDG_DATA_HOME=$PWD/xdg_$n timeout ${T:-100} ../godot48/Godot_v4.8-stable_linux.x86_64 --headless --path game --fixed-fps 24 -- --shot=none --newgame --month=6 --nohud --gfx=2 --seasons=$PWD/pic/$n --states= --view=0,-990,0,0,5,10 --watch=1 > log/$n.txt 2>&1
sed 's/\x1b\[[0-9;]*m//g' log/$n.txt | grep -a "${G:-RUN\|SCRIPT ERROR}" -A${A:-400} | head -${L:-200}
