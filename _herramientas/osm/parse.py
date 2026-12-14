import xml.etree.ElementTree as ET,glob,json,sys
sys.stdout.reconfigure(encoding='utf8')
N={};W={};P={}
for f in sorted(glob.glob('t*.osm')):
  r=ET.parse(f).getroot()
  for n in r.iter('node'):
    N[n.get('id')]=(float(n.get('lat')),float(n.get('lon')))
    t={x.get('k'):x.get('v') for x in n.iter('tag')}
    if t.get('place') or t.get('amenity')=='place_of_worship' or t.get('historic'): P[n.get('id')]=t
  for w in r.iter('way'):
    W[w.get('id')]=({x.get('k'):x.get('v') for x in w.iter('tag')},[x.get('ref') for x in w.iter('nd')])
h={};o={};ad={}
for i,(t,nd) in W.items():
  if ('highway' in t or t.get('place')=='square') and 'name' in t: h.setdefault(t['name'],[]).append([N[x] for x in nd if x in N])
  elif t.get('name') and (t.get('place') or t.get('historic') or t.get('amenity') in('place_of_worship','school','college','university') or t.get('tourism')): 
    g=[N[x] for x in nd if x in N]; o[t['name']]=[sum(q[0] for q in g)/len(g),sum(q[1] for q in g)/len(g)]
for i,t in P.items():
  if t.get('name'):o[t['name']]=list(N[i]); 
  if t.get('place'): print('PLACE',t.get('name'),t['place'],N[i])
json.dump({'calles':h,'hitos':o},open('calles.json','w',encoding='utf8'),ensure_ascii=False)
print(len(h))
for k in sorted(h):
  p=[q for g in h[k] for q in g]; print(f"{k}|{(sum(q[0] for q in p)/len(p)-39.85)*1e4:.0f},{(sum(q[1] for q in p)/len(p)+4.03)*1e4:.0f}",end='; ')
print('\nHITOS');print('; '.join(f"{k}|{(v[0]-39.85)*1e4:.0f},{(v[1]+4.03)*1e4:.0f}" for k,v in sorted(o.items())))
