"""The boards over the big entrances: T_CityNames, 2 x 8 boards of 1024 x 256"""
from where import *; from texlib import *; import numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter
F='/usr/share/fonts/truetype/'; A,B,C_=F+'liberation/LiberationSans-Bold.ttf',F+'dejavu/DejaVuSerif-Bold.ttf',F+'crosextra/Carlito-Bold.ttf'
N=[('FOOD SHOP',(150,44,34),(236,226,196),C_),('BLOCK 12',(214,208,190),(52,58,66),A),('CITY TOWER',(38,58,84),(222,226,226),A),('MARKET HALL',(46,84,60),(232,214,150),B),('SCHOOL No. 4',(222,210,170),(70,48,36),B),('INSTITUTE OF PHYSICS',(70,76,82),(214,220,224),A),('CITY HOSPITAL',(226,228,222),(168,36,32),A),('STAR CINEMA',(84,18,20),(244,196,84),B),('POLICE',(28,52,112),(236,238,240),A),('ST. ANNA',(196,188,168),(48,42,36),B),('BUS STATION',(200,160,40),(40,40,40),A),('LIBRARY',(74,54,40),(226,208,160),B),('RAILWAY YARD',(60,60,58),(224,216,190),C_),('BAKERY',(210,170,110),(90,40,24),B),('PHARMACY',(40,110,80),(236,240,236),A),('HOTEL EUROPA',(50,40,50),(230,190,110),B)]
W,H=2048,2048; im=Image.new('RGB',(W,H)); hi=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); e=ImageDraw.Draw(hi)
for i,(t,bg,fg,f) in enumerate(N):
    x,y=(i%2)*1024,(i//2)*256; d.rectangle((x,y,x+1023,y+255),fill=bg); k=150; 
    while True:
        o=ImageFont.truetype(f,k); b=d.textbbox((0,0),t,font=o)
        if b[2]-b[0]<900: break
        k-=4
    P=(x+512-(b[0]+b[2])/2,y+128-(b[1]+b[3])/2); d.rectangle((x+14,y+14,x+1009,y+241),outline=fg,width=6); d.text(P,t,font=o,fill=fg); e.text(P,t,font=o,fill=255)
    if i==6: d.rectangle((x+40,y+108,x+100,y+148),fill=bg); 
c=np.asarray(im,np.float32)/255; h=np.asarray(hi.filter(ImageFilter.GaussianBlur(2)),np.float32)/255
W_=(1040,1040); big,mid,fine,streak=[noise(f,q,b,W_,an=a) for f,q,b,a in ((160,401,1.1,(1,1)),(40,402,1,(1,1)),(6,403,.8,(1,1)),(50,404,1,(2.4,.14)))]
L=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4).astype(np.float32)
off=sm(.73,.77,.45*big+.3*mid+.2*fine+.05*streak); rust=mix(C(92,48,26),C(150,92,54),mid)*(.6+.5*fine[...,None]); bc=L(c)*(.70+.35*mid[...,None]); bc=mix(bc,C(158,150,136),sm(.45,.95,big)*.22); bc=mix(bc,C(64,54,42),sm(.52,1,streak)*.55); bc=mix(bc,rust,off)
save('x',bc,1.2*h*(1-off)+.2*fine-.3*off,mix(.5,.92,off),W_,out=OUT)
import os; [os.replace(OUT+f'T_Tile_x_{k}.png',TILES+f'T_CityNames_{k}.png') for k in ('BC','N','ORM')]; Image.open(TILES+'T_CityNames_BC.png').convert('RGB').resize((1024,1024)).save(OUT+'names.jpg')
