. @S@/env.sh; V=$R/v23
while ! grep -q "build rc" $R/frame21/build.log; do sleep 2; done; grep -q "build rc 0" $R/frame21/build.log || { echo "рама не собрана" > $V/go.done; exit 1; }
RENAME=frame_v3=frame_weldment KEEP='^bushing@561-40-(61330|41120)@' python3 tools/hd785_dev/show/swap_units.py $V/a.blend $R/show/show_v22.blend $R/frame21/frame_v3.blend:chassis $R/fig230/all.blend:electrical > $V/swap.log 2>&1; echo "rc $?" >> $V/swap.log
python3 tools/hd785_dev/show/replace_parts.py $V/a.blend $R/show/show_v23.blend $R/frame21/tk.blend '^hydtank_r_plate_in@' > $V/rep.log 2>&1; echo "rc $?" >> $V/rep.log
python3 $V/cut.py $R/show/show_v23.blend $V/cut.blend > $V/cut.log 2>&1; echo done > $V/go.done
