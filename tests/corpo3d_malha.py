import numpy as np, struct, sys
from skimage.measure import marching_cubes
H=0.5
xs=np.arange(-3,44,H);ys=np.arange(-18,21,H);zs=np.arange(-3,184,H)
X,Y,Z=np.meshgrid(xs,ys,zs,indexing='ij');P=np.stack([X,Y,Z],-1).astype(np.float32)
def ell(P,c,ax,r):
    q=(P-np.array(c,np.float32))@np.array(ax,np.float32).T;r=np.array(r,np.float32)
    k0=np.linalg.norm(q/r,axis=-1);k1=np.linalg.norm(q/r**2,axis=-1)+1e-6;return k0*(k0-1)/k1
def mus(P,p1,p2,w,d,n):
    p1=np.array(p1,float);p2=np.array(p2,float);u=p2-p1;L=np.linalg.norm(u);u/=L;n=np.array(n,float);n-=u*(n@u);n/=np.linalg.norm(n);v=np.cross(n,u)
    return ell(P,(p1+p2)/2-n*.55,[v,n,u],(w*1.06,d,L/2+2))
def cone(P,a,b,r1,r2):
    a=np.array(a,np.float32);b=np.array(b,np.float32);ab=b-a;t=np.clip(((P-a)@ab)/(ab@ab),0,1);return np.linalg.norm(P-a-t[...,None]*ab,axis=-1)-(r1+(r2-r1)*t)
def smin(a,b,k):
    h=np.clip(k-np.abs(a-b),0,None)/k;return np.minimum(a,b)-h*h*k/4
I=np.eye(3)
HEAD=[('e',(0,.2,171),(7.1,8.8,9.2)),('e',(0,2.6,164.5),(5.6,6.4,7.2)),('e',(0,8.2,166.5),(1.1,1.6,2.4)),('e',(7.2,-.6,168),(.9,1.9,3)),('c',(0,-1.4,163),(0,-1.8,146),5.1,6)]
BASE=[('e',(0,-.5,133),(16.5,9.8,18)),('e',(0,0,110),(13.4,8.2,17)),('e',(0,-.8,94),(15.6,9.2,11.5)),
 ('c',(19.5,-.3,144),(27.3,-.2,119),4.4,3.4),('c',(27.3,-.2,119),(34.2,1.6,94),3.7,2.5),('e',(36,2.6,84.5),(2.3,4.1,8.6)),('c',(34.4,5,90),(35.2,7.8,82),1.5,1.2),
 ('c',(8.8,0,90),(9.6,.4,51),7.6,5.0),('c',(9.6,.4,51),(9.8,-1.4,9),4.7,3.1),('e',(9.6,4.2,51),(3.4,2.6,4)),('e',(10.3,4.2,3.2),(4.2,11.5,3.9)),('e',(9.8,-3.5,4),(3.4,4,4.5))]
M=[('peito',(3,9,138),(17,6,141.5),4.2,3,(.2,1,.25)),('peito',(2.2,9.8,132.5),(17.5,6.2,138.5),4.8,3.4,(.15,1,0)),('peito',(3,9.6,127.5),(16,6.4,134),4.4,3.2,(.2,1,-.2)),
 ('abdomen',(3.5,8.6,122.5),(3.5,8.6,117.5),3.4,2.6,(.1,1,0)),('abdomen',(3.5,8.5,115),(3.5,8.4,110),3.4,2.6,(.1,1,0)),('abdomen',(3.5,8.4,107.5),(3.4,8.3,102.5),3.3,2.5,(.1,1,0)),('abdomen',(3.2,7.9,99.5),(2.7,7.4,93),3.3,2.2,(.1,1,-.1)),
 ('obliquos',(11.4,5.4,118),(12.2,4,97),3.9,2.8,(.75,.7,0)),('obliquos',(14.6,4.2,127),(13,5.4,117),2.6,2.2,(.85,.5,0)),
 ('trapezio',(4.2,-3,155.5),(17,-1.8,147),3.4,2.6,(.25,-.35,1)),('trapezio',(3,-6.2,152),(2.4,-9.2,120),3.6,2.5,(.1,-1,0)),('trapezio',(3.4,-7.8,141),(15.5,-5.4,146.5),5.2,2.7,(.1,-1,.1)),
 ('deltoide_ant',(17,4.6,147),(23.7,3.5,131.5),3.5,3.3,(.35,1,0)),('deltoide_lat',(21.2,-.2,148.5),(26.6,0,131),3.7,3.3,(1,0,.3)),('deltoide_post',(17,-5.3,147),(24,-3.5,132),3.6,3.3,(.4,-1,0)),
 ('dorsais',(6,-8.6,107),(17,-3.2,132),6,3.2,(.45,-1,0)),('dorsais',(8.5,-7.8,131),(18,-4.6,135.5),4.6,3,(.25,-1,0)),
 ('lombar',(3.1,-7.6,96),(3,-8.6,119),2.7,2.6,(.05,-1,0)),
 ('biceps',(22.6,3.4,137),(27.7,3.6,120),3.1,3.2,(.2,1,0)),('triceps',(22.4,-3.6,139),(28.4,-3.1,120),3.6,3.4,(.35,-1,0)),
 ('antebraco',(26.6,1.8,119),(33,2.6,98),3.1,2.9,(-.2,1,0)),('antebraco',(29.4,-1,120),(34.4,.4,98),3,2.7,(.7,-.8,0)),
 ('gluteos',(4.5,-6.5,97),(11,-6.2,82.5),7.2,5.6,(.12,-1,0)),('abdutores',(13.2,-2,103),(15.4,-.8,88),4.4,2.8,(1,-.3,0)),
 ('quadriceps',(9.9,5.9,90),(9.6,6,56),3.9,3.9,(0,1,0)),('quadriceps',(14.9,2.3,87),(13,3.9,55),3.9,3.8,(1,.6,0)),('quadriceps',(5.9,4.6,70),(6,5.2,52.5),3.1,3.3,(-.5,1,0)),
 ('adutores',(3.6,2.2,84),(5.2,.6,60),3.3,5.2,(-.3,1,0)),
 ('posteriores',(12,-4.9,83),(12.6,-4.3,50),3.6,4.1,(.4,-1,0)),('posteriores',(5.8,-5.1,82),(6.6,-4.3,50),3.6,4.1,(-.3,-1,0)),
 ('panturrilhas',(6.7,-4.2,49),(8.4,-3.8,26),3.4,4.2,(-.35,-1,0)),('panturrilhas',(12.7,-3.7,49),(11.5,-3.6,29),3.2,4,(.4,-1,0)),('_tib',(11.2,2,47),(10,1.4,16),2.6,2.7,(.4,1,0))]
NM=['','peito','deltoide_ant','deltoide_lat','deltoide_post','biceps','triceps','antebraco','abdomen','obliquos','dorsais','trapezio','lombar','gluteos','abdutores','quadriceps','posteriores','adutores','panturrilhas']
def base(P):
    d=None;h=None
    for b in HEAD:
        e=ell(P,b[1],I,b[2]) if b[0]=='e' else cone(P,*b[1:]);h=e if h is None else smin(h,e,1.6)
    for b in BASE:
        e=ell(P,b[1],I,b[2]) if b[0]=='e' else cone(P,*b[1:]);d=e if d is None else smin(d,e,3.5)
    # fim dos dedos/virilha: lado espelhado para fechar o meio
    return smin(d,h,2.6)-.35
KG={'peito':4.5,'trapezio':5,'dorsais':5,'obliquos':2.5,'gluteos':2,'antebraco':1.2,'quadriceps':1.3,'posteriores':1.1,'panturrilhas':1.1,'abdomen':.8}
def field(P):
    gs={}
    for m in M:
        e=mus(P,*m[1:]);gs[m[0]]=smin(gs[m[0]],e,KG.get(m[0],2)) if m[0] in gs else e
    L=list(gs);ms=[gs[k] for k in L];m=ms[0]
    for e in ms[1:]: m=smin(m,e,.9)
    return smin(base(P),m,2.6),ms,L
Q=P.copy();Q[...,0]=np.abs(Q[...,0])
F,_,_=field(Q)
leg=(Z<84)&(X<0.6);F=np.where(leg,np.maximum(F,0.3),F)
v,f,n,_=marching_cubes(F,0,spacing=(H,H,H));v+=[xs[0],ys[0],zs[0]]
import fast_simplification
# recorta em x>=0
keep=(v[f][:,:,0]>=-1e-3).all(1);f=f[keep]
u,inv=np.unique(f,return_inverse=True);v=v[u];f=inv.reshape(-1,3)
R=float(sys.argv[1]) if len(sys.argv)>1 else .4
v,f=fast_simplification.simplify(v.astype(np.float32),f.astype(np.int32),target_reduction=R)
v=np.asarray(v,np.float32);near=v[:,0]<.45;v[near,0]=0
def F1(p): q=p.copy();q[:,0]=np.abs(q[:,0]);return field(q)[0]
e=.3;g=np.stack([F1(v+np.eye(3,dtype=np.float32)[i]*e)-F1(v-np.eye(3,dtype=np.float32)[i]*e) for i in range(3)],-1);n=g/(np.linalg.norm(g,axis=1,keepdims=True)+1e-9)
n[v[:,0]==0,0]=0;n/=np.linalg.norm(n,axis=1,keepdims=True)
_,ms,L=field(v);ms=np.stack(ms,-1);o=ms.argmin(1);mn=ms.min(1)
names=np.array([NM.index(k) if k in NM else 0 for k in L]);lab=names[o].astype(np.uint8);lab[mn>3]=0
wt=np.where(lab>0,np.clip((1.5-mn)/1.1,0,1),0)
so=np.sort(ms,1);gr=np.clip((so[:,1]-so[:,0])/1.1,0,1);gr=np.maximum(gr,np.clip((mn-.6)/.8,0,1))
# sulcos entre partes do mesmo musculo (gomos, cabecas do quadriceps)
raw=np.stack([mus(v,*m[1:]) for m in M],-1);rs=np.sort(raw,1);cel=np.isin(lab,[NM.index(k) for k in('abdomen','quadriceps','posteriores','panturrilhas','antebraco')]);gr=np.where(cel,np.minimum(gr,.35+.65*np.clip((rs[:,1]-rs[:,0])/.9,0,1)),gr)
# oclusao simples: quanto o campo fica abaixo do esperado ao afastar pela normal
ao=np.ones(len(v))
for s in (2,4,7): ao-=np.clip(s-F1(v+n*s),0,s)/s*.28
ao=np.clip(ao,0,1)
c=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2]);f=f[c]
# orientacao
fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);bad=(fn*n[f].mean(1)).sum(1)<0;f[bad]=f[bad][:,::-1]
N=len(v);print(N,'verts',len(f),'tris');assert N<65536
with open(sys.argv[2],'wb') as o_:
    o_.write(struct.pack('<4sHHI',b'TRE1',N,len(NM),len(f)))
    o_.write(np.round(v*100).astype('<i2').tobytes());o_.write(np.round(n*127).astype('i1').tobytes());o_.write(lab.tobytes());o_.write((gr*255).astype('u1').tobytes());o_.write((ao*255).astype('u1').tobytes());o_.write((wt*255).astype('u1').tobytes())
    b=o_.tell();o_.write(b'\0'*(b%2));o_.write(f.astype('<u2').tobytes())
import os;print(os.path.getsize(sys.argv[2])//1024,'KB',dict(zip(*[a.tolist() for a in np.unique(lab,return_counts=True)])))
