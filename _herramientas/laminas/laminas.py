"""Láminas para comparar la misma letra en varias placas (PDF, A3 horizontal).

Desde _herramientas:
  python laminas/laminas.py                    hace ../06-tipografia/analisis/laminas-analisis.pdf con letras.json
  python laminas/laminas.py --en-blanco        hace lamina-en-blanco.pdf, para dibujar a mano
  python laminas/laminas.py --datos X --salida Y   usa otros datos (por ejemplo, la prueba)
  python laminas/laminas.py --marcar CARPETA   endereza las placas y las guarda con cuadrícula, para apuntar las cajas

letras.json:
  {"placas": [{"codigo": "P09", "foto": "ruta desde la carpeta del proyecto",
               "esquinas": [[x,y] x4],     esquinas de la placa en la foto: arriba izq., arriba dcha., abajo dcha., abajo izq.
               "alto_cm": 20,              solo si se ha medido
               "letras": [["A", x0, y0, x1, y1], ...]}]}   cajas en la placa enderezada (1000 px de alto):
                                           de lado a lado de la letra y de la línea de mayúsculas a la de base
  "tipo" y "calle" salen del inventario o de la lista de placas; se pueden escribir aquí si no están.
Las fotos no se modifican.
"""
import sys,os,json,html,base64,subprocess,tempfile,argparse,collections
import numpy as np,cv2
AQUI=os.path.dirname(os.path.abspath(__file__));RAIZ=os.path.abspath(os.path.join(AQUI,'..','..'))
DEST=os.path.join(RAIZ,'06-tipografia','analisis')
COL={'A':'#1f3fae','B':'#222222','C':'#8a8a8a','D':'#d1495b','E':'#2a9d8f','F':'#d98a1f','?':'#999999'}
NOM={'A':'Azulejo azul claro','B':'Letra negra en relieve','C':'Chapa metálica','D':'Letra estrecha, orla azul','E':'Crema con águila','F':'Otra pieza'}
ABC=list('ABCDEFGHIJKLMNÑOPQRSTUVWXYZ');NUM=list('0123456789')
e=html.escape
# ---------- datos
def inventario():
    import openpyxl
    d={}
    wb=openpyxl.load_workbook(os.path.join(RAIZ,'03-campo','inventario-placas.xlsx'),read_only=True,data_only=True)
    for hoja in ('Placas que buscar','Inventario'):   # lo anotado en la calle manda sobre la lista previa
        f=wb[hoja].iter_rows(values_only=True);cab=[str(c) for c in next(f)]
        ct=next(i for i,c in enumerate(cab) if c.startswith('Tipo'));cc=next(i for i,c in enumerate(cab) if c.startswith('Calle'))
        for r in f:
            if r[0] and (r[ct] or r[cc]):
                a=d.get(r[0],(None,None));d[r[0]]=(r[ct] or a[0],r[cc] or a[1])
    return d
def lee(ruta):
    im=cv2.imdecode(np.fromfile(ruta,np.uint8),cv2.IMREAD_COLOR)
    if im is None: sys.exit('No puedo abrir la foto: '+ruta)
    return im
def endereza(p):
    q=np.float32(p['esquinas']);lado=lambda a,b:float(np.linalg.norm(q[a]-q[b]))
    an=1000*(lado(0,1)+lado(3,2))/(lado(0,3)+lado(1,2))
    return cv2.getPerspectiveTransform(q,np.float32([[0,0],[an,0],[an,1000],[0,1000]])),int(round(an))
# ---------- imagen
VX,VY=1.4,1.6       # ventana de cada casilla, en alturas de letra
VXA=2.87            # ventana de los signos anchos (M, ligaduras, palabras)
PX=360              # píxeles por altura de letra
def recorte(im,H,c,vx=VX):
    x0,y0,x1,y1=c;h=y1-y0;s=PX/h;w,a=int(vx*PX),int(VY*PX)
    T=np.array([[s,0,w/2-s*(x0+x1)/2],[0,s,a/2-s*(y0+y1)/2],[0,0,1]])
    r=cv2.warpPerspective(im,T@H,(w,a),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    b=(x1-x0)*s/2;return r,(int(w/2-b),int((a-PX)/2),int(w/2+b),int((a+PX)/2))
def tinta(r,c):
    """Separa la pintura del esmalte. Azul y negro son oscuros en el canal rojo; las roturas de barro, no."""
    rojo=cv2.GaussianBlur(r[:,:,2],(0,0),PX/110).astype(np.float32)
    fondo=cv2.GaussianBlur(cv2.morphologyEx(rojo,cv2.MORPH_CLOSE,np.ones((int(PX*.42),)*2,np.uint8)),(0,0),PX/9)
    n=np.clip(255*rojo/np.maximum(fondo,1),0,255).astype(np.uint8)
    x0,y0,x1,y1=c;m=int(PX*.03);y0,y1=max(y0-m,0),y1+m;x0=max(x0,0)
    u,_=cv2.threshold(n[y0:y1,x0:x1],0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    k=np.zeros_like(n);k[y0:y1,x0:x1]=(n[y0:y1,x0:x1]<=u)*255
    num,lab,st,_=cv2.connectedComponentsWithStats(k)
    if num<2: return k
    mayor=st[1:,4].max()
    for i in range(1,num):   # fuera motas y puntas de la letra de al lado
        borde=st[i,0]<=x0+2 or st[i,0]+st[i,2]>=x1-2
        if st[i,4]<PX*PX*.004 or (borde and st[i,4]<mayor*.25): k[lab==i]=0
    return k
def grosor(k):
    d=cv2.distanceTransform(k,cv2.DIST_L2,5);cresta=(d>=cv2.dilate(d,np.ones((3,3))))&(d>PX*.012)
    return float(np.percentile(2*d[cresta],90)/PX) if cresta.sum()>20 else None
def uri(im,f='.jpg'):
    return f"data:image/{'png' if f=='.png' else 'jpeg'};base64,"+base64.b64encode(cv2.imencode(f,im,[cv2.IMWRITE_JPEG_QUALITY,88] if f=='.jpg' else [])[1]).decode()
def plana(k,color,alfa=1.):
    c=[int(color[i:i+2],16) for i in (5,3,1)];o=np.zeros(k.shape+(4,),np.uint8);o[:,:,:3]=c
    o[:,:,3]=np.clip(cv2.GaussianBlur(k.astype(np.float32),(0,0),1.2)*alfa,0,255).astype(np.uint8);return o
# ---------- páginas
CSS='''@page{size:A3 landscape;margin:0}*{box-sizing:border-box}body{font:8.6pt/1.36 Archivo,sans-serif;color:#1b1b1b;margin:0;-webkit-print-color-adjust:exact}
.p{width:420mm;height:296.6mm;padding:12mm 12mm 0;position:relative;break-after:page;overflow:hidden}.p:last-child{break-after:auto}
.pie{position:absolute;left:12mm;right:12mm;bottom:7mm;display:flex;justify-content:space-between;gap:10mm;font-size:7.4pt;color:#666}
h1{font:700 17pt/1.1 Archivo;letter-spacing:-.01em;color:#1f3fae;margin:0}h3{font:700 9pt/1.2 Archivo;margin:0 0 1.5mm}
.g{display:grid;grid-template-columns:58mm 1fr 76mm;gap:8mm;height:266mm}
.gl{font:700 150pt/1 Archivo;color:#1f3fae;letter-spacing:-.03em;margin:4mm 0 2mm -1mm;height:52mm;white-space:nowrap}.gl h3{margin-left:1mm;color:#1b1b1b;letter-spacing:0}.gl.x{font-size:74pt;display:flex;align-items:center}
.nota{margin-top:5.5mm}.nota i{display:block;border-bottom:.2mm solid #aaa;height:7.4mm}
.c{display:grid;gap:4mm 3mm;align-content:start}.v{position:relative;overflow:hidden;background:#fafaf8;aspect-ratio:1.4/1.6}.v.an{aspect-ratio:2.87/1.6}.v img{position:absolute;inset:0;width:100%;height:100%}
.v u{position:absolute;left:0;right:0;border-top:.25mm solid #1f3fae;opacity:.75}.v s{position:absolute;top:0;bottom:0;background:#fff;opacity:.62}
.v.b{background:none;border:.2mm solid #cfcfcf}.v.b u{opacity:.45}
.t{display:flex;gap:2mm;margin-top:1.3mm;font-size:8pt;line-height:1.25;height:10.5mm}.t b{font-weight:700}.t span{flex:1}.t em{font-style:normal;color:#555;display:block}
.tag{flex:none;width:4.6mm;height:4.6mm;color:#fff;font:700 8pt/4.6mm Archivo;text-align:center}
.lado{display:flex;flex-direction:column;gap:5mm}.lado .v{width:60mm}.lado .v.an{width:76mm}.lado p{margin:1mm 0 0;font-size:7.6pt;line-height:1.3;color:#555}
.mz{display:grid;gap:1mm;margin-top:2mm}.mz div{position:relative;display:flex;align-items:center;justify-content:center}.mz .q{border:.2mm solid #d4d4d0;overflow:hidden}.mz .q img{height:100%}
.mz .q small{position:absolute;right:.7mm;bottom:.3mm;font-size:6pt;line-height:1;color:#555}.mz .h{white-space:nowrap;font-weight:700;color:#1f3fae}.mz .l{justify-content:flex-start;gap:2mm;font-size:7.6pt;line-height:1.15}'''
def guias(): 
    a=(VY-1)/2/VY*100;return f'<u style="top:{a:.2f}%"></u><u style="top:{100-a:.2f}%"></u>'
pc=lambda v:f'{v*100:.0f} %'
def casilla(m,an):
    if not m: return f'<div><div class="v b{an}">{guias()}</div><div class="t"><span><em>Código, calle, tipo</em></span></div></div>'
    tot=m['img'].shape[1];x0,_,x1,_=m['c'];g=PX*.04
    velo=f'<s style="left:0;width:{max(x0-g,0)/tot*100:.2f}%"></s><s style="right:0;width:{max(tot-x1-g,0)/tot*100:.2f}%"></s>'
    med=f'Ancho {pc(m["prop"])} · trazo '+(pc(m['tr']) if m['tr'] else 'no medido')+(f' · {m["cm"]:.1f} cm'.replace('.',',') if m['cm'] else '')
    return f'<div><div class="v{an}"><img src="{uri(m["img"])}">{velo}{guias()}</div><div class="t"><i class="tag" style="background:{COL[m["tipo"]]};font-style:normal">{m["tipo"]}</i><span><b>{e(m["cod"])}</b> {e(m["calle"])}<em>{med}</em></span></div></div>'
def puntos(ms,k,tit,lo,hi):
    tp=sorted({m['tipo'] for m in ms}) or list('ADE');W=216;an=W-20;h=12
    o=[f'<h3>{tit}</h3><svg viewBox="0 0 {W} {len(tp)*h+12}" style="width:100%;display:block" font-family="Archivo" font-size="6.6">']
    X=lambda v:16+min(max((v-lo)/(hi-lo),0),1)*(an-4);base=len(tp)*h
    for i in range(5):
        v=lo+(hi-lo)*i/4;o.append(f'<path d="M{X(v):.1f} 0V{base}" stroke="#ddd" stroke-width=".5"/><text x="{X(v):.1f}" y="{base+8}" text-anchor="middle" fill="#666">{v*100:.0f}</text>')
    for j,t in enumerate(tp):
        y=j*h+h/2;o.append(f'<text x="0" y="{y+2.4}" font-weight="700" fill="{COL[t]}">{t}</text>')
        for m in ms:
            if m['tipo']==t and m[k]: o.append(f'<circle cx="{X(m[k]):.1f}" cy="{y}" r="2.7" fill="{COL[t]}" fill-opacity=".55" stroke="{COL[t]}" stroke-width=".6"/>')
    return ''.join(o)+'</svg>'
def lamina(gl,ms,n,tot,ancha=False):
    """ms: muestras de esta hoja; tot: todas las de ese signo"""
    cols,filas=(2,3) if ancha else (4,3);vacia=not tot;an=' an' if ancha else ''
    img=lambda k,c,a=1.:f'<img style="mix-blend-mode:multiply" src="{uri(plana(k,c,a),".png")}">'
    cu=collections.Counter(m['tipo'] for m in tot)
    if vacia: sup=med='';tm='Para dibujar lo que tienen en común.'
    else:
        sup=''.join(img(m['k'],COL[m['tipo']],.34) for m in tot)
        t,c=cu.most_common(1)[0];med=''
        if c>=3: med=img(np.mean([m['k'] for m in tot if m['tipo']==t],0),COL[t]);tm=f'Las {c} placas del tipo {t}. Más oscuro, donde más coinciden: se acerca al modelo común. Lo claro es lo que varía de una placa a otra.'
        else: tm='Hacen falta al menos tres placas del mismo tipo.'
    sub='Hoja para rellenar a mano' if vacia else f'{len(tot)} muestras · '+(f'{len(cu)} tipos' if len(cu)>1 else f'tipo {t}')
    g='<div class="gl"><h3>Letra</h3></div>' if vacia else f'<div class="gl{" x" if len(gl)>1 else ""}">{e(gl)}</div>'
    nota=lambda t,k:f'<div class="nota"><h3>{t}</h3>'+'<i></i>'*k+'</div>'
    izq=f'<div><h1>La misma letra,<br>varias placas</h1>{g}<p style="margin:0">{sub}</p>'+nota('Qué se repite',4)+nota('Qué cambia',4)+nota('¿Una mano o varias?',3)+nota('Cómo la dibujamos',4)+'</div>'
    hueco=[None]*(cols*filas-len(ms)) if vacia else []
    cen=f'<div class="c" style="grid-template-columns:repeat({cols},1fr)">'+''.join(casilla(m,an) for m in list(ms)+hueco)+'</div>'
    der=f'<div class="lado"><div><h3>Todas superpuestas</h3><div class="v b{an}">{sup}{guias()}</div><p>'+('Para calcar unas encima de otras.' if vacia else ' · '.join(f'<b style="color:{COL[k]}">{k}</b> {NOM.get(k,"Sin tipo")}' for k in sorted(cu)))+f'</p></div><div><h3>Letra media</h3><div class="v b{an}">{med}{guias()}</div><p>{tm}</p></div>'
    if not vacia: der+='<div>'+puntos(tot,'prop','Ancho, en % de la altura',0,2.4 if ancha else 1.6)+'</div><div>'+puntos(tot,'tr','Trazo más grueso, en % de la altura',0,.32)+'</div>'
    return f'<div class="p"><div class="g">{izq}{cen}{der}</div></div><!--pie--></div>'
def matriz(M):
    def bloque(L,tit,an):
        o=[f'<h3 style="margin-top:6mm">{tit}</h3><div class="mz" style="grid-template-columns:30mm repeat({len(L)},{an}mm)"><div></div>'+''.join(f'<div class="h">{e(x)}</div>' for x in L)]
        for t in 'ABCDEF':
            o.append(f'<div class="l"><i class="tag" style="background:{COL[t]};font-style:normal">{t}</i>{NOM[t]}</div>')
            for x in L:
                s=[m for m in M if m['g']==x and m['tipo']==t]
                o.append(f'<div class="q" style="height:15.4mm">'+(f'<img src="{uri(plana(s[0]["k"],COL[t]),".png")}"><small>{len(s)}</small>' if s else '')+'</div>')
        return ''.join(o)+'</div>'
    otros=sorted({m['g'] for m in M}-set(ABC)-set(NUM),key=lambda g:(len(g),g))[:10] or ['DE','N vol.','A vol.','S vol.','R vol.','TO vol.','TA vol.']
    return '<div class="p"><h1>Qué letras hay y cuáles faltan</h1><p style="margin:1.5mm 0 0">'+('La primera muestra de cada letra en cada tipo de placa, y cuántas hay.' if M else 'Dibuja o marca cada letra que encuentres en cada tipo de placa.')+' Las casillas vacías son las que habrá que buscar en la calle o reconstruir.</p>'+bloque(ABC,'Letras',12.5)+bloque(NUM+otros,'Números, ligaduras y letras voladas',12.5)+'<!--pie--></div>'
def muestras(D):
    inv=inventario();M=[]
    anchas={g for p in D['placas'] for g,a,b,c,d in p['letras'] if (c-a)/(d-b)>1.28}
    for p in D['placas']:
        im=lee(os.path.join(RAIZ,p['foto']));H,_=endereza(p);t,c=inv.get(p['codigo'],(None,None))
        t=p.get('tipo') or t or '?';c=p.get('calle') or c or 'calle sin anotar'
        for g,*caja in p['letras']:
            pr=(caja[2]-caja[0])/(caja[3]-caja[1]);v=VXA if g in anchas else VX
            r,k=recorte(im,H,caja,v);q=tinta(r,k)
            M.append(dict(g=g,cod=p['codigo'],tipo=t if t in COL else '?',calle=c,img=r,c=k,k=q,prop=pr,tr=grosor(q),cm=p['alto_cm']*(caja[3]-caja[1])/1000 if p.get('alto_cm') else None))
    return M
def pdf(H,sal,aviso=''):
    n=len(H);pie='Alto: de la línea de mayúsculas a la de base, siempre igual. Ancho y trazo: medidos en la foto enderezada, aproximados.'
    H=[h.replace('<!--pie-->',f'<div class="pie"><span>Letras de Toledo · Láminas de análisis</span><span>{aviso or pie}</span><b style="color:#1f3fae">{i}</b></div>') for i,h in enumerate(H,1)]
    tmp=tempfile.mkdtemp();f=os.path.join(tmp,'l.html')
    open(f,'w',encoding='utf8').write(f'<!doctype html><html lang="es"><meta charset="utf8"><title>Letras de Toledo · Láminas de análisis</title><style>{CSS}</style><body>'+''.join(H))
    os.makedirs(os.path.dirname(sal),exist_ok=True);antes=os.path.getmtime(sal) if os.path.exists(sal) else 0
    subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe","--headless=new","--disable-gpu","--no-pdf-header-footer","--user-data-dir="+os.path.join(tempfile.gettempdir(),'kit-toledo-chrome'),"--print-to-pdf="+sal,'file:///'+f.replace('\\','/')],capture_output=True,timeout=180)
    os.remove(f)
    if not os.path.exists(sal) or os.path.getmtime(sal)==antes: sys.exit('No se ha podido escribir el PDF. ¿Está abierto?')
    print(f'{sal}: {n} páginas')
def marcar(D,car):
    os.makedirs(car,exist_ok=True)
    for p in D['placas']:
        H,an=endereza(p);r=cv2.warpPerspective(lee(os.path.join(RAIZ,p['foto'])),H,(an,1000))
        for v in range(0,max(an,1000),20):
            g=1 if v%100 else 2;c=(60,60,255) if v%100==0 else (190,190,255)
            if v%100==0 or p.get('fina'): cv2.line(r,(v,0),(v,1000),c,g);cv2.line(r,(0,v),(an,v),c,g)
            if v%100==0: cv2.putText(r,str(v),(v+3,16),0,.5,(0,0,0),1);cv2.putText(r,str(v),(3,v+16),0,.5,(0,0,0),1)
        for g,x0,y0,x1,y1 in p.get('letras',[]): cv2.rectangle(r,(int(x0),int(y0)),(int(x1),int(y1)),(0,160,0),2)
        cv2.imencode('.png',r)[1].tofile(os.path.join(car,p['codigo']+'.png'))
    print('Placas enderezadas en',car)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--datos',default=os.path.join(DEST,'letras.json'));a.add_argument('--salida');a.add_argument('--en-blanco',action='store_true');a.add_argument('--marcar');a=a.parse_args()
    if a.en_blanco: pdf([lamina('',[],0,[]),matriz([])],a.salida or os.path.join(DEST,'lamina-en-blanco.pdf'),'Líneas azules: arriba, la línea de mayúsculas; abajo, la línea de base.');sys.exit()
    if not os.path.exists(a.datos): sys.exit('Todavía no hay letras marcadas: falta '+a.datos)
    D=json.load(open(a.datos,encoding='utf8'))
    if a.marcar: marcar(D,a.marcar);sys.exit()
    M=muestras(D);H=[];orden=lambda g:(0,ABC.index(g)) if g in ABC else (1,NUM.index(g)) if g in NUM else (2,g)
    for g in sorted({m['g'] for m in M},key=orden):
        s=sorted((m for m in M if m['g']==g),key=lambda m:(m['tipo'],m['prop']));ancha=any(m['img'].shape[1]>VX*PX+1 for m in s)
        q=6 if ancha else 12
        for i in range(0,len(s),q): H.append(lamina(g,s[i:i+q],i,s,ancha))
    H.append(matriz(M));pdf(H,os.path.abspath(a.salida or os.path.join(DEST,'laminas-analisis.pdf')),D.get('aviso',''))
