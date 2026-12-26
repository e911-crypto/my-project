# дождаться сервера, прожить 4 минуты дождя, пересчитать кабины
cd /tmp/claude-0/s/718508550657/scratchpad/m48
until grep -aq "ЖДУ КОМАНД" log/ssn_srv.txt 2>/dev/null; do sleep 1; done
printf 'scale 1.0\nrun %s/pit/live.gd 4 20 12 rain\n' $PWD > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
until grep -aq "^ЖИВОЙ КАРЬЕР" log/ssn_srv.txt; do sleep 1; done
printf 'run %s/pit/cabs.gd\nrun %s/pit/grates.gd\n' $PWD $PWD > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
