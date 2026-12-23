# -*- coding: utf-8 -*-
"""Vignettes 3:4 des chapitres (site Mission) : un morceau de dessin par chapitre, sans texte."""
import sys; sys.path.insert(0,'/root/samson')
from dessins import morceau, source
from PIL import Image
# (dessin, x gauche, y haut, hauteur)
V={1:('p01-4',478,60,770),2:('p02-4',500,30,640),3:('p03-1',190,270,800),4:('p04-5',414,40,826),5:('p05-5',425,90,720),6:('p06-2',385,202,688),7:('p07-3',300,130,760),8:('p08-4',160,190,800),9:('p09-1',255,20,727),10:('p10-3',890,20,630),11:('p11-3',300,100,770),12:('p12-2',430,60,747),13:('p13-4',395,130,747),14:('p14-2',386,60,800),15:('p15-4',270,60,820)}
def boite(n):
    k,x,y,h=V[n]; return k,(x,y,x+round(h*.75),y+h)
if __name__=='__main__':
    L=[]
    for n in V:
        k,b=boite(n); W,H=Image.fromarray(source(k)).size
        assert b[0]>=0 and b[1]>=0 and b[2]<=W and b[3]<=H,(n,b,W,H)
        im=morceau(k,b,480,640); L.append(im)
        if len(sys.argv)>1: im.save(sys.argv[1]+'/v%02d.webp'%n,'WEBP',quality=62,method=6)
    v=Image.new('RGB',(5*250,3*330),(255,0,255))
    for i,im in enumerate(L): v.paste(im.resize((240,320),Image.LANCZOS),((i%5)*250,(i//5)*330))
    v.save('/root/samson/vues/vignettes.jpg',quality=90)
