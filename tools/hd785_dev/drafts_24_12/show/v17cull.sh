#!/bin/bash
cd /home/user/my-project
flock $R/heavy.lock python3 tools/hd785_dev/show/view_cull.py $R/show/show_v17.blend $R/show/v17_view.blend > $R/show/v17_cull.log 2>&1; echo "код $?"
