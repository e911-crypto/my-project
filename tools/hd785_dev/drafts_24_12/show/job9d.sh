cd /home/user/my-project
WHOLE=body,deck,deck_rails flock $R/heavy.lock python3 tools/hd785_dev/show/swap_units.py $R/show/show_v9d.blend $R/show/show_v9c.blend $R/show/f_body2.blend $R/front/f_deck.blend:deck $R/front/f_rails.blend:deck_rails > $R/show/sw9d.log 2>&1
BLEND=$R/show/show_v9d.blend A=body,deck,deck_rails B= DEPTH=1.6 TOP=120 flock $R/heavy.lock python3 tools/blender/qa/overlap.py > $R/show/ov9d.txt 2>&1
