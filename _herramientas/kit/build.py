import sys,html,math,glob,re,subprocess,os,tempfile
sys.path.insert(0,'kit');sys.path.insert(0,'pylib')
from datos import *
e=html.escape
OUT=os.path.abspath('../03-campo')
# --- red viaria para fondo y ruta
N={};W=[]
for f in sorted(glob.glob('osm/t*.osm')):
  r=ET.parse(f).getroot()
  for n in r.iter('node'): N[n.get('id')]=((float(n.get('lat'))-39.85)*1e4,(float(n.get('lon'))+4.03)*1e4)
  for w in r.iter('way'):
    t={x.get('k'):x.get('v') for x in w.iter('tag')}
    if 'highway' in t or t.get('natural')=='water': W.append((t,[x.get('ref') for x in w.iter('nd') if x.get('ref') in N]))
K=.768; G=nx.Graph()
dist=lambda a,b:math.hypot(a[0]-b[0],(a[1]-b[1])*K)*11.1
for t,nd in W:
  if 'highway' in t and t['highway'] not in('motorway','trunk') and t.get('access')!='private':
    for a,b in zip(nd,nd[1:]): G.add_edge(a,b,w=dist(N[a],N[b]))
big=max(nx.connected_components(G),key=len)
near=lambda q:min(big,key=lambda n:dist(N[n],q))
CAL={}
for z in range(1,12):
  for i,c in enumerate(Zs[str(z)]['calles'],1): CAL[c[0]]=(z,i,c)
def mid(c):
  s=max(c[4],key=lambda s:sum(dist(a,b) for a,b in zip(s,s[1:])));L=sum(dist(a,b) for a,b in zip(s,s[1:]));k=0
  for a,b in zip(s,s[1:]):
    d=dist(a,b)
    if k+d>=L/2 and d: f=(L/2-k)/d;return (a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)
    k+=d
  return s[0]
# codigos de placa
order=sorted([i for i in m if i!=60],key=lambda i:(m[i][0] or 99,m[i][2] or '',i)); COD={i:f"P{n:02d}" for n,i in enumerate(order,1)}
TN={'A':'Azulejo azul claro','B':'Letra negra en relieve','C':'Chapa metálica','D':'Letra estrecha, orla azul','E':'Crema con águila','F':'Otra pieza'}
CNT=[0]
def svgmap(box,wd,ht,segs,nums,route=None,stops=(),zones=None,fs=7.2):
  CNT[0]+=1;cid=CNT[0]
  la0,la1,lo0,lo1=box; s=min(wd/((lo1-lo0)*K),ht/(la1-la0)); ox=(wd-(lo1-lo0)*K*s)/2; oy=(ht-(la1-la0)*s)/2
  P_=lambda q:(ox+(q[1]-lo0)*K*s,oy+(la1-q[0])*s)
  pl=lambda qs:' '.join('%.1f,%.1f'%P_(q) for q in qs)
  o=[f'<svg viewBox="0 0 {wd} {ht}" width="100%"><defs><clipPath id="c{cid}"><rect width="{wd}" height="{ht}"/></clipPath></defs><g clip-path="url(#c{cid})" fill="none" stroke-linecap="round" stroke-linejoin="round">']
  for t,nd in W:
    if t.get('natural')=='water':o.append(f'<polygon points="{pl([N[x] for x in nd])}" fill="#e6edf5"/>')
  for t,nd in W:
    if 'highway' in t:o.append(f'<polyline points="{pl([N[x] for x in nd])}" stroke="#dcdcd8" stroke-width="{1.1 if t["highway"] in("steps","footway","path") else 2.2}"/>')
  for sg,col,w in segs:o.append(f'<polyline points="{pl(sg)}" stroke="{col}" stroke-width="{w}"/>')
  if route:o.append(f'<polyline points="{pl(route)}" stroke="#1f3fae" stroke-width="2.4"/>')
  o.append('</g>')
  placed=[(xx,ht-13) for xx in range(10,int(10+200/11.1*s),9)]
  for q,lab,hot in nums:
    x0,y0=P_(q);x,y=x0,y0;best=None
    r=fs*(.82 if len(str(lab))<3 else 1.0)
    for rad in [0]+[fs*.6*j for j in range(1,14)]:
      for an in range(0,360,30):
        x=x0+rad*math.cos(math.radians(an));y=y0+rad*math.sin(math.radians(an))
        if all(math.hypot(x-a,y-b)>=r*2.02 for a,b in placed) and r<x<wd-r and r<y<ht-r: best=(x,y);break
      if best:break
    x,y=best or (x0,y0);placed.append((x,y))
    if math.hypot(x-x0,y-y0)>r:o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="#1f3fae" stroke-width=".6"/><circle cx="{x0:.1f}" cy="{y0:.1f}" r="1.1" fill="#1f3fae"/>')
    o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{"#1f3fae" if hot else "#fff"}" stroke="#1f3fae" stroke-width=".7"/><text x="{x:.1f}" y="{y+fs*.34:.1f}" font-size="{fs}" font-weight="600" text-anchor="middle" fill="{"#fff" if hot else "#1f3fae"}">{lab}</text>')
  bar=200/11.1*s;o.append(f'<path d="M10 {ht-10}h{bar:.1f}" stroke="#222" stroke-width="1.4"/><text x="10" y="{ht-14}" font-size="7.5">200 m</text><text x="{wd-10}" y="18" font-size="10" text-anchor="middle">N</text><path d="M{wd-10} 22v12m-3-9l3-4 3 4" stroke="#222" fill="none"/></svg>')
  return ''.join(o)
def bbox(cs,pad=2.5):
  p=[q for c in cs for s in c[4] for q in s];a=[q[0] for q in p];b=[q[1] for q in p];return(min(a)-pad,max(a)+pad,min(b)-pad,max(b)+pad)
# --- ruta piloto
RUTA=[('Plaza de San Vicente',[44]),('Callejón Cubillo de San Vicente',[67,76]),('Callejón Menores',[2]),('Calle Alfileritos',[25,64]),('Callejón de los Dos Codos',[33,34]),('Plaza Santa Clara',[50]),('Calle de los Buzones',[14,15]),('Plaza de Capuchinas',[5]),('Calle Tendillas',[4]),('Callejón de Nuncio Viejo',[26,27]),('Callejón de San Ginés',[23]),('Calle de La Sinagoga',[82]),('Calle del Hombre de Palo',[71]),('Calle del Arco de Palacio',[61]),('Calle La Trinidad',[63]),('Callejón de Jesús y María',[51]),('Cuesta de la Ciudad',[1]),('Calle de San Marcos',[3]),('Plaza Santa Isabel',[53]),('Calle Pozo Amargo',[31,32]),('Bajada del Barco',[62,66,78])]
def build_route():
  pts=[near(mid(CAL[c][2])) for c,_ in RUTA];path=[];d=0
  for a,b in zip(pts,pts[1:]):
    p=nx.shortest_path(G,a,b,'w');d+=nx.shortest_path_length(G,a,b,'w');path+=[N[x] for x in p]
  return path,d
route,RD=build_route()
def zbox(cs,pad=4):
  q=[mid(c) for c in cs];k=max(1,len(q)//25);a=sorted(x for x,_ in q);b=sorted(x for _,x in q)
  return (a[k-1]-pad,a[-k]+pad,b[k-1]-pad,b[-k]+pad)
HT={3:285,6:255,7:440,10:470}
def estado(i):
  p=P[i]; 
  if p['certeza']=='vista en foto':return 'Foto'
  if p['certeza']=='foto de archivo':return 'Foto '+p['fecha_fuente']
  return 'Solo texto'
WHERE={82:'Esquina izquierda de la bocacalle en 1905',83:'Esquina derecha, mirando a la torre. Puede nombrar otra calle',26:'Entrada del callejón, desde Nuncio Viejo',27:'Entrada del callejón, desde Nuncio Viejo',41:'En el edificio, bajo un n.º 12 moderno',61:'Portada de la Capilla de Palacio; localizarla allí',62:'Comienzo de la calle: mirar los dos extremos. El plano la llama Bajada del Barco',63:'Comienzo de la calle: mirar los dos extremos',65:'Junto al n.º 7. No consta que llegara a ponerse',66:'Final de la calle, por fuera del callejón junto al convento de las Benitas. Dos webs la fechan en 1644, sin documento. Busca si lleva fecha y mira el material, la letra y si parece una copia',67:'Junto a la iglesia de San Vicente, muro de ladrillo con reja',68:'Junto a una hornacina',69:'Muro de ladrillo, cerca de Coliseo',70:'En una esquina, junto a un bajante',71:'Bajo un panel informativo',72:'Junto al bar La Abadía',73:'Esquina con Samuel Leví',75:'Fachada en la boca de la calle',79:'Fachada entramada',80:'Muro de mampostería, tras una señal',24:'Foto geolocalizada en la calle, 2019',36:'Encima de la antigua',37:'Debajo de la moderna',20:'Encima de la antigua',21:'Debajo de la moderna',14:'A la izquierda de la moderna',15:'A la derecha de la antigua',31:'Encima de la moderna',32:'Debajo de la antigua',29:'A la derecha de la moderna',28:'A la izquierda de la antigua',9:'Puede ser Alamillos de San Martín o del Tránsito',25:'«Refugio» es el nombre oficial antiguo de Alfileritos (Porres)',64:'Sin punto concreto',78:'En esquina',22:'El blog dice «Visillos»; se lee VSILLOS'}
PAR=set(range(42,55))|{59}
def donde(i): return WHERE.get(i) or ('Iglesia o convento: mirar fachadas cercanas' if i in PAR else '')
def lee(i):
  t=P[i]['texto_placa']
  return ' <i>/</i> '.join(f'<span>{e(x)}</span>' for x in t.split(' / ')) if t else ('<em>texto sin transcribir</em>' if P[i]['certeza']=='vista en foto' else '<em>sin texto en la fuente</em>')
def ptable(ids,cal=True):
  o='<table class="p"><thead><tr><th></th><th>Cód.</th><th>Dónde</th><th>Qué se lee</th><th>Tipo</th><th>Fíjate en</th><th>Fuente</th></tr></thead>'
  for i in ids:
    z,t,c=m[i];n=f'<b class="n">{CAL[c][1]}</b> {e(c)}' if c and cal else e(P[i]['calle'])
    rs=P[i]['rasgos'] or ''
    o+=f'<tr><td class="k"></td><td><b>{COD[i]}</b></td><td>{n}<small>{e(donde(i))}</small></td><td class="q">{lee(i)}</td><td class="t">{t or "?"}</td><td>{e(rs)}</td><td>{estado(i)}</td></tr>'
  return o+'</table>'
CSS='''@page{size:A4;margin:12mm 12mm 13mm;@bottom-left{content:"Letras de Toledo · Kit de campo";font:7pt Archivo;color:#777}@bottom-right{content:counter(page);font:600 8pt Archivo;color:#1f3fae}}
*{box-sizing:border-box}body{font:8.6pt/1.36 Archivo,sans-serif;color:#1b1b1b;margin:0;-webkit-print-color-adjust:exact}
h1{font:700 34pt/1 Archivo;letter-spacing:-.02em;margin:0 0 4mm;color:#1f3fae}h2{font:700 17pt/1.1 Archivo;letter-spacing:-.01em;margin:0 0 2.5mm;color:#1f3fae;break-after:avoid}h3{font:700 10pt/1.2 Archivo;margin:4.5mm 0 1.5mm;break-after:avoid}
p{margin:0 0 2mm;max-width:150mm}.lead{font-size:11pt;line-height:1.4}section{break-before:page}section:first-child{break-before:auto}
ul,ol{margin:0 0 2mm;padding-left:4.5mm}li{margin:0 0 .9mm}.two{display:grid;grid-template-columns:1fr 1fr;gap:0 8mm}
.c3{columns:3;column-gap:6mm}.s{display:flex;gap:1.6mm;align-items:baseline;break-inside:avoid;border-bottom:.2mm solid #ddd;padding:.65mm 0;font-size:7.8pt;line-height:1.2}.s b{color:#1f3fae;min-width:4.6mm;text-align:right}.s span{flex:1}.s u{display:inline-block;width:2.9mm;height:2.9mm;border:.25mm solid #555;flex:none;align-self:center}
table{border-collapse:collapse;width:100%}th{font-weight:600;text-align:left;font-size:7pt;color:#555;border-bottom:.35mm solid #1f3fae;padding:1mm}td{vertical-align:top;border-bottom:.2mm solid #ddd;padding:1.1mm 1mm;font-size:7.7pt;line-height:1.25}tr{break-inside:avoid}thead{display:table-header-group}
.k:before{content:"";display:block;width:3mm;height:3mm;border:.25mm solid #555}.q{font-weight:600;width:42mm}.q i{color:#1f3fae;font-style:normal;padding:0 .6mm}.q span{display:inline-block}.q em{font-weight:400;color:#777}small{display:block;color:#666;font-size:6.9pt}.t{font-weight:700;color:#1f3fae;text-align:center}.n{color:#1f3fae}
.ty{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm 5mm;margin:2mm 0}.ty>div{break-inside:avoid}.ty svg{width:100%;display:block;margin-bottom:1.2mm}.ty b{display:block;font-size:9pt}
.map{border:.2mm solid #ddd;margin:1mm 0 2.5mm}.src{font-size:6.9pt;color:#666}.box{border:.35mm solid #1f3fae;padding:2.5mm 3.5mm;margin:2mm 0}
.f td{height:13.6mm}.f th{font-size:6.6pt}.fi{border:.35mm solid #1f3fae;padding:4mm;height:131mm;margin-bottom:5mm;break-inside:avoid;font-size:8pt}.fi .r{display:flex;gap:4mm;margin-bottom:2.7mm}.fi .r>div{flex:1;border-bottom:.2mm solid #888;min-height:8.6mm;color:#555;font-size:7pt}.fi .o{margin-bottom:2.4mm}.fi .o b{display:inline-block;min-width:25mm}.fi .o span{margin-right:3.6mm;white-space:nowrap}.fi .o span:before{content:"";display:inline-block;width:2.6mm;height:2.6mm;border:.25mm solid #555;margin-right:1.2mm;vertical-align:-.3mm}'''
def ty(k,nom,txt):
  F='font-family="Georgia,serif"'
  g={'A':f'<rect x="32" y="4" width="76" height="72" fill="#f3f0e4" stroke="#bbb"/><g {F} font-size="17" fill="#6f93c9" text-anchor="middle"><text x="70" y="28">CALLE</text><text x="70" y="48">DE LOS</text><text x="70" y="68">CODOS.</text></g>',
  'B':f'<g fill="#efe9da" stroke="#bbb"><rect x="12" y="14" width="116" height="24"/><rect x="12" y="42" width="116" height="24"/></g><g font-family="Archivo" font-weight="800" font-size="17" fill="#111" text-anchor="middle"><text x="70" y="32">CALLE DEL</text><text x="70" y="60">BARCO</text></g>',
  'C':'<rect x="12" y="20" width="116" height="40" rx="3" fill="#fff" stroke="#777" stroke-width="1.5"/><circle cx="18" cy="40" r="1.6" fill="#777"/><circle cx="122" cy="40" r="1.6" fill="#777"/><text x="70" y="47" font-family="Archivo" font-size="19" fill="#999" text-anchor="middle">?</text>',
  'D':f'<rect x="20" y="6" width="100" height="68" fill="#fff" stroke="#2c4da8" stroke-width="3"/><path d="M70 8v64" stroke="#ccc"/><g font-family="Bodoni MT Condensed,Georgia" font-weight="700" font-size="27" fill="#18223f" text-anchor="middle"><text x="70" y="27" font-size="18">CUESTA</text><text x="70" y="42" font-size="12">DE LOS</text><text x="70" y="68">PASCUALES</text></g>',
  'E':f'<rect x="14" y="6" width="112" height="68" fill="#f5e7d3" stroke="#2c4da8" stroke-width="3"/><circle cx="70" cy="20" r="9" fill="none" stroke="#333" stroke-dasharray="2 1.6"/><text x="70" y="22" font-family="Archivo" font-size="5" text-anchor="middle" fill="#333">águila</text><g {F} font-weight="700" font-size="13" fill="#2b3b63" text-anchor="middle"><text x="70" y="45">CALLE DE SAN</text><text x="70" y="62">JUAN</text></g>',
  'F':f'<rect x="32" y="6" width="76" height="68" fill="#fff" stroke="#bbb"/><g {F} font-size="13" fill="#6b5266" text-anchor="middle"><text x="70" y="29">ESTA CALLE</text><text x="70" y="46">ES DE</text><text x="70" y="63">TOLEDO</text></g>'}[k]
  return f'<div><svg viewBox="0 0 140 80">{g}</svg><b>{k}. {nom}</b>{txt}</div>'
H=[f'<!doctype html><html lang="es"><meta charset="utf8"><title>Letras de Toledo · Kit de campo</title><style>{CSS}</style><body>']
tot=sum(len(Zs[str(z)]['calles']) for z in range(1,12)); nf=sum(1 for i in order if P[i]['certeza']=='vista en foto')
H.append(f'''<section><h1>Letras de Toledo<br>Kit de campo</h1>
<p class="lead">{tot} calles en 11 zonas y {len(order)} placas concretas que buscar. Empieza por la ruta de prueba; el resto de zonas, cuando esa salida confirme que hay proyecto.</p>
<div class="two"><div><h3>Qué llevar</h3><ul><li>Móvil o cámara con batería y espacio. Si tu cámara tiene zoom, mejor: muchas placas están altas.</li><li>Regla o tarjeta bancaria vieja como escala (85,6 × 54 mm).</li><li>Una hoja blanca para ajustar el color.</li><li>Este kit, boli y la hoja de campo.</li></ul>
<h3>Cuándo ir</h3><ul><li>Día nublado o calle en sombra. El sol directo quema el esmalte y mete sombras de cables.</li><li>Entre semana y temprano: menos gente y menos coches aparcados.</li></ul>
<h3>Cada placa, cuatro fotos</h3><ol><li><b>Frontal.</b> Cámara paralela a la placa, que llene el encuadre, sin flash ni gran angular (usa 2× o 3×).</li><li><b>Con escala,</b> solo si llegas sin subirte a nada. La regla al lado, sin apoyarla en el esmalte.</li><li><b>Detalle</b> de letras raras, ligaduras, pinceladas, relieve o firma.</li><li><b>Esquina entera,</b> para saber dónde está y qué otras placas tiene alrededor.</li></ol></div>
<div><h3>Cómo recorrer una calle</h3><ul><li>Mira el principio y el final, y las dos aceras. Las placas suelen estar en las esquinas.</li><li>Apunta también «sin placa antigua»: ese dato vale para el inventario.</li><li>Si dos placas de épocas distintas comparten esquina, hazles una foto juntas. Son las más útiles.</li></ul>
<h3>Anota lo que ves, no lo que supones</h3><p>En la calle marca solo el <b>tipo</b> (A-F, página siguiente). La época y el autor se deciden después, con el archivo delante.</p>
<h3>Nombres de archivo</h3><p><b>Z04_P23_1.jpg</b>: zona, placa y número de foto. Si la placa no está en las listas, usa N01, N02…</p>
<h3>Cuidado con</h3><ul><li>No limpies, mojes ni toques el esmalte. Nada de escaleras.</li><li>Evita caras y matrículas.</li><li>Si está dentro de un portal o un patio, pide permiso.</li><li>Si ves una placa rota o a punto de caer, fotografíala la primera.</li></ul></div></div>
<div class="box"><b>Al terminar la ruta de prueba, responde a esto:</b> ¿se distinguen a simple vista los tipos A, D y E? ¿Has encontrado algún B o C? ¿Las A parecen de una sola mano o de varias?</div></section>''')
H.append('<section><h2>Los seis tipos</h2><p>Los dibujos son esquemas para reconocerlos, no copias de las placas. A, D, E y F salen de fotos revisadas; B y C solo de la descripción de Porres, porque no hay ninguna foto actual.</p><div class="ty">'
+ty('A',TN['A'],'Pieza cuadrada, letra azul a pincel con remates. Abreviaturas con letras voladas, DE ligada, V por U. Porres lo sitúa a finales del XVIII y principios del XIX.')
+ty('B',TN['B'],'Letras negras en realce sobre tiras de cerámica separadas. Siglo XIX según Porres. Una foto de 1905 parece mostrar uno en la calle de la Sinagoga. <b style="display:inline;font-size:inherit">Prioridad máxima.</b>')
+ty('C',TN['C'],'Placa metálica esmaltada, del siglo XX. Porres dice que se sustituyeron en 1956. Si queda alguna, será rara. Aspecto sin documentar.')
+ty('D',TN['D'],'Varias piezas, letra muy condensada casi negra, filete azul. Cuatro se atribuyen a José Aguado Villalba; la fecha varía según la fuente (años 40, años 50 o 1956).')
+ty('E',TN['E'],'Fondo crema o blanco, orla azul y águila bicéfala. Ya existía en 2008, antes de la ordenanza de 2009. Unas llevan letra romana y otras, estrecha. Mira si está pintada, en relieve o impresa, y si hay firma abajo a la derecha.')
+ty('F',TN['F'],'Todo lo demás: «Esta calle es de Toledo», placas de propiedad, letra negra de las Bulas, números de casa, dedicatorias. Descríbela en notas.')
+'''</div><h3>Qué letras hay ya</h3><table><thead><tr><th>Tipo</th><th>Placas vistas en foto</th><th>Letras que aparecen</th><th>Letras que faltan</th></tr></thead>
<tr><td><b>A</b></td><td>47</td><td>24 letras: A-J, L-V, X-Z</td><td>Ñ, K, W y casi todos los números</td></tr><tr><td><b>D</b></td><td>8</td><td>21 letras</td><td>Q, X, Y, Ñ, K, W y los números</td></tr><tr><td><b>E</b></td><td>6</td><td>20 letras</td><td>F, G, Q, X, Y, K, W y los números</td></tr></table>
<p style="margin-top:2mm">Recuento de los textos leídos en las fotos de blogs y Commons. El tipo A ya casi da para un alfabeto completo. <b>Si ves una Ñ, una X o números del tipo A, fotografíalos muy bien.</b> Los números de casa con águila tienen su propia página, la siguiente. Busca también las placas de seguros: «Asegurada de incendios» (Montalbanes, San Justo) y «La Toledana» (Bulas, Pozo Amargo). Lista en 04-fotos-archivo/portadas-1980.docx. Hay tres placas con Ñ: Chapinería (@2, tipo E), Santo Tomé (@3, tipo F) y la del Cabildo (@@, tipo F), que no sabemos dónde está.</p>
<p>Galería de referencia con 53 fotos (2011-2014, derechos reservados): retazosdetoledo.wordpress.com/azulejos-y-placas-de-calles</p></section>''')
# numeros de 1955 y placas con aguila
NN=lambda s:next(COD[i] for i in order if s in (P[i]['texto_placa'] or ''))
IP=next(i for i in order if 'ETRT' in (P[i]['rasgos'] or ''))
DIG=[('0','10','Nuncio Viejo, 10'),('1','1.','Instituto, 1'),('2','2.','San Pablo, 2'),('3','33','Pozo Amargo, 25'),('4','4.','Juan Bautista Monegro, 4'),('5','5.','cuesta del Corchete, 5'),('6','6.','Cristo de la Calavera, 1'),('7','7.','Abdón de Paz, 7'),('8','8.','San Torcuato, 8'),('9','9','plaza de los Postes, 9')]
NUM='<svg viewBox="0 0 160 104"><rect x="3" y="3" width="154" height="98" fill="#fff" stroke="#2c4da8" stroke-width="5"/><circle cx="32" cy="30" r="15" fill="none" stroke="#333" stroke-dasharray="2 1.6"/><text x="32" y="32" font-family="Archivo" font-size="6.5" text-anchor="middle" fill="#333">águila</text><text x="98" y="80" font-family="Bodoni MT,Georgia,serif" font-weight="700" font-size="84" fill="#2c4da8" text-anchor="middle" style="font-variant-numeric:lining-nums">6</text><circle cx="134" cy="76" r="4.5" fill="#222"/><text x="136" y="94" font-family="Georgia,serif" font-size="9" fill="#222" text-anchor="middle">1.955</text></svg>'
H.append(f'''<section><h2>Números de 1955 y placas con águila</h2><p>Dos cosas que conviene mirar de cerca, porque una fecha o una firma pequeña dice quién hizo la pieza.</p>
<h3>1. Números de casa del taller de Vicente Quismondo</h3>
<div style="display:grid;grid-template-columns:52mm 1fr;gap:0 7mm"><div>{NUM}<p class="src" style="margin-top:1mm">Esquema, no copia de la placa.</p></div><div><ul><li><b>El año.</b> Busca «1.955» abajo a la derecha, bajo el punto. Es la mejor pista desde la calle.</li><li><b>El relieve.</b> La cifra y el águila tienen el borde marcado, no están solo pintadas. Se ve mejor de lado.</li><li><b>El águila.</b> Negra, con corona amarilla, arriba a la izquierda.</li><li><b>Cuidado con las copias.</b> El modelo se siguió encargando a principios de este siglo. Si no ves el año, apunta «sin año»: no lo des por antiguo.</li><li><b>Si hay alguna suelta o en obra,</b> pide ver el reverso. Las del taller pueden llevar el sello «V. Quismondo Toledo».</li></ul></div></div>
<p><b>Fotos:</b> una de frente, una de detalle del año y otra de lado, para el relieve. En el inventario van como tipo F.</p>
<table class="p"><thead><tr><th>Cifra</th><th>Se lee</th><th>Puerta, según el archivo (h. 1980)</th><th>Sigue ahí</th><th>Con «1.955»</th><th>Otra puerta donde la has visto</th></tr></thead>'''
+''.join(f'<tr><td><b class="n">{a}</b></td><td>{b}</td><td>{c}</td><td class="k"></td><td class="k"></td><td></td></tr>' for a,b,c in DIG)
+f'''</table><p style="margin-top:2mm">El número de la placa no siempre coincide con el de la ficha: busca la puerta, no el número. <b>De camino en la ruta de prueba:</b> Menores 3 (se lee 5) y 10 (12), Alfileritos 14, Dos Codos 5, Buzones 2, plaza de las Capuchinas 10 (11), Santa Isabel 22 y 24, y Pozo Amargo 10, 20 y 25 (33). La lista completa está en 04-fotos-archivo/portadas-1980.docx.</p>
<h3>2. Placas de calle con águila (tipo E)</h3><p>En la de San Juan de la Penitencia ({COD[IP]}) se lee <b>«ETRT 2005»</b> abajo a la derecha: Escuela Taller de Restauración de Toledo. Esa placa es moderna. Falta saber si las demás llevan la misma firma.</p>
<table class="p"><thead><tr><th>Cód.</th><th>Calle</th><th>Firma o año que se lee</th><th>Sin firma</th><th>Relieve</th></tr></thead>'''
+''.join(f'<tr><td><b>{COD[i]}</b></td><td>{e(m[i][2])}</td><td style="width:60mm">{"ETRT 2005 (en foto): confirmar" if i==IP else ""}</td><td class="k"></td><td class="k"></td></tr>' for i in order if m[i][1]=='E')
+'</table></section>')
# ruta
rs=[CAL[c] for c,_ in RUTA]
H.append(f'<section><h2>Ruta de prueba: de San Vicente al Barco</h2><p>{len(RUTA)} paradas y {sum(len(x) for _,x in RUTA)} placas. Unos {f'{RD/1000:.1f}'.replace('.',',')} km a pie, calculados sobre el plano. Calcula una mañana. Los números marcan la calle, no el punto exacto de la placa.</p><div class="map">{svgmap(bbox([c[2] for c in rs],4),520,372,[],[(mid(c[2]),n,1) for n,c in enumerate(rs,1)],route,fs=8.5)}</div><table class="p"><thead><tr><th></th><th>Parada</th><th>Cód.</th><th>Qué se lee</th><th>Tipo</th><th>Dónde</th><th>Fuente</th></tr></thead>')
for n,(c,ids) in enumerate(RUTA,1):
  for j,i in enumerate(ids): H.append(f'<tr><td class="k"></td><td>{f"<b class=n>{n}</b> {e(c)}" if j==0 else ""}</td><td><b>{COD[i]}</b></td><td class="q">{lee(i)}</td><td class="t">{m[i][1] or "?"}</td><td>{e(donde(i))}</td><td>{estado(i)}</td></tr>')
H.append('</table></section>')
# plano general
pal=['#1f3fae','#d1495b','#2a9d8f','#e09f3e','#6a4c93','#588157','#0077b6','#bc6c25','#9d4edd','#c1121f','#3a5a40']
sg=[(s,pal[z-1],2) for z in range(1,12) for c in Zs[str(z)]['calles'] for s in c[4]]
def cen(z):
  q=[mid(c) for c in Zs[str(z)]['calles']];return(sorted(a for a,_ in q)[len(q)//2],sorted(b for _,b in q)[len(q)//2])
H.append(f'<section><h2>Las 11 zonas</h2><p>Son zonas de trabajo, trazadas para este kit por cercanía. No son barrios oficiales. «Solo texto» significa que la placa se cita, pero no se ha encontrado foto.</p><div class="map">{svgmap(bbox([c for z in range(1,12) for c in Zs[str(z)]["calles"]],2),520,470,sg,[(cen(z),z,1) for z in range(1,12)],fs=12)}</div><table><thead><tr><th>Zona</th><th></th><th>Calles</th><th>Placas</th><th>Hecha el</th></tr></thead>')
for z in range(1,12): H.append(f'<tr><td><b style="color:{pal[z-1]}">{z}</b></td><td>{e(Zs[str(z)]["nombre"])}</td><td>{len(Zs[str(z)]["calles"])}</td><td>{sum(1 for i in order if m[i][0]==z)}</td><td></td></tr>')
H.append('</table></section>')
for z in range(1,12):
  cs=Zs[str(z)]['calles'];ids=[i for i in order if m[i][0]==z];hot={m[i][2] for i in ids}
  H.append(f'<section><h2>Zona {z}. {e(Zs[str(z)]["nombre"])}</h2><div class="map">{svgmap(zbox(cs),520,HT.get(z,330),[(s,"#9db0e6",2.4) for c in cs for s in c[4]],[(mid(c),n,c[0] in hot) for n,c in enumerate(cs,1)])}</div><p class="src">Círculo relleno: calle con una placa de la lista. Casillas de cada calle: principio y final revisados.</p><div class="c3">'+''.join(f'<div class="s"><b>{n}</b><span>{e(c[0])}</span><u></u><u></u></div>' for n,c in enumerate(cs,1))+'</div>')
  H.append(f'<h3>Placas que buscar</h3>{ptable(ids)}' if ids else '<h3>Placas que buscar</h3><p>Las fuentes revisadas no citan ninguna placa concreta aquí. Es terreno por explorar: lo que encuentres será nuevo.</p>')
  H.append('</section>')
H.append(f'<section><h2>Placas sin situar</h2><p>Se han visto en foto, pero la fuente no dice dónde están. Si aparecen, apunta la calle.</p>{ptable([i for i in order if m[i][0]==0],False)}<h3>Perdida</h3><p>Plaza de Juan de Mariana: según Rosalina Aguado, era la última placa de Sebastián Aguado y desapareció hacia 2013. Fotografía el hueco o la pared actual: sirve para la «memoria de las placas perdidas».</p></section>')
hoja='<section><h2>Hoja de campo</h2><p>Una fila por placa. Rápida de rellenar en la calle; lo demás se completa en el Excel. Imprime las copias que necesites.</p><table class="f"><thead><tr><th style="width:14mm">Código</th><th style="width:37mm">Calle y esquina o n.º</th><th style="width:43mm">Texto, tal cual, con sus saltos</th><th style="width:11mm">Tipo A-F</th><th style="width:15mm">Estado 1-4</th><th style="width:13mm">Altura aprox.</th><th>Letras raras, firma, notas</th><th style="width:14mm">N.º de foto</th></tr></thead>'+'<tr>'+'<td></td>'*8+'</tr>'
H.append(hoja.replace('<tr>'+'<td></td>'*8+'</tr>',('<tr>'+'<td></td>'*8+'</tr>')*15)+'</table><p class="src" style="margin-top:2mm">Estado: 1 entera · 2 desconchada pero legible · 3 rota o con partes perdidas · 4 casi ilegible</p></section>')
op=lambda t,xs:f'<div class="o"><b>{t}</b>'+''.join(f'<span>{x}</span>' for x in xs)+'</div>'
fi='<div class="fi"><div class="r"><div>Código</div><div>Fecha y hora</div><div>Zona</div><div>N.º de fotos</div></div><div class="r"><div style="flex:2">Calle (nombre actual)</div><div style="flex:2">Esquina, n.º o punto exacto</div></div><div class="r"><div style="min-height:17mm">Texto exacto, línea a línea</div></div>'+op('Tipo',['A','B','C','D','E','F','No lo sé'])+op('Letra',['Pintada','En relieve','Impresa o calco','No se aprecia'])+op('Color',['Azul claro','Cobalto','Negro','Otro'])+op('Piezas',['Una','Varias, ¿cuántas? ____'])+op('Rasgos',['Voladas','DE ligada','Letra dentro de otra','V por U','Errata','Firma o año'])+op('Estado',['1 Entera','2 Desconchada','3 Rota','4 Casi ilegible'])+op('Al lado hay',['Otra placa antigua','Otra moderna','Nada'])+'<div class="r"><div>Medidas o altura aproximada</div><div>Letras singulares (¿Ñ, X, números?)</div></div><div class="r" style="margin:0"><div style="border:0">Notas. Autor: solo si hay firma o fuente</div></div></div>'
H.append(f'<section>{fi}{fi}</section>')
H.append('<section><h2>De dónde sale cada dato</h2><ul><li><b>Calles y planos:</b> © colaboradores de OpenStreetMap, licencia ODbL (descarga del 14-12-2026). Puede faltar alguna calle o variar un nombre respecto al callejero municipal. Si un rótulo dice otra cosa, manda el rótulo: anótalo.</li><li><b>Placas con foto:</b> Retazos de Toledo, Leyendas de Toledo y Wikimedia Commons. Casi todas las fotos tienen más de diez años: puede que alguna placa ya no esté.</li><li><b>Fotos de archivo (1905 y h. 1915):</b> Archivo Municipal de Toledo. Están en la carpeta 04-fotos-archivo. Solo dicen qué había entonces.</li><li><b>Números de casa:</b> autor y año, según Karl Lach, «Vicente Quismondo Briones», Diccionario Biográfico de Castilla-La Mancha. Puertas, según fotos del Archivo Municipal de hacia 1980.</li><li><b>Placas solo en texto:</b> Julio Porres, <em>Toledo y sus calles</em>, pp. 139-140; Rafael del Cerro Malagón (1995), p. 192; y páginas web sobre los callejones de propiedad municipal.</li><li><b>Atribuciones a José Aguado:</b> testimonio de su hija, Rosalina Aguado. Sin documento municipal que lo confirme.</li></ul><p>El enlace de cada placa está en <b>inventario-placas.xlsx</b>, hoja «Placas que buscar».</p></section></body></html>')
open('kit/kit.html','w',encoding='utf8').write(''.join(H).replace('@@',COD[56]).replace('@2',NN('IBAÑEZ')).replace('@3',NN('MARAÑÓN'))); print('km',RD,len(order),nf)
pdf=OUT+r'\kit-de-campo.pdf'
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe","--headless=new","--disable-gpu","--no-pdf-header-footer","--user-data-dir="+os.path.join(tempfile.gettempdir(),'kit-toledo-chrome'),"--print-to-pdf="+pdf,'file:///'+os.path.abspath('kit/kit.html').replace('\\','/')],capture_output=True,timeout=120)
import fitz
d=fitz.open(pdf);print('pags',len(d))
