# tune_black.py IN OUT : makes the baked plates really black and takes the faint glow off the plates (only the lines, edges
# and eyes keep glowing). Without it Unreal's daylight showed him as copper (1 January 2027). Run once, right after bake5.py.
import sys,numpy as np; from PIL import Image
I,O=sys.argv[1:3]; lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4).astype(np.float32); srgb=lambda c:np.where(c<.0031308,c*12.92,1.055*np.clip(c,1e-6,None)**(1/2.4)-.055); T=np.arange(256)/255
def go(n,f):
    a=np.asarray(Image.open(f'{I}/GrifSoldier_{n}.png').convert('RGB')); Image.fromarray((np.clip(srgb(f(lin(T)[a])),0,1)*255+.5).astype(np.uint8)).save(f'{O}/GrifSoldier_{n}.png',compress_level=6)
go('BaseColor',lambda c:.034*(c/np.array([.165,.137,.125],np.float32))**1.35*np.array([1,.95,.95],np.float32))      # middle .165 -> .034, scratches keep their contrast
def glow(c): m=c.max(-1,keepdims=True); return c*np.clip((m-.045)/(1-.045),0,1)/np.maximum(m,1e-4)
go('Emissive',glow)
