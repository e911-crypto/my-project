cd /tmp/claude-0/s/718508550657/scratchpad/m48
while IFS='|' read -r L V N; do
  n=${V%%:*}; printf 'run %s/pit/lights.gd %s\n%s\n' "$PWD" "$L" "$V" > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
  for i in $(seq 1 300); do grep -q "^КАДР $n " log/ssn_srv.txt && break; sleep 2; done
  sleep 1; echo "$(date +%T) $n $(python3 out.py pic/srv/$n.png $N)"
done < ${1:-pit/serie.txt}
