"""Three soft clouds in one picture (R, G, B): stains, dirt and puddles for the materials of the city"""
from where import *; from texlib import *; from PIL import Image
W=(400,400); a=[noise(f,q,b,W,n=512) for f,q,b in ((120,501,1.3),(70,502,1.1),(150,503,1.5))]; Image.fromarray((np.stack(a,-1)*255+.5).astype(np.uint8)).save(TILES+'T_CityNoise_M.png')
