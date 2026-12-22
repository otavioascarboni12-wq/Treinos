"""Gera o corpo do app: corpo3d.bin (3D), corpo2d-f.webp / corpo2d-b.webp (2D) e corpo2d.json (contornos, colar em BM no index.html).
Base: malha e formas do MakeHuman, licenca CC0 (github.com/makehumancommunity/makehuman). Musculos: contornos em M, sulcos em S.
Uso: git clone --depth 1 https://github.com/makehumancommunity/makehuman mh; MH=mh python3 tests/corpo3d_malha.py PASTA_DE_SAIDA
Precisa de gcc, numpy, scipy, opencv, pillow e fast-simplification."""
import numpy as np,json,ctypes,sys,os,glob,struct,subprocess,tempfile,cv2,fast_simplification
from types import SimpleNamespace
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
D=os.environ['MH']+'/makehuman/data'
CSRC=r'''#include <math.h>
// v: n*3 (sx,sy,depth maior=perto) t: m*3 a:n*k out:h*w*k z:h*w
void rast(const float*v,const int*t,int m,const float*a,int k,float*o,float*z,int w,int h){
 for(int i=0;i<m;i++){const float*A=v+3*t[3*i],*B=v+3*t[3*i+1],*C=v+3*t[3*i+2];
  float ar=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]);if(fabsf(ar)<1e-9)continue;
  int x0=fmaxf(0,floorf(fminf(A[0],fminf(B[0],C[0])))),x1=fminf(w-1,ceilf(fmaxf(A[0],fmaxf(B[0],C[0]))));
  int y0=fmaxf(0,floorf(fminf(A[1],fminf(B[1],C[1])))),y1=fminf(h-1,ceilf(fmaxf(A[1],fmaxf(B[1],C[1]))));
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float px=x+.5f,py=y+.5f;
   float b=((px-A[0])*(C[1]-A[1])-(py-A[1])*(C[0]-A[0]))/ar,c=((B[0]-A[0])*(py-A[1])-(B[1]-A[1])*(px-A[0]))/ar,q=1-b-c;
   if(b<-1e-5||c<-1e-5||q<-1e-5)continue;float d=q*A[2]+b*B[2]+c*C[2];int j=y*w+x;if(d<=z[j])continue;z[j]=d;
   for(int l=0;l<k;l++)o[j*k+l]=q*a[t[3*i]*k+l]+b*a[t[3*i+1]*k+l]+c*a[t[3*i+2]*k+l];}}}
'''
def target(n):
    d=np.zeros((19158,3))
    for l in open(f'{D}/targets/{n}.target' if '/' in n and not n.startswith('prop') else f'{D}/targets/macrodetails/{n}.target'):
        if l[0]=='#' or not l.strip():continue
        a=l.split();d[int(a[0])]=[float(x) for x in a[1:4]]
    return d
def loadmesh():
    V=[];F=[];g=''
    for l in open(f'{D}/3dobjs/base.obj'):
        a=l.split()
        if not a:continue
        if a[0]=='v':V.append([float(x) for x in a[1:4]])
        elif a[0]=='g':g=a[1]
        elif a[0]=='f' and g in('body','helper-l-eye','helper-r-eye'):F.append([int(x.split('/')[0])-1 for x in a[1:5]])
    return np.array(V),F
def catmull(V,F,W):
    """Catmull-Clark; W: atributos extras por vertice (interpolados junto)"""
    X=np.hstack([V,W]);F=[tuple(f) for f in F];n=len(X)
    fp=np.array([X[list(f)].mean(0) for f in F]);E={}
    for i,f in enumerate(F):
        for a,b in zip(f,f[1:]+f[:1]):E.setdefault((min(a,b),max(a,b)),[]).append(i)
    ek=list(E);ei={e:i for i,e in enumerate(ek)};ea=np.array(ek);mid=(X[ea[:,0]]+X[ea[:,1]])/2
    ep=mid.copy();bnd=np.zeros(len(ek),bool)
    for i,e in enumerate(ek):
        q=E[e]
        if len(q)==2:ep[i]=(X[e[0]]+X[e[1]]+fp[q[0]]+fp[q[1]])/4
        else:bnd[i]=True
    val=np.zeros(n);S=np.zeros_like(X);np.add.at(S,ea[:,0],mid);np.add.at(S,ea[:,1],mid);np.add.at(val,ea[:,0],1);np.add.at(val,ea[:,1],1)
    fv=np.zeros(n);Q=np.zeros_like(X)
    for i,f in enumerate(F):
        for a in f:Q[a]+=fp[i];fv[a]+=1
    nv=X.copy();k=val>0;v=val[k,None];nv[k]=(Q[k]/fv[k,None]+2*S[k]/v+(v-3)*X[k])/v
    bs=np.zeros_like(X);bc=np.zeros(n)
    for i in np.where(bnd)[0]:
        for a in ek[i]:bs[a]+=mid[i];bc[a]+=1
    b=bc>0;nv[b]=X[b]*.5+bs[b]/bc[b,None]*.5
    G=[]
    ne=len(ek)
    for i,f in enumerate(F):
        m=len(f)
        for j in range(m):
            a,b_,p=f[j],f[(j+1)%m],f[j-1]
            G.append((a,n+ei[(min(a,b_),max(a,b_))],n+ne+i,n+ei[(min(a,p),max(a,p))]))
    R=np.vstack([nv,ep,fp]);return R[:,:3],G,R[:,3:]
def tri(F):F=np.array(F);return np.vstack([F[:,[0,1,2]],F[:,[0,2,3]]]).astype(np.int32)
def normals(V,T):
    n=np.zeros_like(V);c=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for i in range(3):np.add.at(n,T[:,i],c)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
_t=tempfile.mkdtemp();open(_t+'/r.c','w').write(CSRC);subprocess.run(['gcc','-O3','-shared','-fPIC',_t+'/r.c','-o',_t+'/r.so','-lm'],check=True);L=ctypes.CDLL(_t+'/r.so')
def rast(P,T,A,w,h):
    P=np.ascontiguousarray(P,np.float32);T=np.ascontiguousarray(T,np.int32);A=np.ascontiguousarray(A,np.float32);k=A.shape[1];o=np.zeros((h,w,k),np.float32);z=np.full((h,w),-1e9,np.float32);p=lambda x:x.ctypes.data_as(ctypes.c_void_p)
    L.rast(p(P),p(T),len(T),p(A),k,p(o),p(z),w,h);return o,z>-1e8
def rot(a,ax):
    c,s=np.cos(a),np.sin(a);return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
def body(mix,drop=26,elbow=26,leg=5,sub=1):
    V,F=loadmesh()
    for n,k in mix.items():V=V+target(n)*k
    rig=json.load(open(f'{D}/rigs/default.mhskel'));wt=json.load(open(f'{D}/rigs/default_weights.mhw'))['weights']
    J=lambda n:V[rig['joints'][n]].mean(0)
    par={b:r['parent'] for b,r in rig['bones'].items()}
    def under(b,r):
        while b:
            if b==r:return True
            b=par[b]
        return False
    N=len(V);seg={}
    def sw(f):
        s=np.zeros(N)
        for b,l in wt.items():
            if f(b):
                for i,x in l:s[int(i)]+=x
        return s
    out=V.copy()
    # estica o cotovelo (dobra em torno do eixo x) antes de baixar o braco
    for s in 'LR':
        w=sw(lambda b:under(b,'lowerarm01.'+s))[:,None];c=J(f'lowerarm01.{s}____head');u=J(f'lowerarm01.{s}____head')-J(f'upperarm01.{s}____head');u/=np.linalg.norm(u);d=J(f'wrist.{s}____head')-c;d/=np.linalg.norm(d)
        ax=np.cross(d,u);sn=np.linalg.norm(ax);ax/=sn;an=np.arctan2(sn,d@u)*elbow/40;K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);M=np.eye(3)+np.sin(an)*K+(1-np.cos(an))*K@K
        out=out*(1-w)+((out-c)@M.T+c)*w
    for s,sg in(('L',1),('R',-1)):
        w=sw(lambda b:under(b,'upperleg01.'+s))[:,None];c=J(f'upperleg01.{s}____head');M=rot(-np.radians(leg)*sg,'z');out=out*(1-w)+((out-c)@M.T+c)*w
        w=sw(lambda b:under(b,'foot.'+s))[:,None];q=rig['joints'][f'foot.{s}____head'];c=out[q].mean(0);M=rot(np.radians(leg)*sg,'z');out=out*(1-w)+((out-c)@M.T+c)*w
    arm=[sw(lambda b,s=s:under(b,'upperarm01.'+s)) for s in 'LR']
    for s,w,sg in(('L',arm[0],1),('R',arm[1],-1)):
        c=J(f'upperarm01.{s}____head');M=rot(-np.radians(drop)*sg,'z');w=w[:,None]
        out=out*(1-w)+((out-c)@M.T+c)*w
    ex=np.stack([arm[0]+arm[1],sw(lambda b:any(under(b,'wrist.'+s) for s in 'LR')),sw(lambda b:any(under(b,'upperleg01.'+s) for s in 'LR')),sw(lambda b:any(under(b,'foot.'+s) for s in 'LR')),sw(lambda b:under(b,'neck01'))],1)
    jt={}
    for n in('upperarm01.L','lowerarm01.L','wrist.L','upperleg01.L','lowerleg01.L','foot.L','neck01','head','spine01','root'):
        q=rig['joints'][n+'____head'];jt[n]=out[q].mean(0)
    u=np.unique(np.concatenate([np.array(f) for f in F]));mp=np.full(N,-1);mp[u]=np.arange(len(u));F=[tuple(mp[list(f)]) for f in F];W=ex[u];X=out[u]
    for _ in range(sub):X,F,W=catmull(X,F,W)
    # app: x lado, y frente, z cima, 0..180
    lo,hi=X[:,1].min(),X[:,1].max();s=180/(hi-lo);f=lambda p:np.stack([p[...,0]*s,p[...,2]*s,(p[...,1]-lo)*s],-1)
    F=[f_[::-1] for f_ in F]
    return f(X),F,W,{k:f(v) for k,v in jt.items()}
def view(V,T,A,yaw,w=500,h=1000,sc=5.2,cz=90,cx=0):
    c,s=np.cos(yaw),np.sin(yaw);x=V[:,0]*c-V[:,1]*s;y=V[:,0]*s+V[:,1]*c
    return rast(np.stack([w/2-(x-cx)*sc,h/2-(V[:,2]-cz)*sc,y],1),T,A,w,h)
def shade(n,yaw,alb=1):
    c,s=np.cos(yaw),np.sin(yaw);k=np.stack([-(n[...,0]*c-n[...,1]*s),n[...,2],n[...,0]*s+n[...,1]*c],-1);k/=np.linalg.norm(k,axis=-1,keepdims=True)+1e-9
    l=np.array([-.5,.65,.5]);l/=np.linalg.norm(l);return np.clip(.35+.65*np.maximum(k@l,0)+.1*np.maximum(k@np.array([.9,0,.3]),0),0,1)
eth={'caucasian-male-young':.5,'african-male-young':.3,'asian-male-young':.2}
B={'universal-male-young-maxmuscle-averageweight':1,'proportions/male-young-maxmuscle-averageweight-idealproportions':.7,**eth}
al={k:1 for k in glob.glob(D+'/targets/armslegs/*muscle-incr.target')}
al={k[len(D)+9:-7]:1 for k in al}
X2={**B,**al,'torso/torso-muscle-dorsi-incr':.8,'torso/torso-muscle-pectoral-incr':.7,'torso/torso-vshape-incr':.5,'stomach/stomach-tone-incr':1}
def mk():
    mix={k:(.6 if 'incr' in k else v) for k,v in X2.items()};mix['torso/torso-muscle-dorsi-incr']=.35;mix['torso/torso-vshape-incr']=.2
    V,F,W,J=body(mix);V[:,1]-=4;J={k:v-np.array([0,4,0]) for k,v in J.items()}
    F=np.array(F);k=(V[F][:,:,0]>=-1e-3).all(1);F=F[k];u,i=np.unique(F,return_inverse=True);V=V[u];W=W[u];F=i.reshape(-1,4);V[np.abs(V[:,0])<1e-3,0]=0
    T=tri(F);n=normals(V,T);z=V[:,0]==0;n[z,0]=0;n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    return V,F,T,n,W,J
def smooth(T,X,it):
    N=len(X);e=np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);e=np.vstack([e,e[:,::-1]]);A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(N,N)).tocsr();A.data[:]=1;d=np.asarray(A.sum(1));
    for _ in range(it):X=.5*X+.5*(A@X)/d
    return X
def charts(V,W,J):
    """(u graus, v) por vertice em cada mapa"""
    tor=np.stack([np.degrees(np.arctan2(V[:,0],V[:,1]+1)),V[:,2]],1)
    def limb(ps):
        ps=np.array(ps);best=np.full(len(V),1e9);out=np.zeros((len(V),2));L=0
        for i in range(len(ps)-1):
            a,b=ps[i],ps[i+1];d=b-a;l=np.linalg.norm(d);d/=l;q=V-a;t=q@d;tc=np.clip(t,-1e9 if i==0 else 0,1e9 if i==len(ps)-2 else l);r=q-tc[:,None]*d;D=np.linalg.norm(r,axis=1)
            f=np.array([0,1,0])-d[1]*d;f/=np.linalg.norm(f);s=np.cross(d,f);s*=np.sign(s[0]);k=D<best;best[k]=D[k];out[k]=np.stack([np.degrees(np.arctan2(r@s,r@f))%360,L+tc],1)[k];L+=l
        return out
    return tor,limb([J['upperarm01.L'],J['lowerarm01.L'],J['wrist.L']]),limb([J['upperleg01.L'],J['lowerleg01.L'],J['foot.L']])
# mapa -> musculo -> contorno (graus em volta do eixo, altura/distancia em cm)
TOR,ARM,LEG=0,1,2
M=[
('peito',TOR,[(-3,147.5),(20,149),(42,149),(56,148),(68,146),(74,141),(66,136.5),(52,131.5),(36,128.8),(20,128.5),(8,130),(-3,132)]),
('abdomen',TOR,[(-5,129),(8,128),(22,126.5),(31,122),(32,112),(29,102),(20,93),(8,88),(-5,88)]),
('obliquos',TOR,[(36,125),(52,128),(70,129),(84,126),(95,120),(110,112),(118,107),(100,104.5),(75,102),(50,98.5),(33,95),(33,103),(35,112),(35,121)]),
('dorsais',TOR,[(177,115),(173,119),(168,125),(162,131),(150,133),(132,135.5),(116,139),(104,137),(94,131),(92,124),(102,119),(118,112),(135,108),(150,107),(158,110),(168,113)]),
('trapezio',TOR,[(184,161),(166,160),(150,157),(125,154.5),(100,154),(72,152.8),(74,151),(90,150),(108,149.5),(124,148),(140,144),(152,138),(162,131),(170,125),(176,121),(184,120)]),
('lombar',TOR,[(184,119),(179,118),(175,113.5),(167,111),(158,108.5),(152,106),(156,104),(172,102),(184,101)]),
('gluteos',TOR,[(184,101),(172,101),(158,103.5),(142,102),(130,97),(121,90),(126,85),(140,83),(156,83.5),(170,85),(184,87)]),
('abdutores',TOR,[(140,103.5),(118,105.5),(98,104),(84,100.5),(78,95),(86,90),(104,86),(118,87),(127,96)]),
('deltoide_ant',ARM,[(-80,-16),(42,-16),(48,2),(72,14.5),(45,11.5),(15,9),(-15,7.5),(-45,7),(-75,4)]),
('deltoide_lat',ARM,[(43,-16),(130,-16),(122,2),(90,16),(76,15.5),(49,2)]),
('deltoide_post',ARM,[(131,-16),(235,-16),(228,0),(205,4.5),(165,8),(128,11.5),(92,15.5),(123,2)]),
('biceps',ARM,[(-15,7.5),(15,9),(45,11.5),(68,15),(62,20),(40,25),(10,26.5),(-30,26),(-60,23.5),(-82,17),(-84,10),(-60,7),(-45,7)]),
('triceps',ARM,[(94,15.5),(125,12),(165,8.5),(205,5),(235,7),(262,10),(266,16),(250,21),(222,24),(180,25.5),(140,23.5),(110,20.5)]),
('antebraco',ARM,[(-45,28.5),(0,29.5),(38,27),(55,21.5),(76,18.5),(98,20.5),(118,26),(150,28),(185,30),(215,28),(250,27),(290,27.5),(315,28.5),(315,47),(-45,47)]),
('quadriceps',LEG,[(5,0),(35,1),(62,4),(86,10),(100,20),(101,32),(84,38.5),(50,39),(25,36.5),(0,36),(-22,38),(-45,42),(-64,40),(-70,33),(-62,26),(-42,17),(-22,8)]),
('adutores',LEG,[(-24,5.5),(-44,16),(-64,25),(-80,30),(-92,26),(-104,16),(-112,8),(-90,4),(-55,2)]),
('posteriores',LEG,[(112,13),(140,11),(170,10),(205,9),(235,9),(256,19),(270,30),(272,38),(258,45),(236,47),(218,43),(198,39),(178,38),(158,41),(142,46),(122,46),(112,36),(109,25)]),
('panturrilhas',LEG,[(128,48.5),(160,44.5),(200,44),(236,48.5),(262,52),(280,60),(272,68),(248,74),(222,80),(195,86),(172,86),(150,79),(124,71),(100,65),(94,57),(108,50)]),
]
# sulcos dentro do musculo: (mapa, pontos, forca 0..1, largura cm)
S=[(TOR,[(0,131),(0,150)],.7,.7),(TOR,[(0,88),(0,128)],.8,.55),(TOR,[(0,111.5),(30,112)],.8,.5),(TOR,[(0,118),(31,118.5)],.8,.5),(TOR,[(0,123.7),(29,124.5)],.7,.5),(TOR,[(4,140),(30,141.5),(56,143)],.12,.8),(TOR,[(180,100),(180,166)],.5,.8),
(TOR,[(60,128),(66,122),(62,115)],.35,.6),(TOR,[(74,127.5),(79,121),(74,113)],.3,.6),
(ARM,[(175,6),(182,14),(180,23)],.4,.5),(ARM,[(110,24),(128,33),(140,44)],.4,.4),(ARM,[(55,24),(35,33),(25,44)],.4,.4),(ARM,[(230,28),(225,38),(215,46)],.35,.4),(ARM,[(300,28),(320,38),(340,46)],.3,.4),
(LEG,[(30,3),(34,18),(36,30),(34,37)],.4,.6),(LEG,[(0,8),(-12,20),(-18,30),(-20,37)],.4,.6),(LEG,[(186,16),(186,28),(188,40)],.55,.6),(LEG,[(182,45),(182,55),(178,66)],.65,.55),(LEG,[(100,63),(130,69),(155,69),(178,66),(205,71),(245,71),(270,66)],.45,.5),
(LEG,[(22,48),(30,60),(28,75),(10,86)],.4,.5),(LEG,[(70,48),(76,60),(80,74)],.4,.5)]
K={TOR:.25,ARM:.088,LEG:.135}
def segd(P,A,B):
    d=B-A;t=np.clip(((P-A)@d)/(d@d),0,1);return np.linalg.norm(P-A-t[:,None]*d,axis=1)
def cat(ps,n=5,closed=True):
    p=np.array(ps,float);N=len(p);o=[]
    for i in range(N if closed else N-1):
        g=(lambda j:p[j%N]) if closed else (lambda j:p[min(max(j,0),N-1)]);a,b,c,d=g(i-1),g(i),g(i+1),g(i+2)
        for t in np.linspace(0,1,n,endpoint=False):o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    if not closed:o.append(p[-1])
    return np.array(o)
def sdf(uv,ps,k):
    p=cat(ps)*[k,1];best=np.full(len(uv),-99.)
    for off in(0,-360,360):
        P=(uv+[off,0])*[k,1];lo,hi=p.min(0)-4,p.max(0)+4;q=np.where(((P>lo)&(P<hi)).all(1))[0]
        if not len(q):continue
        Q=P[q];d=np.full(len(q),1e9);ins=np.zeros(len(q),bool)
        for i in range(len(p)):
            a,b=p[i],p[(i+1)%len(p)];d=np.minimum(d,segd(Q,a,b));c=(a[1]>Q[:,1])!=(b[1]>Q[:,1]);ins^=c&(Q[:,0]<(b[0]-a[0])*(Q[:,1]-a[1])/((b[1]-a[1]) or 1e-9)+a[0])
        best[q]=np.maximum(best[q],np.where(ins,d,-d))
    return best
def line(uv,ps,k):
    p=cat(ps,6,False)*[k,1];o=np.full(len(uv),1e9)
    for off in(0,-360,360):
        P=(uv+[off,0])*[k,1]
        for i in range(len(p)-1):o=np.minimum(o,segd(P,p[i],p[i+1]))
    return o
mus=SimpleNamespace(M=M,S=S,K=K,sdf=sdf,line=line)
NM=['','peito','deltoide_ant','deltoide_lat','deltoide_post','biceps','triceps','antebraco','abdomen','obliquos','dorsais','trapezio','lombar','gluteos','abdutores','quadriceps','posteriores','adutores','panturrilhas']
def fine():
    V,F,T,n,W,J=mk();V,F,W=catmull(V,F,W);V[np.abs(V[:,0])<1e-3,0]=0;F=np.array(F);T=tri(F);n=normals(V,T);z=V[:,0]==0;n[z,0]=0;n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;return V,T,n,W,J
def label(V,W,J):
    C=charts(V,W,J);arm=W[:,0];z=V[:,2]
    ok=[(arm<.75)&(z>80)&(V[:,0]<33),(V[:,0]>11)&(z<156)&((arm>.12)|(z>128))&(W[:,1]<.7),(z<101)&(arm<.1)]
    D=np.stack([np.where(ok[c],mus.sdf(C[c],p,mus.K[c]),-99) for m,c,p in mus.M],1)
    ix=[m for m,_,_ in mus.M]
    # o deltoide termina na clavicula/axila: plano inclinado na frente e atras
    f=np.clip((V[:,1]-J['upperarm01.L'][1])/6,-1,1);x0=np.where(f>0,13.5,15.)+(150-z)*np.where(f>0,.42,.5)
    for a in('deltoide_ant','deltoide_lat','deltoide_post'):i=ix.index(a);D[:,i]=np.minimum(D[:,i],(V[:,0]-x0)*.9)
    # quem fica por cima nas emendas entre mapas
    def cut(a,bs):
        for b in bs:D[:,ix.index(b)]=np.minimum(D[:,ix.index(b)],-D[:,ix.index(a)])
    for a in('deltoide_ant','deltoide_lat','deltoide_post'):cut(a,['peito','trapezio','dorsais','obliquos'])
    cut('gluteos',['posteriores','adutores','quadriceps','abdutores']);cut('abdutores',['quadriceps','posteriores']);D[:,[ix.index(a) for a in('biceps','triceps','antebraco')]]-=(np.clip((.45-arm)*30,0,30))[:,None];cut('triceps',['dorsais']);cut('peito',['biceps','triceps'])
    return D,C,ok,ix
def relief(D,C,ok):
    d=D.max(1);e=np.exp(-(np.abs(d)/.55)**2);s2=np.sort(D,1)[:,-2:]
    gr=e*.95;bul=np.where(d>0,1-np.exp(-np.clip(d,0,9)/1.6),0)
    for c,p,f,w in mus.S:
        l=np.where(ok[c],mus.line(C[c],p,mus.K[c]),99);gr=np.maximum(gr,f*np.exp(-(l/w)**2));bul=bul-.45*f*np.exp(-(l/(w*2))**2)
    return gr,bul
def ao(V,T,n,nd=90):
    A=np.vstack([V,V*[-1,1,1]]);TT=np.vstack([T,T[:,::-1]+len(V)]);i=np.arange(nd)+.5;ph=np.arccos(1-2*i/nd);th=np.pi*(1+5**.5)*i;R=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1);o=np.zeros(len(V));w=np.zeros(len(V))
    for r in R:
        a=np.cross(r,[0,0,1] if abs(r[2])<.9 else [1,0,0]);a/=np.linalg.norm(a);b=np.cross(r,a);sc=2.6;P=np.stack([(A@a)*sc+300,((A-[0,0,90])@b)*sc+300,(A-[0,0,90])@r],1)
        z,m=rast(P,TT,P[:,2:3],600,600);z=z[...,0];z=np.where(m,z,-1e9);q=P[:len(V)];x=np.clip(q[:,0].astype(int),0,599);y=np.clip(q[:,1].astype(int),0,599);c=np.maximum(n@r,0);o+=c*(z[y,x]<q[:,2]+1.1);w+=c
    return o/w
def build():
    V,T,n,W,J=fine();mid=V[:,0]==0;D,C,ok,ix=label(V,W,J);m=np.exp(-((C[0][:,0]-40)/9)**2-((V[:,2]-131.5)/3.2)**2)*(V[:,1]>0)*(W[:,0]<.3);S0=smooth(T,V,60);V=V+(S0-V)*np.clip(m*1.6,0,1)[:,None];D=smooth(T,np.maximum(D,-6),2);gr,bul=relief(D,C,ok);t=np.where(W[:,0]>.45,np.clip((46.5-C[1][:,1])/9,0,1),1);bul=bul*t;gr=gr*np.where(W[:,0]>.45,.25+.75*t,1);gr=smooth(T,gr[:,None],1)[:,0];bul=smooth(T,bul[:,None],2)[:,0]
    hd=np.clip(1-W[:,4]*1.0,0,1)
    n0=smooth(T,n,4);V2=V+n0*((bul*.75-gr*.42)*1.0)[:,None];V2[mid,0]=0
    V2=.5*V2+.5*smooth(T,V2,1);V2[mid,0]=0
    n2=normals(V2,T);n2[mid,0]=0;n2/=np.linalg.norm(n2,axis=1,keepdims=True)+1e-9
    a=ao(V2,T,n2);a=smooth(T,a[:,None],2)[:,0]
    return V2,T,n2,W,D,ix,gr,a
def pal(D,ix,cols,base):
    d=D.max(1);k=D.argmax(1);c=np.array([cols.get(m,base) for m in ix],float)[k];w=np.clip(.5+d/.7,0,1)[:,None];return np.array(base,float)*(1-w)+c*w
def sheet(V,T,n,D,ix,gr,a,cols,fn,yaws=(0,1.57,3.1416),sc=5.4,h=1000,w=460,zc=90):
    A=np.vstack([V,V*[-1,1,1]]);TT=np.vstack([T,T[:,::-1]+len(V)]);N=np.vstack([n,n*[-1,1,1]]);c=pal(D,ix,cols,(214,217,220));at=np.hstack([N,np.vstack([c,c]),np.concatenate([gr,gr])[:,None],np.concatenate([a,a])[:,None]]);R=[]
    for y in yaws:
        o,m=view(A,TT,at,y,w=w,h=h,sc=sc,cz=zc);im=o[...,3:6]*(shade(o[...,:3],y)*(1-.38*o[...,6])*(.35+.65*o[...,7]))[...,None];R.append(np.where(m[...,None],im,246))
    cv2.imwrite(fn,np.clip(np.hstack(R),0,255).astype('u1'))
def two(out,V,T,n,D,ix,gr,a,X0=43,Z=182,sc=8):
    """2D: imagem sombreada (frente/costas) + contorno de cada musculo em SVG (viewBox 0 0 86 184)"""
    from PIL import Image
    import json
    A=np.vstack([V,V*[-1,1,1]]);TT=np.vstack([T,T[:,::-1]+len(V)]);N=np.vstack([n,n*[-1,1,1]]);js={}
    at=np.hstack([N,np.concatenate([gr,gr])[:,None],np.concatenate([a,a])[:,None],np.vstack([D,D])])
    for k,y in(('f',0),('b',np.pi)):
        w,h=2*X0*sc,184*sc;o,m=view(A,TT,at,y,w=w,h=h,sc=sc,cz=Z-92)
        l=shade(o[...,:3],y)*(1-.42*o[...,3])*(.3+.7*o[...,4]);l=np.clip(l*1.2,0,1)[...,None]*np.array([236,233,230.]);im=np.dstack([l,m*255.]).astype('u1')
        # preenche fora da silhueta com a cor da borda, para nao sobrar halo ao reduzir
        q=cv2.inpaint(im[...,:3].copy(),((~m)&(cv2.dilate(m.astype('u1'),np.ones((9,9)))>0)).astype('u1'),3,cv2.INPAINT_TELEA);im[...,:3]=q
        Image.fromarray(im,'RGBA').resize((w//2,h//2),Image.LANCZOS).save(f'{out}/corpo2d-{k}.webp',quality=80,alpha_quality=90,method=6)
        d=o[...,5:];dm=np.where(m,d.max(2),-9);am=d.argmax(2);L=[]
        for i,nm in enumerate(ix):
            mk=((am==i)&(dm>.05)).astype('u1')
            pass
            mk=cv2.morphologyEx(mk,cv2.MORPH_CLOSE,np.ones((9,9)));mk=(cv2.GaussianBlur(mk*255,(0,0),4)>127)&(cv2.erode(m.astype('u1'),np.ones((5,5)))>0);ps=[]
            for c in cv2.findContours(mk.astype('u1'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]:
                if cv2.contourArea(c)<sc*sc*(4 if nm!='abdutores' else 3):continue
                c=cv2.approxPolyDP(c,1.5,True)[:,0]/sc
                P=[f'{x:.1f} {y:.1f}'.replace('.0','') for x,y in c];ps.append('M'+'L'.join(P)+'Z')
            if ps:L.append([nm,''.join(ps)])
        js[k]=L;print(k,os.path.getsize(f'{out}/corpo2d-{k}.webp')//1024,'KB',[x[0] for x in L],sum(len(x[1]) for x in L))
    json.dump(js,open(f'{out}/corpo2d.json','w'),separators=(',',':'))
def lean(V,T,n,D,gr,a,nv):
    vis=a>.004;T=T[vis[T].any(1)];u,i=np.unique(T,return_inverse=True);T=i.reshape(-1,3);V0=V[u]
    v,f=fast_simplification.simplify(V0.astype(np.float32),T.astype(np.int32),target_reduction=1-nv*2/len(T));f=np.asarray(f);v=np.asarray(v,float)
    f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];u2,i=np.unique(f,return_inverse=True);v=v[u2];f=i.reshape(-1,3)
    e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);e,c=np.unique(e,axis=0,return_counts=True);b=np.zeros(len(v),bool);b[e[c==1].ravel()]=1;b&=v[:,0]<.35;v[b,0]=0
    dd,j=cKDTree(V0).query(v,k=3);w=1/(dd+1e-3);w/=w.sum(1,keepdims=True);g=lambda A:(A[u][j]*w.reshape(w.shape+(1,)*(A.ndim-1))).sum(1)
    N=g(n);N[b,0]=0;N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    return v,f.astype(np.int32),N,g(D),g(gr),g(a)
def export(fn,V,T,n,D,ix,gr,a):
    d=D.max(1);lab=np.array([NM.index(m) for m in ix],np.uint8)[D.argmax(1)];wt=np.clip(.5+d/.7,0,1);lab[wt==0]=0;N=len(V);assert N<65536;q=lambda x:(np.clip(x,0,1)*255).astype('u1').tobytes()
    with open(fn,'wb') as o:
        o.write(struct.pack('<4sHHI',b'TRE1',N,len(NM),len(T)));o.write(np.round(V*100).astype('<i2').tobytes());o.write(np.round(n*127).astype('i1').tobytes());o.write(lab.tobytes());o.write(q(1-gr));o.write(q(a));o.write(q(wt));b=o.tell();o.write(b'\0'*(b%2));o.write(T.astype('<u2').tobytes())
    print(fn,N,len(T),os.path.getsize(fn)//1024,'KB')
if __name__=='__main__':
    out=sys.argv[1];V,T,n,W,D_,ix,gr,a=build();two(out,V,T,n,D_,ix,gr,a);V,T,n,D_,gr,a=lean(V,T,n,D_,gr,a,26000);export(out+'/corpo3d.bin',V,T,n,D_,ix,gr,a)
