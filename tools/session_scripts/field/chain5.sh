#!/bin/bash
# строго по одному: после всех очередей — заново полевое ТО, затем разбор застревания №715 и проверка сохранения агрегатов (без графики)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while pgrep -f "chain.sh|chain2.sh|chain3.sh|chain4.sh" >/dev/null; do sleep 15; done
rm -f $S/field/to_*.png; $S/field/run.sh to 2.0 8.7,8.95,9.2,9.55,9.75,9.95 -412,g7,-246,-386,g1.2,-217 --to=715::field --watch=715,ПРМ,ZL50G-1
