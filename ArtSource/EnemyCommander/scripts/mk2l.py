# mk2l.py : writes look2.py from v1/look.py
s=open('v1/look.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a[:90]); s=s.replace(a,b)
r("LIN=np.array([.120,.062,.006])","RED=np.array([.270,.010,.016]); LIN=RED")
r("put(12,(.020,.020,.024),.38,.6)","put(12,(.020,.020,.024),.38,.6); put(13,PUR,.82,0,1); put(14,GOLD,.27,1.); put(15,(.013,.010,.014),.34,0,.12); put(16,(.014,.010,.012),.38,0,.1); put(17,PUR*.9,.80,0,1); put(3,(.020,.013,.034),.58,0,.5); put(7,(.013,.010,.017),.46,0,.25); put(8,(.010,.008,.011),.26); put(1,RED*.62,.52,0,.35)")
r("aw=bw.arm_w(V); inner=(p==0)&(((aw<.5)&((V[:,0]*N[:,0]+(V[:,1]-.6)*N[:,1])<0)&(ax>.35)))","aw=bw.arm_w(V)*np.isin(p,(5,15)); Nw=(V[:,0]*N[:,0]+(V[:,1]-.6)*N[:,1]); inner=((p==0)&(Nw<0)&(ax>.25))|((p==2)&(V[:,0]*N[:,0]+(V[:,1]-1.4)*N[:,1]<0)&(ax>.25)); sx=np.where(p==13,(V[:,0]-np.sign(x)*np.interp(zz,[83,112,141],[34,30.6,22.6]))*N[:,0]+(V[:,1]-np.interp(zz,[83,112,141],[8.6,5.6,2.6]))*N[:,1],1.); inner=inner|((p==13)&(sx<0)&(ax>.25)&(zz<98))")
r("pip=np.where((p==0)&~inner,ss(.95,.80,ax)*(ax>-.5),pip); pip=np.where(p==1,ss(.62,.50,ax),pip); pip=np.where(p==2,ss(.95,.80,ax),pip)","pip=np.where((p==0),ss(1.05,.90,ax)*(ax>-.5),pip); pip=np.where(p==1,ss(.70,.58,ax),pip); pip=np.where(p==2,ss(1.0,.85,ax),pip); pip=np.where((p==13)&~inner,np.maximum(ss(1.15,1.0,ax),ss(6.2,6.35,ax)*ss(7.3,7.15,ax)),pip); pip=np.where((p==3)&(zz>112),ss(.55,.42,ax),pip); pip=np.where(p==15,ss(.75,.62,ax),pip); pip=np.where(p==8,ss(.85,.70,ax),pip)")
r("cuff=(p==0)&(r_<11)&(l>L1)","cuff=np.zeros(n,bool)")
r("seam=np.where((p==0)&(aw<.5),np.maximum(ss(.14,.03,np.abs(ax-1.6)),0),seam)","seam=np.where((p==0)&~inner,ss(.14,.03,np.abs(ax-1.8)),seam); seam=np.where(p==3,np.maximum(ss(.10,.03,np.abs(np.abs(x)-6.6-.05*(zz-110))),ss(.10,.03,np.abs(x)))*(np.abs(y-.6)>2),seam); seam=np.where(p==16,ss(.07,.02,np.abs(ax-.28))*.7*(zz>100),seam); seam=np.where((p==0)&~inner,np.maximum(seam,ss(.13,.03,np.abs(np.abs(x)-13.5-.1*np.maximum(118-zz,0)))*(y>2)*.7),seam)")
r("tq=p==6;","""ga=(p==5)&(np.abs(ax-20)<9)&(ax-20<.05); col[ga]=(.014,.010,.012); ro[ga]=.38; cl[ga]=.1; ge=(p==5)&(ax<30)&(np.abs(ax-20+.02)<.16)&(zz<148); col[ge]=YEL*.9; ro[ge]=.5
L12=L1+L2; gr=(p==15)&(np.abs(np.abs(b_)-math.pi)<.24)&(ax>1.0); col[gr]=RED*.9; ro[gr]=.36                  # a red strip on the outside of the gauntlets
B_=bw.B; toe=np.zeros(n)
for s1,q1 in((1,'l'),(-1,'r')):
    an,bl=B_('foot_'+q1),B_('ball_'+q1); dr=bw.un(np.array([(bl-an)[0],(bl-an)[1],0])); he=np.array([an[0],an[1],0])-dr*6.2; t_=(V-he)@dr; m_=(p==8)&(x*s1>0)&(zz<12); toe[m_]=ss(20.8,21.0,t_[m_]+.35*np.abs((V[m_]-he)@np.array([-dr[1],dr[0],0])))
    kx=np.abs(x)-np.interp(zz,[8,50,93],[14.1,12.3,10]); st_=(p==7)&(x*s1>0)&(kx>1)&(zz>30); w_=np.abs(y+.3-.02*(zz-50)); col=np.where((st_&(w_<.85))[:,None],RED*.75,col); col=np.where((st_&(np.abs(w_-1.05)<.2))[:,None],YEL*.8,col)
g1=toe>.5; col[g1]=GOLD; ro[g1]=.24; me_[g1]=1; cl[g1]=0; rg_=(p==8)&(np.abs(zz-12.6-.3*y*.2)<1.2)*1>0
hl=(p==9)&(zz>1.0)&(zz<1.3); tq=p==6;""")
r("(('l',1,(.23,.02,-1),(.10,-.36,-1),-16),('r',-1,(-.22,.06,-1),(-.10,-.22,-1),14))","(('l',1,(.17,-.03,-1),(.02,-.55,-1),-16),('r',-1,(-.16,.02,-1),(-.03,-.34,-1),14))")
r("((0,1,2),(3,4,5,6,10,11,12),(7,),(8,9))","((0,1,2,13,14,17),(3,4,5,6,10,11,12,15,16),(7,),(8,9))")
i=s.index("    m=np.isin(p,(0,1)); W[m]=skinw.skirt"); j=s.index("    m=p==2; W[m]=0;")
s=s[:i]+"""    m=np.isin(p,(0,1,13,14,17)); tt=ss(74,112,zz[m]); tn=ss(147,153,zz[m])*.0; W[m]=0; I_m=np.where(m)[0]; W[I_m,GI['spine_04']]=.25+.75*tt; W[I_m,GI['pelvis']]=.75*(1-tt)          # the coat hangs from the shoulders, the arms don't move it
    m=np.isin(p,(3,4,6,10,12)); m=m|((p==11)&(zz>84)&(zz<119)); t=ss(106,98,zz)[:,None]*m[:,None]; Wp=np.zeros_like(W); Wp[:,GI['pelvis']]=1; W=W*(1-t)+Wp*t
    m=np.isin(p,(10,12))|((p==11)&(np.abs(x)<8.5)&(y<0)&(zz<107)&(zz>84)); W[m]=0; W[np.where(m)[0],GI['pelvis']]=1
    m=((p==11)&(zz>107))|(p==6)|((p==16)&(zz>90)); W[m]=skinw.sw(np.c_[x[m]*.55,y[m],zz[m]])
    m=p==15; c0=np.where(p==5)[0][::4]; kc=cKDTree(V[c0]); W[m]=0; W[np.where(m&(x>0))[0],GI['lowerarm_l']]=1; W[np.where(m&(x<0))[0],GI['lowerarm_r']]=1
"""+s[j:]
r("cam.data.clip_end=9999; ims=[]","cam.data.clip_end=9999; VW.update(head=((1,-2,160),420,-20,2,190)); ims=[]")
r("# look.py body.npz","# look2.py (made by mk2l.py) body.npz"); r("st=max(1,int(n/150000)); I=np.arange(0,n,st); W0=skinw.sw(V[I])","st=max(1,int(n/110000)); I=np.arange(0,n,st); W0=skinw.sw(V[I]).astype(np.float32)"); r("W=np.zeros((n,len(NB))); \n","W=np.zeros((n,len(NB)),np.float32); \n"); r("W=W*(1-t)+Wp*t\n    m=np.isin(p,(10,12))|","t=t.astype(np.float32); W*=(1-t); W[:,GI['pelvis']]+=t[:,0]; del Wp\n    m=np.isin(p,(10,12))|"); r("Wp=np.zeros_like(W); Wp[:,GI['pelvis']]=1; t=","Wp=0; t=",0) if False else None
r("w=1/np.maximum(d,.02)**2; W[m]=(w0[j]*w[...,None]).sum(1)/w.sum(1)[:,None]","w=(1/np.maximum(d,.02)**2).astype(np.float32); w/=w.sum(1,keepdims=True); mi=np.where(m)[0]\n        for c_ in range(0,len(mi),200000): sl=slice(c_,c_+200000); W[mi[sl]]=(w0[j[sl]]*w[sl][...,None]).sum(1)")
r("W=weights(); V=posing.lbs(V,posing.blend(W,NB,DL))","W=weights(); Mb=np.stack([DL[q] for q in NB]).astype(np.float32); V=np.concatenate([posing.lbs(V[c_:c_+200000],np.einsum('vb,bij->vij',W[c_:c_+200000],Mb)) for c_ in range(0,n,200000)]); del W")
r("Wp=np.zeros_like(W); Wp[:,GI['pelvis']]=1; t=t.astype","t=t.astype"); r("W[:,GI['pelvis']]+=t[:,0]; del Wp","W[:,GI['pelvis']]+=t[:,0]")
r("put(7,(.013,.010,.017),.46,0,.25)","put(7,(.017,.013,.024),.80,0,.8)"); r("col*=(1+.22*nz+.12*nf)[:,None]","nz=np.where(p==5,nz*.25,nz); col*=(1+.22*nz+.12*nf)[:,None]")
r("put(5,(.62,.60,.63),.72,0,.35)","put(5,(.62,.60,.63),.74,0,.10)")
r("put(6,(.62,.335,.030),.42,0,.45)","put(6,(.330,.012,.018),.42,0,.45)"); r("col[st]=np.array([.085,.020,.17])","col[st]=np.array([.150,.006,.010])")   # Alex: the tie red
r("# ---- pose\n","if os.environ.get('DUMP'): np.savez(os.environ['DUMP'],V=V.astype(np.float32),N=N.astype(np.float32),p=p.astype(np.int8),A=np.concatenate([col,ro[:,None],me_[:,None],cl[:,None]],1).astype(np.float32)); print('dumped'); sys.exit()\n# ---- pose\n")
open('look2.py','w').write(s)
f=open('face.py').read(); a="1.22-bow,1.24"
if a in f: f=f.replace(a,"1.12-bow,1.14").replace("lc=np.array([.400,.085,.095])","lc=np.array([.360,.090,.095])").replace("-.12*lipm-","-.03*lipm-"); open('face.py','w').write(f)
