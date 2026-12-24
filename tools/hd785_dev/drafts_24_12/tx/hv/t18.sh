#!/bin/bash
# клапан подъёма 701-37-27000 + гидробак с верными отверстиями плиты -> show_v18
cd /home/user/my-project
flock $R/heavy.lock python3 tools/hd785_dev/show/swap_units.py $R/show/show_v18.blend $R/show/show_v17.blend $R/tx/hv/hv.blend:hyd_hoist_valve $R/tx/dv/tk.blend:chassis > $R/tx/hv/t18.log 2>&1; echo "код $?"
