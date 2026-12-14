import json,sys,math,re,unicodedata,collections,glob
import xml.etree.ElementTree as ET
sys.path.insert(0,'pylib'); import networkx as nx
P=json.load(open('placas.json',encoding='utf8'))
Zs=json.load(open('osm/zonas.json',encoding='utf8'))
# zona, tipo visual, calles del mapa, prioridad
A,B,D,E,F='ABDEF'
m={0:(6,A,'Callejón Bodegones'),1:(6,A,'Cuesta de la Ciudad'),2:(3,A,'Callejón Menores'),3:(6,A,'Calle de San Marcos'),4:(5,A,'Calle Tendillas'),5:(5,A,'Plaza de Capuchinas'),
6:(7,A,'Travesía del Arquillo'),7:(7,A,'Travesía del Arquillo'),8:(0,A,None),9:(7,A,'Calle Alamillos de San Martín'),10:(0,A,None),11:(0,F,None),12:(0,F,None),13:(0,F,None),
14:(5,A,'Calle de los Buzones'),15:(5,D,'Calle de los Buzones'),16:(6,A,'Plaza Valdecaleros'),17:(7,F,'Calle de las Bulas'),18:(7,A,'Calle de la Virgen de Gracia'),19:(11,A,'Calle de las Airosas'),
20:(5,D,'Calle de Santa Eulalia'),21:(5,A,'Calle de Santa Eulalia'),22:(3,A,'Callejón de los Usillos'),23:(4,A,'Callejón de San Ginés'),24:(2,A,'Callejón de San Pedro'),25:(3,A,'Calle Alfileritos'),
26:(4,F,'Callejón de Nuncio Viejo'),27:(4,A,'Callejón de Nuncio Viejo'),28:(10,E,'Calle San Juan de la Penitencia'),29:(10,A,'Calle San Juan de la Penitencia'),30:(6,A,'Calle Santa Úrsula'),
31:(9,A,'Calle Pozo Amargo'),32:(9,D,'Calle Pozo Amargo'),33:(3,A,'Callejón de los Dos Codos'),34:(3,A,'Callejón de los Dos Codos'),35:(3,A,'Callejón de San José'),36:(10,D,'Cuesta de los Pascuales'),37:(10,A,'Cuesta de los Pascuales'),
38:(2,A,'Plaza Mayor'),39:(2,A,'Calle de Juan Labrador'),40:(2,A,'Calle del Coliseo'),41:(7,A,'Calle Real'),42:(10,A,'Calle San Miguel'),43:(0,A,None),44:(4,A,'Plaza de San Vicente'),45:(6,A,'Calle Santo Tomé'),46:(2,A,'Calle de Santa Justa'),
47:(8,A,'Plaza San Cipriano'),48:(9,A,'Plaza de San Andrés'),49:(8,A,'Calle San Bartolomé'),50:(4,A,'Plaza Santa Clara'),51:(6,A,'Callejón de Jesús y María'),52:(5,A,'Calle de San Clemente'),53:(9,A,'Plaza Santa Isabel'),54:(10,F,'Calle de San Lorenzo'),
55:(6,F,'Calle San Pedro Mártir'),56:(0,F,None),57:(10,A,'Cuesta de San Justo'),58:(0,A,None),59:(10,A,'Plaza del Colegio de Infantes'),61:(2,A,'Calle del Arco de Palacio'),62:(10,B,'Bajada del Barco'),63:(6,B,'Calle La Trinidad'),
64:(3,None,'Calle Alfileritos'),65:(10,F,'Callejón Alcahoz'),66:(10,F,'Bajada del Barco'),67:(4,F,'Callejón Cubillo de San Vicente'),68:(2,E,'Calle de la Chapinería'),69:(2,F,'Callejón El Diablo'),70:(2,D,'Callejón El Infierno'),71:(2,D,'Calle del Hombre de Palo'),
72:(3,D,'Calle Sillería'),73:(7,D,'Travesía de la Judería'),74:(2,E,'Calle de Toledo de Ohio'),75:(2,F,'Calle de Toledo de Ohio'),76:(4,E,'Callejón Cubillo de San Vicente'),77:(7,E,'Travesía del Judío'),78:(10,E,'Bajada del Barco'),79:(6,F,'Calle Santo Tomé'),80:(3,F,'Calle Cristo de la Luz'),82:(2,B,'Calle de La Sinagoga'),83:(1,A,'Calle de la Magdalena')}
if __name__=='__main__':
  names={c[0]:z for z in Zs for c in Zs[z]['calles']}
  for i,v in m.items():
    if v[2] and names.get(v[2])!=str(v[0]): print('REV',i,v,names.get(v[2]))
  print([i for i in range(82) if i not in m])
  def base(s): return [c for c in unicodedata.normalize('NFD',unicodedata.normalize('NFKC',s.replace('Ñ','ñ'))).upper() if c.isalnum()]
  for t in 'ADE':
    C=collections.Counter()
    for i,v in m.items():
      if v[1]==t and P[i]['certeza']=='vista en foto' and P[i]['texto_placa']: C.update(base(re.sub(r'\[.*?\]','',P[i]['texto_placa']).replace('º','')))
    print(t,sum(1 for i,v in m.items() if v[1]==t and P[i]['certeza']=='vista en foto'),sorted(C.items(),key=lambda x:-x[1]),'FALTAN',[c for c in 'ABCDEFGHIJKLMNÑOPQRSTUVWXYZ0123456789' if c not in C])
