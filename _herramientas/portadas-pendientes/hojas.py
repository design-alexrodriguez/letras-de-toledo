from PIL import Image,ImageDraw,ImageFont
import json,os,re
os.chdir(os.path.dirname(os.path.abspath(__file__)));os.makedirs('hojas',exist_ok=True)
T=json.load(open('titulos.json',encoding='utf8'));L=json.load(open('orden.json')) if os.path.exists('orden.json') else []
new=[i for i in open('lista.txt').read().split() if os.path.exists(f'fotos/{i}.jpg') and i not in L]
new=sorted(dict.fromkeys(new)); start=-(-len(L)//6); L=L+['']*(start*6-len(L))+new; json.dump(L,open('orden.json','w'))
F=ImageFont.truetype('arial.ttf',20)
for k in range(start*6,len(L),6):
  S=Image.new('RGB',(1980,1960),'white');d=ImageDraw.Draw(S)
  for n,i in enumerate(L[k:k+6]):
    m=Image.open(f'fotos/{i}.jpg').convert('RGB');m.thumbnail((650,970),Image.LANCZOS);x,y=n%3*660,n//3*980;S.paste(m,(x,y))
    t=i[-5:]+' '+re.sub(r'Portada (de la|del|de los) ','',T[i]);d.rectangle((x,y,x+min(640,11*len(t)),y+24),fill='yellow');d.text((x+3,y),t,font=F,fill='red')
  S.save(f'hojas/{k//6:02d}.jpg',quality=86)
print(start,len(L),-(-len(L)//6))
