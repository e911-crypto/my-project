import json,sys
R={f['no']:f for f in json.load(open('/home/user/my-project/data/hd785_registry.json'))['figs']}
for k in sys.argv[1:]:
    print('==',k,R[k].get('name'))
    for q in R[k]['pos']: print('  ',q[:5])
