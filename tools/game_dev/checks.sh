. @S@/env.sh; L=$S/m48/log/checks.txt; echo "начало $(date -u +%T)" > $L
bash $S/m48/sv.sh; echo "sv $(date -u +%T)" >> $L
bash $S/m48/ft.sh a; echo "ft $(date -u +%T)" >> $L
bash $S/m48/lt.sh a; echo "lt $(date -u +%T)" >> $L
T=300 bash $S/m48/st.sh st_a --load=91.7 --wet=0.75 --passes=1; echo "st $(date -u +%T)" >> $L
bash $S/m48/wt.sh a; echo "wt $(date -u +%T)" >> $L
