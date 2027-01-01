# mk2.py : writes body2.py (new outfit: coat over the shoulders, shirt, waistcoat, straps, gauntlets, high boots) from v1/body.py
s=open('v1/body.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a[:90]); s=s.replace(a,b)
def cut(a,b,new):
    global s; i=s.index(a); j=s.index(b,i); s=s[:i]+new+s[j:]
cut("COAT=[","SUIT=[","COAT=[(26,27,31,35.5),(48,25.5,28.5,34),(70,24,25.5,32.5),(94,22,21.5,31),(116,19.5,17.4,29.4),(130,17.4,15.2,27.6),(140,15.4,14.4,26.0),(146,13.4,13.5,24.2),(149.6,11.6,12.2,20.6),(152,9.8,10.8,15.6),(154,8.4,9.4,10.8)]\n")
r("IC,IS=I_(COAT),I_(SUIT)","IC,IS=I_(COAT),I_(SUIT); ZT=154.0")
cut("AL=PI(","def edge","AL=PI(*zip(*[(26,60),(60,64),(90,67),(106,65),(124,55),(140,39),(148,31),(156,36)])); AR=PI(*zip(*[(26,66),(60,70),(90,72),(106,68),(124,57),(140,40),(148,31),(156,36)]))\n")
r("norm_angle(P,IC,26,152.5)","norm_angle(P,IC,26,ZT)")
cut("def coat_folds(P):","CUFF=lambda","""def coat_folds(P):
    x,y,z=P.T; a=np.arctan2(x,-(y-YC)); t=np.clip((142-z)/114,0,1); f=ss(.03,.85,t)*(1.55*np.sin(a*6+.9*np.sin(a*2.6+1)+.9*t)+.95*np.sin(a*10.5+2-1.5*t)+.35*np.sin(a*19+3*t)); return f*(.45+.75*t)+.22*fbm(P,.09,3,5)+.25*ss(150,140,z)*ss(118,130,z)*np.sin(np.abs(a)*7+z*.35)
def arm_folds(P):
    def gg(l,b,L1,L2,s):
        ib=.5+.5*np.cos(b); e=np.exp(-((l-L1)/7.5)**2); g=e*(.25+.75*ib)*(.55*np.sin(l*.95+1.1*np.cos(b)+s*.7+.9*np.sin(b*2+1)))+.26*e*np.sin(l*1.9+2*np.sin(b)+1)*ib; return g+.26*ss(L1+3,L1+10,l)*np.sin(l*.8+1.8*np.sin(b+.6*s)+.5)+.24*ss(L1-3,8,l)*ss(1,6,l)*np.sin(l*.6+2.2*np.sin(b+1+s*.4))
    (l1,b1,_,L1,L2,s),(l2,b2,_,_,_,_),t=armc(P,0),armc(P,1),armbis(P); return gg(l1,b1,L1,L2,s)*(1-t)+gg(l2,b2,L1,L2,s)*t+.14*fbm(P,.16,3,9)
def coat_model():
    m=Model(); m.cur='coat'; solid(m,COAT,YC,k=.5,z0=22,z1=ZT); return m
""")
r("lo,hi,h=(-58,-26,24),(58,30,156),.34*SC","lo,hi,h=(-42,-32,24),(42,36,158),.36*SC")
r("    a,A,r=edge(P); aw=arm_w(P); op=(A-np.abs(a))*np.radians(1)*r; op=np.where((aw>.5)|(P[:,1]>YC+4),-50,op); vent=","    a,A,r=edge(P); op=(A-np.abs(a))*np.radians(1)*r; op=np.where(P[:,1]>YC+6,-50,op); vent=")
r("return op,vent,hem,CUFF(P),np.minimum(P[:,2]-149.6,10.0-np.hypot(P[:,0],(P[:,1]-1.4)*.98))","return op,vent,hem,np.full(len(P),-50.),np.minimum(P[:,2]-149.6,10.0-np.hypot(P[:,0],(P[:,1]-1.4)*.98))")
r("LAP=[(-.6,109),(5.9,137.5),(3.3,139.2),(4.9,146.2),(2.6,151.5),(-.6,153)]","LAP=[(-.6,104),(7.6,134.5),(4.4,137.0),(6.6,145.6),(3.2,151.5),(-.6,153)]"); r("u=(np.abs(a)-A)*.30","u=(np.abs(a)-A)*.40"); r("(arm_w(P)<.6),poly(u,P[:,2],LAP)","(P[:,2]>90),poly(u,P[:,2],LAP)")
# ---- the empty sleeves
r("COL=[(146.5","""SLV={}
def slv_part(m,s,off=0.,z0=0.,z1=1.):
    A_,B_,C_=vec(s*20.6,2.4,146.0),vec(s*30.6,5.6,112),vec(s*34.0,8.6,83.5); SLV[s]=(A_,B_,C_); fr=vec(s*.10,-1,0)
    part(m,A_,B_+un(B_-A_)*1.5,fr,[(0,2.6+off,2.6+off,1.6+off),(.16,5.0+off,5.0+off,2.7+off),(.40,5.9+off,5.7+off,3.4+off),(1,5.2+off,5.2+off,3.2+off)],k=2.2,n=2.1); part(m,B_,C_+un(C_-B_)*4,fr,[(0,5.2+off,5.2+off,3.2+off),(.6,5.4+off,5.2+off,3.3+off),(1,6.0+off,5.8+off,3.7+off)],k=2.2,n=2.1)
def slv_l(P): s=np.where(P[:,0]>0,1.,-1.); q=P*np.stack([s,np.ones(len(P)),np.ones(len(P))],1); A_,B_,C_=SLV[1]; return (q-C_)@un(C_-B_)
for s in(1,-1):
    m=Model(); slv_part(m,s); lo,hi,h=((18,-9,76) if s>0 else (-44,-9,76)),((44,20,150) if s>0 else (-18,20,150)),.28*SC; G,n=field(m,lo,hi,h); ix=band(G,3); P=pts(ix,lo,h); l=slv_l(P); a=np.arctan2(P[:,0]-s*30,P[:,1]-5); wr_=.42*np.sin(P[:,2]*.42+1.6*np.sin(a+s)+s)*ss(82,96,P[:,2])*ss(140,124,P[:,2])+.30*np.exp(-((P[:,2]-112)/7)**2)*np.sin(P[:,2]*.95+2*np.cos(a))+.5*np.sin(a*3+P[:,2]*.05)*ss(144,130,P[:,2])*.5; d=G[ix]-wr_; H=np.full(G.shape,5,np.float32); H[ix]=np.maximum(np.maximum(d,-(d+.7)*ss(-9,-4,l)-5*ss(-4,-9,l)),l); out(H,lo,h,13,lambda v:-slv_l(v),smooth=10)
COL=[(146.5""")
# ---- waistcoat instead of the jacket
r("def suit_cut(P): x,y,z=P.T; v_=np.where(y<YC,-poly(x,z,VEE),-50); cut=np.where(y<YC,np.minimum(ss(101,84,z)*2.6+.05-np.abs(x-.9),(99.5-z)),-50); return v_,cut,85.2+.05*np.abs(x)*0-z",
"""def vest_top(P): x,y,z=P.T; return z-np.where(y<YC,119.6+.42*np.abs(x)-.55*np.maximum(np.abs(x)-9,0),123.4)
def suit_cut(P): x,y,z=P.T; hem=np.where(y<YC,96.6-3.6*np.exp(-((np.abs(x)-4.8)/3.2)**2),96.4); return vest_top(P),np.where((y<YC)&(z<99.5),.9-.0*z-np.abs(x)-(z-91)*.10,-50),hem-z""")
cut("SL=[(.3,112.6)","sh=d+1.15","""ix_,P_s,d_s=ix,P,d
def straps(P):       # two straps over the shoulders and one under each arm, 2.7 cm wide
    x,y,z=P.T; ax=np.abs(x); f=y<YC+1.0; c=np.where(f,np.interp(z,[118,132,148],[8.2,9.0,9.8]),np.interp(z,[118,135,150],[4.6,7.6,9.8])); w1=np.abs(ax-c)-1.35; w1=np.maximum(w1,117-z); w2=np.maximum(np.abs(z-np.where(f,131.5-.10*(ax-9),131.0))-1.15,np.where(f,9.0-ax,7.2-ax)); return np.minimum(w1,w2)
q=straps(P); H=np.full(G.shape,5,np.float32); dd=d+1.15; H[ix]=np.maximum(np.maximum(dd-.62,-(dd+.05)),np.maximum(q,-(vest_top(P)+3.0)*0-50)); H[ix]=np.where(P[:,2]>152,5,H[ix]); out(H,lo,h,16,lambda v:-straps(v),smooth=4)
""")
r("shz=np.maximum(P[:,2]-151,104-P[:,2]); H[ix]=np.maximum(np.maximum(sh,-(sh+1.0)),np.maximum(shz,P[:,1]-YC)); out(H,lo,h,5)","H=None")
r("d=G[ix]-suit_folds(P); Gs=G; Gs[ix]=d","d=G[ix]-suit_folds(P); G[ix]=d")
r("# knot of the tie and the shirt collar","""# the shirt: body and sleeves in one
def shirt_model():
    m=suit_model(-1.15)
    for s,q in((1,'l'),(-1,'r')): sh_,el,wr=B('upperarm_'+q),B('lowerarm_'+q),B('hand_'+q); m.cone(sh_+vec(-s*1.8,0,.2),el,5.15,4.35,k=4.5); m.cone(el,wr,4.35,3.75,k=2.6)
    return m
garter=lambda P:(lambda l,a,r,L1,L2,s:np.where((r<8)&(P[:,2]<148),np.abs(l-15.2)-1.15,9.))(*armc(P))
lo,hi,h=(-56,-18,92),(56,18,153),.30*SC; G,n=field(shirt_model(),lo,hi,h,24); ix=band(G,2.5); P=pts(ix,lo,h); w=arm_w(P); ga=garter(P); d=G[ix]-suit_folds(P)*(1-w)-arm_folds(P)*w*(1-ss(1.5,-.5,ga))-.22*np.sin(P[:,2]*.7+np.abs(P[:,0])*.9)*ss(113,121,P[:,2])*ss(136,126,P[:,2])*(1-w)+.10*0; G[ix]=np.maximum(d-.30*ss(.12,-.12,ga)+.22*np.exp(-((np.abs(ga+1.15)-1.9)/.6)**2)*(ga<3),np.maximum(np.maximum(P[:,2]-151,97-P[:,2]),(lambda q:np.where((q[2]<9)&(q[0]>q[3]),q[0]-(q[3]+q[4]-10.0),-50.))(armc(P)))); out(G,lo,h,5,lambda v:garter(v)+20,smooth=4)
# the gauntlets of her gloves: to the middle of the forearm, higher on the outside
def gau(P): l,a,r,L1,L2,s=armc(P); return (L1+L2-13.2-1.7*np.cos(a-math.pi))-l
m=Model()
for q in 'lr': el,wr=B('lowerarm_'+q),B('hand_'+q); f=un(wr-el); L2_=np.linalg.norm(wr-el); m.cone(el+f*(L2_-19),wr-f*3,5.55,3.85,k=1.); m.cone(wr-f*3,wr+f*2.2,3.85,3.55,k=1.)
lo,hi,h=(-60,-22,78),(60,8,118),.20*max(SC,.6)
for s in(1,-1):
    wr=B('hand_l')*(s,1,1); el=B('lowerarm_l')*(s,1,1); c0=np.minimum(wr,el)-8; c1=np.maximum(wr,el)+8; G,n=field(m,tuple(c0),tuple(c1),h); ix=band(G,1.5); P=pts(ix,tuple(c0),h); l,a,r,L1,L2,_=armc(P); g=gau(P); G[ix]=np.maximum(np.maximum(G[ix]-.12*np.sin(l*2.2+1.5*np.sin(a))*np.exp(-((l-L1-L2+1.5)/3)**2)-.14*ss(1.1,.9,np.abs(g+.9)),-(G[ix]+.5)),np.maximum(g,l-(L1+L2+1.8))); H=G; H[np.where(np.abs(G)>=1.5)]=np.where(G[np.where(np.abs(G)>=1.5)]<0,5,G[np.where(np.abs(G)>=1.5)]); out(H,tuple(c0),h,15,lambda v:-gau(v),smooth=6)
# knot of the tie and the shirt collar""")
r("poly(P[:,0],P[:,2],TIE),9.)\nq=tie(P)","poly(P[:,0],P[:,2],TIE),9.)\nix,P,d=ix_,P_s,d_s; sh=d+1.15; G=np.full(Gsh,5,np.float32); q=tie(P)"); r("P=pts(ix,lo,h); d=G[ix]-suit_folds(P); G[ix]=d","P=pts(ix,lo,h); d=G[ix]-suit_folds(P); G[ix]=d; Gsh=G.shape; LOS,HS=lo,h")
r("ss(146,138,P[:,2]),-(sh+.2)),q); out(H,lo,h,6,smooth=14)","ss(146,138,P[:,2]),-(sh+.2)),q); out(H,LOS,HS,6,smooth=14)")
# ---- trousers: narrow, inside the boots
r("[(0,6.6,10.4,8.2),(.2,7.3,9.8,8.0),(.55,6.8,7.6,6.8),(1,5.9,5.8,5.4)]","[(0,6.6,10.2,8.0),(.2,7.1,9.5,7.7),(.55,6.3,7.1,6.3),(1,5.5,5.4,5.0)]"); r("[(0,5.9,5.8,5.4),(.25,5.6,6.5,5.3),(.6,5.3,6.2,5.1),(1,5.7,6.5,5.4)]","[(0,5.5,5.4,5.0),(.25,5.0,6.0,4.8),(.6,4.6,5.2,4.4),(1,4.2,4.6,4.0)]")
r(".42*np.exp(-((z-13)/7)**2)",".0*np.exp(-((z-13)/7)**2)")
# ---- boots to below the knee
r("m.cone(an+vec(0,.6,2.5),an+vec(0,.9,12.5),4.3,4.6,k=2.5);","kn=B('calf_'+q); part(m,an+vec(0,.6,1.0),kn-un(kn-an)*3.5,vec(s*.10,-1,0),[(0,4.6,4.9,4.2),(.18,4.7,5.2,4.5),(.5,5.5,6.7,5.5),(.78,6.2,7.1,6.1),(1,6.7,6.9,6.5)],k=2.0,n=2.1,nf=1.9);")
r("lo,hi,h=(-25,-26,-1),(25,12,16),.22*SC","lo,hi,h=(-25,-26,-1),(25,14,50),.26*SC"); r("-.05*fbm(P,.3,2,3),z-14.5)","-.05*fbm(P,.3,2,3)-.20*np.exp(-((z-15)/6)**2)*np.sin(z*.9+1.5*np.sin(np.arctan2(np.abs(x)-14,-y))+(x>0)),z-(43.2-.30*(y+1)))"); r("G2=np.maximum(G2,-(np.arange(n[2])*h+lo[2])[None,None,:]); out(G,lo,h,8,smooth=4)","G2=np.maximum(G2,-(np.arange(n[2])*h+lo[2])[None,None,:]); out(G,lo,h,8,lambda v:(43.2-.30*(v[:,1]+1))-v[:,2],smooth=4)")
# ---- gold: what sits on the coat is its own part (14)
r("m=Model(); g_=Model(); gun=Model();","m=Model(); g_=Model(); gc=Model(); th=Model(); gun=Model();")
r("""for z in(101,91,81): 
    for s in(1,-1): p,nr=coat_pt(s*(float(AL(z) if s>0 else AR(z))+10.),z); button(p,nr)
for s in(1,-1): p,nr=coat_pt(180-s*21,107.2,.55); button(p,nr,.85)""","""for z in(98,88,78): 
    for s in(1,-1): p,nr=coat_pt(s*(float(AL(z) if s>0 else AR(z))+7.),z); button(p,nr,1.05,gc)
for s in(1,-1): p,nr=coat_pt(180-s*14,107.2,.55); button(p,nr,.85,gc)""")
r("np.linspace(180-26,180+26,15)","np.linspace(180-18,180+18,15)"); r("A_,B_=vec(s*9.6,1.8,166),vec(s*19.4,2.2,166)","A_,B_=vec(s*10.4,1.8,166),vec(s*20.4,2.2,166)"); r("button(P_[1]+vec(0,0,.6),(0,0,1),.7)","button(P_[1]+vec(0,0,.6),(0,0,1),.7,gc)")
r("for z,x_ in((111.4,.5),): p=surf(SM,vec(x_,-40,z),(0,1,0),suit_folds); button(p,(0,-1,0),.75)","""for z in(117.2,112.6,108.4):
    for x_ in(2.3,-2.3): p=surf(SM,vec(x_*(1+.05*(z-108)),-40,z),(0,1,0),suit_folds); button(p,(x_*.03,-1,0),.72)
def buckle(p,nr,up,w=1.9,l=1.35,mm=None):
    mm=mm or g_; mm.X=X_(p,un(up),nr); mm.loft([(-l,.42,-.25,w,0),(l,.42,-.25,w,0)],k=.08,n=6.0); mm.loft([(-l+.42,.7,.12,w-.45,0),(l-.42,.7,.12,w-.45,0)],k=.05,op=SUB,n=6.0); mm.cone((0,-l+.2,.30),(0,l-.1,.34),.15,.13,k=.05); mm.X=None
for s in(1,-1):
    for z,x_ in((127.0,8.72),(139.6,9.42)): p=surf(SM,vec(s*x_,-40,z),(0,1,0),suit_folds); q1=surf(SM,vec(s*x_,-40,z+1),(0,1,0),suit_folds); q2=surf(SM,vec(s*(x_+1),-40,z),(0,1,0),suit_folds); nr=un(np.cross(q2-p,q1-p)); nr=nr*np.sign(-nr[1]); buckle(p-nr*.55,nr,q1-p)
# a chain that holds the coat, from lapel to lapel
CP=[]
for t in np.linspace(-1,1,61): x_=12.4*t; z_=140.6-6.6*(1-t*t)**.9; p=surf(SM,vec(x_,-40,z_),(0,1,0),suit_folds); CP.append(p+vec(0,-.75-1.9*abs(t)**3,0))
CP=np.array(CP); L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(CP,axis=0),axis=1))]; nl=int(L_[-1]/1.42); chain=Model()
for i in range(nl):
    c_=(i+.5)*L_[-1]/nl; p=np.array([np.interp(c_,L_,CP[:,k]) for k in range(3)]); q=np.array([np.interp(min(c_+.3,L_[-1]),L_,CP[:,k]) for k in range(3)]); u=un(q-p) if np.linalg.norm(q-p)>1e-6 else u; o_=un(np.cross(u,vec(0,-1,0))); o2=un(np.cross(u,o_)); w_=un(o_+o2*(.55 if i%2 else -.55)); R=[p+u*math.cos(a_)*.98+w_*math.sin(a_)*.58 for a_ in np.linspace(0,2*math.pi,11)]; [chain.cone(R[k],R[k+1],.17,.17,k=.03) for k in range(10)]
for s in(1,-1): button(CP[0 if s<0 else -1]+vec(0,.1,0),(s*.35,-1,0),1.15)
# two straps round her right thigh
hp,kn=B('thigh_r'),B('calf_r'); u=un(kn-hp); 
for d0 in(17.5,22.6): t_=d0/np.linalg.norm(kn-hp); c_=hp+u*d0+vec(1.0*(1-t_),.4,0); k_=np.interp(t_,[0,.2,.55,1],[8.0,7.7,6.3,5.0]); fr_=np.interp(t_,[0,.2,.55,1],[6.6,7.1,6.3,5.5]); bk=np.interp(t_,[0,.2,.55,1],[10.2,9.5,7.1,5.4]); sd_=part(th,c_,c_+u*2.7,vec(-.10,-1,0),[(0,fr_+.75,bk+.75,k_+.75),(1,fr_+.62,bk+.6,k_+.62)],k=.12,n=2.1,nf=1.85); q=sd_(.5,62); buckle(q-un(q-(c_+u*1.35))*.12,un(q-(c_+u*1.35)),un(np.cross(u,q-c_)),w=1.75,l=1.5)""")
r("lo,hi,h=(-24,-20,80),(20,18,116),.20*max(SC,.55); G,n=field(m,lo,hi,h); out(G,lo,h,10,smooth=2,minv=30);","lo,hi,h=(-24,-20,80),(20,18,116),.20*max(SC,.55); G,n=field(m,lo,hi,h); out(G,lo,h,10,smooth=2,minv=30);")
r("sparse(g_,11); sparse(bars,11,0); sparse(half,1,2)","sparse(g_,11); sparse(gc,14); sparse(bars,14,0); sparse(half,17,2); sparse(chain,11,0); lo,hi,h=(-24,-14,60),(0,16,84),.20*max(SC,.6); G,n=field(th,lo,hi,h); out(G,lo,h,16,smooth=2)")
s=s.replace("# body.py out.npz : the commander's clothes","# body2.py out.npz (made by mk2.py) : the commander's second outfit"); r("ix=band(G,3.4); P=pts(ix,lo,h); d=G[ix]-coat_folds(P)","ix=band(G,5.2); P=pts(ix,lo,h); d=G[ix]-coat_folds(P)"); r("H[(np.abs(G)>=3.4)]=5","H[(np.abs(G)>=5.2)]=5")
# ---- third round: looser trousers with a crease, a cleaner hem, a new buckle
r("[(0,6.6,10.2,8.0),(.2,7.1,9.5,7.7),(.55,6.3,7.1,6.3),(1,5.5,5.4,5.0)]","[(0,6.7,10.3,8.1),(.2,7.6,10.1,8.3),(.55,7.2,8.1,7.2),(1,6.3,6.4,6.0)]"); r("[(0,5.5,5.4,5.0),(.25,5.0,6.0,4.8),(.6,4.6,5.2,4.4),(1,4.2,4.6,4.0)]","[(0,6.3,6.4,6.0),(.22,5.2,6.1,4.9),(.6,4.6,5.2,4.4),(1,4.2,4.6,4.0)]")
i0=s.index("f=.30*np.exp(-((z-50)/9)**2)*np.sin(z*.75"); i1=s.index("G[ix]=np.maximum(G[ix]-f,",i0)
s=s[:i0]+"f=.34*np.exp(-((z-47)/5)**2)*np.sin(z*.62+1.6*np.sin(a+.4)+(x>0)*1.4)+.22*np.exp(-((z-84)/6)**2)*np.sin(np.abs(x)*.5-z*.6)*(y<0)+.30*np.exp(-(a/.07)**2)*ss(43,50,z)*ss(90,80,z)+.16*np.sin(a*3+z*.10+(x>0))*ss(92,80,z)+.04*fbm(P,.10,2,21); "+s[i1:]
r("hem=np.where(y<YC,96.6-3.6*np.exp(-((np.abs(x)-4.8)/3.2)**2),96.4)","ax_=np.abs(x); hem=np.where(y<YC,97.0-4.2*np.clip(1-np.abs(ax_-3.4)/np.where(ax_<3.4,3.4,7.0),0,1),97.0)"); r(".9-.0*z-np.abs(x)-(z-91)*.10",".02+(98.5-z)*.12-np.abs(x)")
r("g_.X=X; g_.loft([(-3.4,.9,-.8,2.9,0),(3.4,.9,-.8,2.9,0)],k=.1,n=6.0); g_.loft([(-2.9,1.35,.62,2.35,.95),(2.9,1.35,.62,2.35,.95)],k=.05,op=SUB,n=6.0);","g_.X=X; BY=bl(.5,90)[1]-.1;")
s=s.replace("(0,fr_+.75,bk+.75,k_+.75),(1,fr_+.62,bk+.6,k_+.62)","(0,fr_+1.35,bk+1.35,k_+1.35),(1,fr_+1.3,bk+1.25,k_+1.3)")
r("sparse(g_,11); sparse(gc,14);","""sparse(g_,11); sparse(gc,14)
lo,hi,h=(-4.4,BY-2,99.6),(4.4,BY+2,107.6),.075*max(SC,.6); ax3=[np.arange(a_,b_,h) for a_,b_ in zip(lo,hi)]; gx,gy,gz=np.meshgrid(*ax3,indexing='ij'); gz=gz-103.6; bx=lambda w,t,y0,y1,rr:(lambda q:np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-rr)(np.stack([np.abs(gx)-w+rr,np.abs(gz)-t+rr,np.abs(gy-(y0+y1)/2)-abs(y1-y0)/2+rr],-1)); out(np.maximum(bx(3.4,2.95,BY-.95,BY+.9,.18),-bx(2.8,2.35,BY-3,BY-.55,.08)).astype(np.float32),lo,h,11,lambda v:v[:,0]*0+9.,smooth=1);""")
open('body2.py','w').write(s)
