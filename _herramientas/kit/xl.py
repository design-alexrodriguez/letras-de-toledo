import sys;sys.argv=['x']
src=open('kit/build.py',encoding='utf8').read().split("CSS='''")[0];exec(src)
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule
wb=Workbook();HF=Font(name='Archivo',bold=True,color='FFFFFF');FL=PatternFill('solid',fgColor='1F3FAE')
def sheet(ws,head,rows,w):
  ws.append(head)
  for r in rows: ws.append(r)
  for c in ws[1]: c.font=HF;c.fill=FL;c.alignment=Alignment(wrap_text=True,vertical='center')
  for row in ws.iter_rows(min_row=2):
    for c in row:c.font=Font(name='Archivo',size=10);c.alignment=Alignment(wrap_text=True,vertical='top')
  for i,x in enumerate(w): ws.column_dimensions[chr(65+i) if i<26 else 'A'+chr(39+i)].width=x
  ws.freeze_panes='B2';ws.row_dimensions[1].height=32
def dv(ws,col,opts,n):
  v=DataValidation(type='list',formula1='"'+','.join(opts)+'"',allow_blank=True);ws.add_data_validation(v);v.add(f'{col}2:{col}{n}')
ws=wb.active;ws.title='Inventario'
zn=lambda z:Zs[str(z)]['nombre'] if z else 'Sin situar'
H=['Código','Zona','Calle (nombre actual)','Esquina, n.º o punto','Latitud','Longitud','Texto exacto (línea / línea)','Tipo (A-F)','Letra','Color','N.º de piezas','Medidas (cm)','Estado (1-4)','Letras y rasgos singulares','Pareja con (código)','Generación (después)','Autor o atribución','Fuente de la atribución','Fecha de la foto','Archivos de foto','Notas']
sheet(ws,H,[[None]*len(H) for _ in range(300)],[10,7,28,28,11,11,34,9,14,13,9,13,9,30,12,14,24,30,13,26,36])
dv(ws,'H',list('ABCDEF'),301);dv(ws,'I',['Pintada','En relieve','Impresa','No se aprecia'],301);dv(ws,'J',['Azul claro','Cobalto','Negro','Otro'],301);dv(ws,'M',list('1234'),301);dv(ws,'P',['1','2','3','4','5','Sin determinar'],301);dv(ws,'B',[str(i) for i in range(1,12)],301)
ws=wb.create_sheet('Placas que buscar')
sheet(ws,['Código','Zona','Nombre de la zona','Calle en el plano','Cómo la cita la fuente','Dónde','Texto leído en la fuente','Tipo visual','Descripción','Generación probable','Atribución','Rasgos','Certeza','Fuente','Nota','¿Encontrada?'],
 [[COD[i],m[i][0] or None,zn(m[i][0]),m[i][2],P[i]['calle'],P[i]['ubicacion'] or donde(i),P[i]['texto_placa'],m[i][1],P[i]['tipo'],P[i]['generacion_probable'],P[i]['atribucion'],P[i]['rasgos'],P[i]['certeza'],P[i]['fuente'],P[i]['nota'],None] for i in order],[9,7,30,28,28,32,34,9,30,11,30,30,14,44,50,15])
dv(ws,'P',['Sí','No está','Pendiente'],90)
ws=wb.create_sheet('Calles')
rows=[[z,Zs[str(z)]['nombre'],n,c[0],round(mid(c)[0]/1e4+39.85,6),round(mid(c)[1]/1e4-4.03,6),None,None,None] for z in range(1,12) for n,c in enumerate(Zs[str(z)]['calles'],1)]
sheet(ws,['Zona','Nombre de la zona','N.º en el plano','Calle','Latitud aprox.','Longitud aprox.','Revisada','Tipos vistos','Notas'],rows,[7,42,9,38,12,12,12,14,40]);dv(ws,'G',['Sí','A medias','No'],len(rows)+1)
ws=wb.create_sheet('Letras')
L='ABCDEFGHIJKLMNÑOPQRSTUVWXYZ0123456789'
sheet(ws,['Letra']+[f'Tipo {t}' for t in 'ABCDEF'],[[x]+[f'=SUMPRODUCT((Inventario!$H$2:$H$301="{t}")*ISNUMBER(SEARCH($A{r},Inventario!$G$2:$G$301)))' for t in 'ABCDEF'] for r,x in enumerate(L,2)],[9]+[11]*6)
for r,x in enumerate(L,2):ws.cell(r,1).value=x
ws['I1']='Cuántas placas de tu inventario contienen cada letra. Se calcula solo al rellenar «Texto exacto» y «Tipo». 0 = falta por encontrar.';ws['I1'].alignment=Alignment(wrap_text=True);ws.column_dimensions['I'].width=48;ws.row_dimensions[1].height=48
ws.conditional_formatting.add('B2:G38',FormulaRule(formula=['B2=0'],font=Font(color='BBBBBB')))
for w in wb: 
  if w.title!='Letras': w.auto_filter.ref=w.dimensions
dst=OUT+r'\inventario-placas.xlsx'
if os.path.exists(dst): dst=dst.replace('.xlsx','-nuevo.xlsx')
wb.save(dst);print('ok',len(rows))
