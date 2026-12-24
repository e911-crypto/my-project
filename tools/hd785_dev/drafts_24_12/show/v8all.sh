cd /home/user/my-project
flock $R/heavy.lock python3 $R/show/dup.py $R/show/show_v8.blend > $R/show/v8_dup.log 2>&1
flock $R/heavy.lock python3 tools/hd785_dev/show/view_cull.py $R/show/show_v8.blend $R/show/v8_std.blend > $R/show/v8_cull.log 2>&1
VIEWS=std_left SKY=3.1 SUN=7.2 bash $R/show/r8.sh $R/show/v8_std.blend $R/show/v8t_ 960 640 14
