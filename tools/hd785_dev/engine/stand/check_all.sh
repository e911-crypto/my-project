#!/bin/bash
cd /tmp/claude-0/s/704453742176/scratchpad/eng3; : > chk_b1.log
SKIP=injection_tube,fuel_rail,fuel_flow,fuel_press,fuel_supply,fuel_drive_,fuel_pump_coupling@6219-71-3140@A4010-001006,intake_ NB=400 python3 chk.py b1 hd785_intake:build_intake,hd785_eng_fuelsup:build,hd785_eng_spill:build,hd785_eng_blockcov:build,hd785_eng_injection:build,hd785_eng_pumpdrive:build > chk_b1.log 2>&1; echo "КОНЕЦ код $?" >> chk_b1.log
