#!/bin/bash
# wait.sh <сек> — дождаться, пока сервер кадров примет команду и освободится
cd /tmp/claude-0/s/718508550657/scratchpad/m48; for i in $(seq 1 $(($1*2))); do [ ! -f pic/srv/cmd.txt ] && exit 0; sleep .5; done; echo ДОЛГО; exit 1
