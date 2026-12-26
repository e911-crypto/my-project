# prof.sh <pid> <число проб> — стеки занятых потоков (gdb)
for i in $(seq 1 ${2:-8}); do gdb -p $1 -batch -nx -ex "set pagination off" -ex "thread apply all -s bt 9" 2>/dev/null > /tmp/claude-0/s/718508550657/scratchpad/m48/pit/bt_$i.txt; sleep 0.7; done
