# post.py : soft red halo round the eyes, sheet of the studio views
import sys,numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageFont
D='/mnt/project-files/mission3/monster/'
def halo(p,rs=((6,.9),(22,.55),(70,.25))):
    im=Image.open(p).convert('RGB'); a=np.asarray(im).astype(float)/255; m=np.clip((a[...,0]-1.6*np.maximum(a[...,1],a[...,2]))*2.2,0,1)*(a[...,0]>.55); r=Image.fromarray((m*255).astype('uint8')); o=a.copy()
    for s,k in rs: g=np.asarray(r.filter(ImageFilter.GaussianBlur(s*im.width/1600))).astype(float)/255; o+=k*g[...,None]*np.array([1,.10,.05])*(1.6 if s>10 else 1)
    return Image.fromarray((np.clip(o,0,1)*255).astype('uint8'))
if sys.argv[1]=='city': halo('work/g_city.png').save(D+'monster_v2_street.jpg',quality=92)
else:
    ims=[Image.open('work/g_%s.png'%v).convert('RGB') for v in('size','face','side','back')]; ims=[i.crop((0,120,1000,980)) if k!=1 else i.crop((0,70,1000,930)) for k,i in enumerate(ims)]; W=Image.new('RGB',(2010,1730),(20,22,25))
    for k,i in enumerate(ims): W.paste(i,(k%2*1010,k//2*870))
    W.save(D+'monster_v2_views.jpg',quality=92)
