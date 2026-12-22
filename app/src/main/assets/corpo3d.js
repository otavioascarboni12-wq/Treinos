/* Corpo 3D: visualizador WebGL próprio (sem biblioteca). A malha (corpo3d.bin) tem só o lado direito; o esquerdo é espelhado. */
(()=>{const NM=['','peito','deltoide_ant','deltoide_lat','deltoide_post','biceps','triceps','antebraco','abdomen','obliquos','dorsais','trapezio','lombar','gluteos','abdutores','quadriceps','posteriores','adutores','panturrilhas'];
let mesh=null,cur=null;
const load=()=>mesh||(mesh=new Promise((ok,no)=>{const x=new XMLHttpRequest();x.open('GET','corpo3d.bin');x.responseType='arraybuffer';x.onload=()=>{const b=x.response;if(!b||b.byteLength<100)return no('vazio');const d=new DataView(b),n=d.getUint16(4,true),t=d.getUint32(8,true);let o=12;const pos=new Int16Array(b,o,n*3);o+=n*6;const nor=new Int8Array(b,o,n*3);o+=n*3;const lab=new Uint8Array(b,o,n);o+=n;const gr=new Uint8Array(b,o,n);o+=n;const ao=new Uint8Array(b,o,n);o+=n;const wt=new Uint8Array(b,o,n);o+=n;o+=o%2;ok({n,t,pos,nor,lab,gr,ao,wt,idx:new Uint16Array(b,o,t*3)})};x.onerror=()=>{mesh=null;no('erro')};x.send()}));
const VS='attribute vec3 p;attribute vec3 n;attribute vec3 c;attribute vec2 s;uniform vec4 r;uniform vec4 v;uniform float m;varying vec3 N;varying vec3 C;varying vec2 S;void main(){vec3 q=vec3(p.x*m,p.y,p.z-90.);vec3 k=vec3(n.x*m,n.y,n.z);float x=q.x*r.x-q.y*r.y,y=q.x*r.y+q.y*r.x;N=vec3(k.x*r.x-k.y*r.y,k.z,k.x*r.y+k.y*r.x);float w=1.-y/520.;gl_Position=vec4(x*v.x,q.z*v.y,-y/400.*w,w);C=c;S=s;}';
const FS='precision mediump float;varying vec3 N;varying vec3 C;varying vec2 S;uniform float dk;void main(){vec3 n=normalize(N);float a=max(dot(n,normalize(vec3(-.45,.65,.75))),0.),b=max(dot(n,normalize(vec3(.8,.1,.35))),0.),e=pow(1.-max(n.z,0.),3.);float g=mix(.66,1.,smoothstep(0.,.6,S.x))*mix(.6,1.,S.y);vec3 k=C*(.42+.62*a+.16*b)*g;float h=pow(max(dot(n,normalize(vec3(-.3,.45,1.))),0.),28.);k+=h*.10*g;k=mix(k,mix(vec3(.45),vec3(.62),dk),e*mix(.18,.30,dk));gl_FragColor=vec4(k,1.);}';
function sh(gl,t,s){const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw gl.getShaderInfoLog(o);return o}
function drop(){if(!cur)return;cur.ro.disconnect();cancelAnimationFrame(cur.raf);const x=cur.gl.getExtension('WEBGL_lose_context');if(x)x.loseContext();cur=null}
/* colors(m) -> [r,g,b] 0..1 ('' = pele); onPick(m) ao tocar num músculo */
async function mount(cv,{colors,dark,yaw=0,onPick,onYaw}){drop();const M=await load();if(!cv.isConnected)return null;const gl=cv.getContext('webgl',{antialias:true,alpha:true,preserveDrawingBuffer:true});if(!gl)throw 'sem webgl';
  const P=gl.createProgram();gl.attachShader(P,sh(gl,gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl,gl.FRAGMENT_SHADER,FS));gl.linkProgram(P);gl.useProgram(P);
  const col=new Uint8Array(M.n*3),pal=NM.map(m=>colors(m).map(v=>Math.round(v*255)));for(let i=0;i<M.n;i++){const c=pal[M.lab[i]],k=M.wt[i]/255,z=pal[0];for(let j=0;j<3;j++)col[i*3+j]=z[j]+(c[j]-z[j])*k}
  const s=new Uint8Array(M.n*2);for(let i=0;i<M.n;i++){s[i*2]=M.gr[i];s[i*2+1]=M.ao[i]}
  const p=new Float32Array(M.n*3);for(let i=0;i<p.length;i++)p[i]=M.pos[i]/100;
  const buf=(name,data,k,type,nz)=>{const l=gl.getAttribLocation(P,name),b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,k,type,nz,0,0)};
  buf('p',p,3,gl.FLOAT,false);buf('n',M.nor,3,gl.BYTE,true);buf('c',col,3,gl.UNSIGNED_BYTE,true);buf('s',s,2,gl.UNSIGNED_BYTE,true);
  const ib=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,M.idx,gl.STATIC_DRAW);gl.enable(gl.DEPTH_TEST);
  const U=n=>gl.getUniformLocation(P,n),ur=U('r'),uv=U('v'),um=U('m');gl.uniform1f(U('dk'),dark?1:0);
  const st={gl,cv,yaw,raf:0,ro:null};let sc=[1,1],target=null;
  const draw=()=>{st.raf=0;if(!cv.isConnected){if(cur===st)drop();return}const w=cv.clientWidth,h=cv.clientHeight;if(!w||!h)return;const dpr=Math.min(2,devicePixelRatio||1),W=Math.round(w*dpr),H=Math.round(h*dpr);if(cv.width!==W||cv.height!==H){cv.width=W;cv.height=H}gl.viewport(0,0,W,H);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    const f=Math.min(h/2/99,w/2/46);sc=[f/(w/2),f/(h/2)];if(target!=null){const d=target-st.yaw;if(Math.abs(d)<.01){st.yaw=target;target=null;onYaw&&onYaw(st.yaw)}else{st.yaw+=d*.18;ask()}}
    gl.uniform4f(ur,Math.cos(st.yaw),Math.sin(st.yaw),0,0);gl.uniform4f(uv,-sc[0],sc[1],0,0);for(const m of[1,-1]){gl.uniform1f(um,m);gl.drawElements(gl.TRIANGLES,M.t*3,gl.UNSIGNED_SHORT,0)}};
  const ask=()=>{if(!st.raf)st.raf=requestAnimationFrame(draw)};
  const pick=(px,py)=>{const w=cv.clientWidth,h=cv.clientHeight,c=Math.cos(st.yaw),n=Math.sin(st.yaw);let best=null,by=-1e9;for(const m of[1,-1])for(let i=0;i<M.n;i++){const X=p[i*3]*m,Y=p[i*3+1],Z=p[i*3+2]-90,y=X*n+Y*c,q=1-y/520,sx=(-(X*c-Y*n)*sc[0]/q+1)*w/2,sy=(1-Z*sc[1]/q)*h/2,d=Math.hypot(sx-px,sy-py);if(d<9&&y-d*.35>by){by=y-d*.35;best=M.wt[i]>90?NM[M.lab[i]]:''}}return best};
  let dn=null;cv.onpointerdown=e=>{dn={x:e.clientX,y:e.clientY,a:st.yaw,mv:0};target=null;try{cv.setPointerCapture(e.pointerId)}catch(_){}};
  cv.onpointermove=e=>{if(!dn)return;const d=e.clientX-dn.x;dn.mv=Math.max(dn.mv,Math.abs(d),Math.abs(e.clientY-dn.y));st.yaw=dn.a+d*.011;ask()};
  cv.onpointerup=e=>{if(!dn)return;const t=dn;dn=null;onYaw&&onYaw(st.yaw);if(t.mv<7){st.yaw=t.a;const b=cv.getBoundingClientRect(),m=pick(e.clientX-b.left,e.clientY-b.top);if(m&&onPick)onPick(m)}};cv.onpointercancel=()=>{dn=null};
  st.ro=new ResizeObserver(ask);st.ro.observe(cv);cur=st;ask();
  return{turn(a){const T=Math.PI*2;target=a+Math.round((st.yaw-a)/T)*T;ask()},pick}}
window.Corpo3D={mount,drop}})();
