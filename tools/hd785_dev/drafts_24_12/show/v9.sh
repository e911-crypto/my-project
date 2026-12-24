cd /home/user/my-project; set -e
flock $R/heavy.lock env WHOLE=stairway,guards,cowl,exterior,cab,front_support,deck,deck_rails,body python3 tools/hd785_dev/show/swap_units.py $R/show/show_v9a.blend $R/show/show_v8.blend $R/show/f_body.blend $R/front/n8/f_sup.blend:front_support $R/show/f_exterior.blend:exterior $R/ag_front/f_stairway.blend:stairway $R/ag_front/f_guards.blend:guards $R/ag_front/f_cowl.blend:cowl $R/ag_front/f_cab.blend:cab $R/ag_front/f_cooling.blend:cooling $R/front/f_deck.blend > $R/show/v9_swap.log 2>&1
flock $R/heavy.lock python3 tools/hd785_dev/engine/install_nameplate.py $R/show/show_v9a.blend $R/show/man_new.blend $R/show/show_v9.blend > $R/show/v9_plate.log 2>&1
flock $R/heavy.lock python3 $R/show/dup.py $R/show/show_v9.blend > $R/show/v9_dup.log 2>&1
flock $R/heavy.lock python3 tools/hd785_dev/show/view_cull.py $R/show/show_v9.blend $R/show/v9_std.blend > $R/show/v9_cull.log 2>&1
