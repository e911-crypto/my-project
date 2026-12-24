cd /home/user/my-project
RX=1500 RY=1050 SPP=64 SKY=4.2 SUN=7.5 SUNSIDE=-1 VIEWS=opora,hvost CAMS="opora=4.3,-0.5,2.75,1.8,-2.05,2.9,45;hvost=-4.9,7.0,3.7,-2.6,4.75,3.6,45" python3 tools/hd785_dev/show/photo_view.py $R/show/fr12.blend $R/show/p1b_ > $R/show/p1c.log 2>&1
RX=1500 RY=1050 SPP=64 SKY=3.0 SUN=6.5 VIEWS=tabl CAMS="tabl=2.05,-5.75,3.15,1.86,-4.53,2.93,85" python3 tools/hd785_dev/show/photo_view.py $R/show/fr12.blend $R/show/p1b_ >> $R/show/p1c.log 2>&1
grep DONE $R/show/p1c.log
