cd /tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
export PYTHONPATH=$PWD/bpy_site
python3 nw/pose_sit.py -- nw/figure_grt_168.blend nw/figure_sit.blend > nw/pose2.log 2>&1 && echo POSE_OK
date +%s > nw/sit2k_t0
python3 nw/rc.py -- nw/figure_sit.blend s2k 0 -0.22 0.66 4.0 front 836 1024 16 > nw/s2k.log 2>&1 && echo S2K_OK
