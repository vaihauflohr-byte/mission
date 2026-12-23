# relecture independante : lit le texte dans les images finales et le compare au texte prevu
import json, re, sys, subprocess, unicodedata, difflib, glob, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageOps
def norme(t): t=t.replace('|',' ').replace('œ','oe').replace('Œ','oe').replace('’',"'"); t=''.join(c for c in unicodedata.normalize('NFD',t) if unicodedata.category(c)!='Mn'); return re.findall(r"[a-z]+",t.lower())
def lire(a):
    n,i,im,t=a; f='/tmp/ocr-%s-%d.png'%(n,i); im.save(f); best=None
    for psm in ('6','4'):
        r=subprocess.run(['tesseract',f,'-','-l','fra','--psm',psm],capture_output=True,text=True).stdout; q=difflib.SequenceMatcher(None,''.join(norme(t)),''.join(norme(r))).ratio()
        if best is None or q>best[0]: best=(q,r)
        if q>.97: break
    os.remove(f); return n,i,best[0],t,best[1]
L=[]
for f in sorted(glob.glob('/root/samson/vues/blocs-*.json')):
    n=f[-7:-5]; im=Image.open('/root/samson/out/samson-%s.jpg'%n)
    for i,(x0,y0,x1,y1,t) in enumerate(json.load(open(f))):
        c=im.crop((max(0,int(x0)-8),int(y0)-6,min(1000,int(x1)+8),int(y1)+6)).convert('L')
        if sum(c.histogram()[:90])>.5*c.width*c.height: c=ImageOps.invert(c)
        c=ImageOps.expand(c.resize((c.width*2,c.height*2),Image.LANCZOS),30,c.getpixel((3,3))); L.append((n,i,c,t))
with ThreadPoolExecutor(2) as e: R=list(e.map(lire,L))
print(len(R),'textes relus ;',sum(q>.97 for _,_,q,_,_ in R),'identiques a la lecture')
for n,i,q,t,r in sorted(R,key=lambda z:z[2]):
    if q<=.97: print(n,i,round(q,3),'|',t.replace('|',' ')[:90],'| LU :',' '.join(r.split())[:100])
