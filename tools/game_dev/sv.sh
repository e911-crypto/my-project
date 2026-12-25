. @S@/env.sh; export XDG_DATA_HOME=$S/m48/xdg_sv; rm -rf $XDG_DATA_HOME; cd $S/m48/game; G=$S/godot48/Godot_v4.8-stable_linux.x86_64

C="--shot=none --hour=10 --month=1 --weather=clear --nohud --gfx=2 --soiltest"
timeout 300 $G --headless --path . --fixed-fps 24 -- $C --newgame --save > $S/m48/log/jan1.txt 2>&1; echo rc $? >> $S/m48/log/jan1.txt
timeout 300 $G --headless --path . --fixed-fps 24 -- $C --fromsave --check > $S/m48/log/jan2.txt 2>&1; echo rc $? >> $S/m48/log/jan2.txt
