"""Память машины общая: тяжёлое — только через heavy.sh. need_queue() — отказ вне очереди; cap() — жёсткий предел 1,2 ГБ для прямых запусков."""
import os,resource
def in_queue():
    p=os.getpid()
    for _ in range(10):
        try:
            st=open('/proc/%s/stat'%p).read(); cl=open('/proc/%s/cmdline'%p).read().split('\0')
        except OSError: return False
        if any(a.endswith('/heavy.sh') for a in cl[:2]): return True      # сам сценарий очереди, а не текст команды оболочки
        p=st.rsplit(')',1)[1].split()[1]
        if p in ('0','1'): return False
    return False
def need_queue(name):
    if not in_queue(): raise SystemExit(name+' — только через heavy.sh (замер 22.12.2026: 3,3 ГБ)')
def cap(mb=1200):
    if not in_queue(): resource.setrlimit(resource.RLIMIT_DATA,(mb<<20,mb<<20))
