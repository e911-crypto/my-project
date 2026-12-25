"""Восстановить signs.json по сценарию атласа (без картинок): sg_layout.py <модуль сценария> <папка вывода> <папка-заглушка>"""
import sys,os,runpy,subprocess; T='/home/user/my-project/tools/interiors'; sys.path.insert(0,T)
import rm_signlib
rm_signlib.pit_svg=lambda *a,**k:'<svg></svg>'
subprocess.run=lambda *a,**k:None
m,out,st=sys.argv[1:4]; sys.argv=[m,out,st,st]; runpy.run_path(T+'/'+m,run_name='__main__')
