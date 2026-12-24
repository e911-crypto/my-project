cd /home/user/my-project; bash $R/n10/lastxs.sh
B=$(grep -a "xs_sensor_cable" $R/ex/push.log | grep -av "exhaust_temp_sensor\|xs_clip" | awk '$1>0.45' | wc -l); echo "лишних касаний кабелей: $B"
if [ "$B" = 0 ]; then bash $R/n10/truck11.sh; else echo СТОП; fi
