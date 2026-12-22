import json,sys,re
d=json.load(open(__import__('os').environ['HD785_ROOT']+'/data/catalog_hd785.json'))
for a in sys.argv[1:]:
    for f in d['figs']:
        if re.match(a,f['no']):
            print('##',f['no'],f['t'],'pg',f['pg'])
            for r in f['r']: print('   ',' | '.join(str(x) for x in r))
