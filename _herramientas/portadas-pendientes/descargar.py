import sys,os,hashlib,subprocess,time
from PIL import Image
os.chdir(os.path.dirname(os.path.abspath(__file__))); out='fotos'; os.makedirs(out,exist_ok=True)
for i in open('lista.txt').read().split():
    f=f'{out}/{i}.jpg'
    if os.path.exists(f): continue
    h=hashlib.md5(f'https://descargasarchivo.toledo.es/medium.raw?id={i}'.encode()).hexdigest()
    u=f'https://proxy.europeana.eu/media/110/https___hispana_mcu_es_lod_oai_descargasarchivo_toledo_es_pandora_{i}_ent0/{h}'
    for k in range(2):
        r=subprocess.run(['curl','-sL','-m','60','-o',f,'-w','%{http_code}',u],capture_output=True).stdout.decode()
        try: s=Image.open(f).size; print(i,r,s,flush=True); break
        except Exception:
            print(i,r,'MAL',flush=True)
            if os.path.exists(f): os.remove(f)
            time.sleep(20)
            if r in('403','429'): sys.exit('bloqueado')
    time.sleep(30)
