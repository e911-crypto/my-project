python3 $R/tx/mnt/tf.py > $R/tx/mnt/tf.log 2>&1 || exit 1
export BLEND=$R/tx/mnt/tf.blend DEPTH=0.3; Q=tools/blender/qa/overlap.py
A=u_mount B=u_mount,u_tx,u_tc,u_ctrl,frame,eng,mnt TOP=120 python3 $Q > $R/tx/mnt/ov_tf_m.txt 2>&1
A=u_tx,u_tc,u_ctrl B=frame,eng,mnt TOP=120 python3 $Q > $R/tx/mnt/ov_tf_u.txt 2>&1
