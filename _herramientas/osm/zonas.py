import json,re,sys,unicodedata,math
sys.stdout.reconfigure(encoding='utf8')
D=json.load(open('calles.json',encoding='utf8'));H=D['calles']
Z={1:("Zocodover, Magdalena y Alcázar",[(97,87),(88,96),(80,96),(103,95),(92,80),(98,105),(112,91),(84,110),(74,99),(106,86),(84,84),(79,89),(76,88)]),
2:("Catedral y Comercio",[(73,60),(82,60),(70,73),(84,72),(88,66),(76,77),(77,52),(83,52),(78,82)]),
3:("San Nicolás y Cristo de la Luz",[(97,68),(106,58),(99,58),(108,74),(111,66),(93,62),(102,75)]),
4:("San Vicente y los cobertizos",[(94,48),(103,45),(87,45),(88,52),(82,43),(105,37)]),
5:("San Román, Santo Domingo el Antiguo y Santa Leocadia",[(84,28),(97,18),(103,25),(91,12),(90,33),(98,32),(102,10)]),
6:("Santo Tomé, El Salvador y Ayuntamiento",[(70,20),(66,33),(63,46),(74,38),(60,30),(76,25),(68,55),(72,14)]),
7:("Judería y San Juan de los Reyes",[(68,0),(82,-15),(60,8),(79,8),(74,-5),(92,-12),(87,-28),(86,1),(91,-1)]),
8:("San Cipriano, San Bartolomé y San Sebastián",[(40,22),(50,35),(38,42),(50,26),(56,30),(50,15),(47,42),(33,17)]),
9:("Pozo Amargo, San Andrés y Tintes",[(50,62),(45,57),(35,70),(55,53),(62,62),(43,66),(29,78)]),
10:("San Justo, San Lorenzo, San Lucas y San Miguel",[(60,82),(49,87),(42,90),(67,95),(55,97),(48,76),(54,72),(57,75)]),
11:("Arrabal de Santiago y Antequeruela",[(122,48),(122,62),(127,72),(129,84),(118,52),(121,36),(118,84)])}
OUT=set("""Acceso Escaleras Mecánicas|Escaleras mecánicas|Estación de Autobuses|Trasera Estación de Autobuses|Parking Azarquiel Acceso|Nuevo Puente de Alcántara|Puente de Azarquiel|Bajada Barbones|Bajada Covachuelas|Bajada de las Covachuelas|Bajada de Castilla-La Mancha|Bajada del Cerro Miraflores|Cuesta de San Servando|Subida de la Virgen de la Cabeza|Calle Subida de la Virgen de la Cabeza|Calle Cerro de la Cruz|Calle Escalerilla de la Vega|Glorieta de la Reconquista|Plaza Tcol. Valenzuela|Subida del Castillo|Subida del Hospital|Subida del hospital|Ronda de Juanelo|Ronda del Granadal|Puente de San Martín|Plaza de la Virgen|Paseo de los Canónigos|Paseo del Circo Romano|Paseo Cristo de la Vega|Calle Carreteros|Calle Espino|Calle Honda|Calle Covachuelas|Callejón Covachuelas|Calle Perala|Travesía de la Perala|Calle de la Carrera|Calle del Plegadero_|Avenida de la Cava|Avenida de Mas de Rivero|Paseo de Merchán|Calle Río Llano""".split('|'))
def norm(s):
  s=''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
  return ' '.join(w for w in s.split() if w not in('de','del','la','las','el','los'))
K=.768;cv=lambda q:((q[0]-39.85)*1e4,(q[1]+4.03)*1e4)
M={}
for k,g in H.items():
  if k in OUT or re.match('Carretera|Camino|Avenida|Rotonda',k): continue
  M.setdefault(norm(k),[set(),[]]);M[norm(k)][0].add(k);M[norm(k)][1]+=[[cv(q) for q in s] for s in g]
R={z:[] for z in Z}
FIX={'callejon clavo':'Callejón del Clavo','calle chapineria':'Calle de la Chapinería'}
OV={'calle comercio':2,'calle toledo ohio':2,'calle nuncio viejo':4,'plaza abdon paz':10,'cuesta pascuales':10}
def ln(s): return sum(math.hypot(a[0]-b[0],(a[1]-b[1])*K) for a,b in zip(s,s[1:]))
for n,(names,segs) in M.items():
  L=sum(map(ln,segs)) or 1e-9
  cx=sum((a[0]+b[0])/2*(ln([a,b])) for s in segs for a,b in zip(s,s[1:]))/L; cy=sum((a[1]+b[1])/2*(ln([a,b])) for s in segs for a,b in zip(s,s[1:]))/L
  if cx>133 or cx<24 or cy>121 or cy<-36: print('FUERA',names,round(cx),round(cy));continue
  z=OV.get(n) or min(((math.hypot(cx-a,(cy-b)*K),z) for z,(_,ss) in Z.items() for a,b in ss))[1]
  if cx>114.5: z=11
  R[z].append((FIX.get(n) or max(names,key=len),round(L*11.1),round(cx),round(cy),segs,sorted(names)))
T=0
for z in R:
  R[z].sort(key=lambda r:norm(r[0]).split(' ',1)[-1]); T+=len(R[z]); print(f"\n== {z} {Z[z][0]} ({len(R[z])})"); print('; '.join(f"{r[0]}[{r[2]},{r[3]}]" for r in R[z]))
print('TOTAL',T)
json.dump({z:{'nombre':Z[z][0],'calles':R[z]} for z in R},open('zonas.json','w',encoding='utf8'),ensure_ascii=False)
