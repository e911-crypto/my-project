. @S@/env.sh; export XDG_DATA_HOME=$S/int48/xdg
bash $S/int48/g.sh camp2 900 --shot=none > $S/int48/log/out_camp2.txt 2>&1; echo "запуск игры: $(tail -1 $S/int48/log/out_camp2.txt), ошибок скриптов $(grep -a -c 'SCRIPT ERROR\|Parse Error' $S/int48/log/g_camp2.txt) $(date +%T)" > $S/int48/log/game1.txt
