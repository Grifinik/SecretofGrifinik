import sys,glob; from PIL import Image,ImageDraw
out,cols=sys.argv[1],int(sys.argv[2]); fs=[f for a in sys.argv[3:] for f in sorted(glob.glob(a))]; im=[Image.open(f).convert('RGB') for f in fs]; w,h=im[0].size; rows=-(-len(im)//cols); S=Image.new('RGB',(w*cols,h*rows))
for i,(q,f) in enumerate(zip(im,fs)): q=q.resize((w,h)); ImageDraw.Draw(q).text((5,4),f.split('/')[-1][:-4],fill=(255,255,0)); S.paste(q,(i%cols*w,i//cols*h))
S.save(out,quality=88)
