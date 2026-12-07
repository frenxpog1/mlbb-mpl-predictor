import re,json,sys
def detail(path):
    s=open(path,encoding='utf-8').read()
    chunks=re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>',s,re.S)
    t=''.join(json.loads('"'+c+'"') for c in chunks)
    i=t.find('"detail":{'); d,_=json.JSONDecoder().raw_decode(t[i+9:]); return d
if __name__=='__main__':
    d=detail(sys.argv[1])
    print({k:v for k,v in d.items() if k!='games'})
    for g in d['games']:
        print('GAME',g['game'],'winner',g.get('winner'),'dur',g.get('duration'),'sideA',g.get('team_a_side'),{k:g[k] for k in g if k.startswith('bans') or k.startswith('pick')})
        for p in g['players']: print('   ',p['team'],'|',p['player'],'|',p['hero'],'|',p.get('lane'),p.get('kill'),p.get('death'),p.get('assist'))
        print('   keys',[k for k in g if k not in('players','summary')])
