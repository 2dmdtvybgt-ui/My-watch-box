// Copy of the beta's timegrapher engine for testing: node tools/tg-test-engine.js
/* TG-ENGINE-START */
/* Timegrapher engine (owner's request, Dec 15 2026). Plain JS, no DOM, so it can be tested on its own.
   How it works (like tg by M. Mamino and the Witschi / Weishi machines):
   1. The microphone signal is high-passed (2 × biquad at 2 kHz: removes hum, voices, handling noise), squared and
      smoothed into an energy envelope, kept at a quarter of the sample rate (12 kHz on an iPhone).
   2. Beat rate: autocorrelation of the last 3 s of envelope against the standard beat periods (14 400 … 36 000 bph);
      the highest rate whose beat period AND double period both correlate wins (a 28 800 watch also repeats every
      0.25 s, an 18 000 watch never repeats at 0.1 s).
   3. Each beat is first found by its loudest point, then, once 16 beats are in, a tic and a toc template (average sound
      of each half-swing) is built and every later beat is located by cross-correlation with its template (sub-sample
      interpolation). Timestamps are the onset of the first sound (unlocking) taken from the template, so tic and toc
      use the same feature.
   4. Over the averaging window a least-squares fit t = a + b·k + c·(k odd) gives the beat period b and the tic/toc
      offset c: rate = (nominal period / b − 1) · 86 400 s/d (+ phone correction), beat error = |c| (tg: period/2 − tic_to_toc).
   5. Amplitude (tg's formula): A = lift angle / (2 · sin(π · t / T)), T = one full oscillation (2 beats),
      t = time from the first sound (unlocking) to the last one (drop) in the template; kept only between 120° and 360°
      with tic and toc within 60°. */
function TGEngine(fs){
  const D=4,fsd=fs/D,N=Math.round(fsd*8),ring=new Float32Array(N);
  let cnt=0,acc=0,accn=0,lp=0;
  const hp=()=>{const w=2*Math.PI*2000/fs,cs=Math.cos(w),al=Math.sin(w)/(2*Math.SQRT1_2),a0=1+al;
    return{b0:(1+cs)/2/a0,b1:-(1+cs)/a0,b2:(1+cs)/2/a0,a1:-2*cs/a0,a2:(1-al)/a0,x1:0,x2:0,y1:0,y2:0}};
  const f1=hp(),f2=hp(),bq=(f,x)=>{const y=f.b0*x+f.b1*f.x1+f.b2*f.x2-f.a1*f.y1-f.a2*f.y2;f.x2=f.x1;f.x1=x;f.y2=f.y1;f.y1=y;return y};
  const lpa=1-Math.exp(-2*Math.PI*3000/fs);
  const E=i=>ring[((i%N)+N)%N];
  const S={bphSet:0,lift:52,avg:20,cal:0,bph:0,state:'listen',P:0,next:0,k:0,beats:[],seg:[[],[]],tpl:[null,null],on:[0,0],
    miss:0,lastDetect:0,res:null,level:0,snr:0,start:0,peakLvl:0};
  const PRE=Math.round(fsd*0.020),TL=Math.round(fsd*0.050); /* template: 20 ms before the loudest point to 30 ms after */
  const STD=[14400,18000,19800,21600,25200,28800,36000];
  function reset(){S.state='listen';S.bph=0;S.beats=[];S.seg=[[],[]];S.tpl=[null,null];S.k=0;S.miss=0;S.res=null;S.lastDetect=cnt}
  function push(buf){
    let sq=0;
    for(let i=0;i<buf.length;i++){const x=buf[i];sq+=x*x;const y=bq(f2,bq(f1,x));lp+=lpa*(y*y-lp);acc+=lp;
      if(++accn===D){ring[cnt%N]=acc/D;cnt++;acc=0;accn=0}}
    S.level=Math.sqrt(sq/buf.length);
    step();
  }
  /* noise floor: 20th percentile of a stretch of envelope */
  function floor(a,b){const v=[];const st=Math.max(1,Math.floor((b-a)/400));for(let i=a;i<b;i+=st)v.push(E(i));v.sort((x,y)=>x-y);return v[Math.floor(v.length*.2)]||1e-12}
  function detect(){
    const len=Math.round(fsd*3);if(cnt<len)return 0;
    const M=Math.round(fsd/1000),n=Math.floor(len/M),x=new Float64Array(n),st=cnt-n*M;let mx=0;
    for(let i=0;i<n;i++){let m=0;for(let j=0;j<M;j++){const v=E(st+i*M+j);if(v>m)m=v}x[i]=Math.sqrt(m);if(x[i]>mx)mx=x[i]}
    const sorted=Array.from(x).sort((a,b)=>a-b),med=sorted[n>>1]||1e-12;S.snr=mx*mx/(med*med);
    if(S.snr<8)return 0;
    let mean=0;for(let i=0;i<n;i++)mean+=x[i];mean/=n;for(let i=0;i<n;i++)x[i]-=mean;
    let a0=0;for(let i=0;i<n;i++)a0+=x[i]*x[i];if(!a0)return 0;
    const ac=L=>{let best=-1;for(let l=Math.floor(L*.985);l<=Math.ceil(L*1.015);l++){let s=0;for(let i=0;i+l<n;i++)s+=x[i]*x[i+l];s/=a0*(n-l)/n;if(s>best)best=s}return best};
    const cands=S.bphSet?[S.bphSet]:STD;let pick=0;
    for(const b of cands){const L=3600000/b;if(2*L>=n-100)continue;const s1=ac(L),s2=ac(2*L);if(s1>.2&&s2>.25&&b>pick)pick=b}
    if(S.bphSet&&!pick&&S.snr>15)pick=S.bphSet;
    return pick;
  }
  function peakIn(a,b){let pi=a,pv=-1;for(let i=a;i<b;i++){const v=E(i);if(v>pv){pv=v;pi=i}}return[pi,pv]}
  function corrBest(t,a,b){let bi=a,bv=-Infinity;const sc=new Float64Array(b-a+1);
    for(let s=a;s<=b;s++){let v=0;for(let j=0;j<TL;j++)v+=t[j]*E(s+j);sc[s-a]=v;if(v>bv){bv=v;bi=s}}
    let fr=0;const i=bi-a;if(i>0&&i<sc.length-1){const y0=sc[i-1],y1=sc[i],y2=sc[i+1],d=y0-2*y1+y2;if(d<0)fr=.5*(y0-y2)/d}
    return bi+fr}
  function segAt(s){const o=new Float32Array(TL);const b=Math.round(s);for(let j=0;j<TL;j++)o[j]=E(b+j);return o}
  function onsetOf(t0){ /* the first sound: first local maximum above 15 % of the template's peak (on the signal amplitude, the square
       root of the energy, so a soft unlocking sound is not lost), then its 50 % rising point */
    /* noise energy adds to the sound's energy, so the template's noise floor (30th percentile) is subtracted first;
       averaging many beats then leaves the soft unlocking sound visible even in a noisy room */
    const eb=Array.from(t0).sort((a,b)=>a-b)[Math.floor(TL*.3)]*1.1;
    const t=t0.map(v=>Math.sqrt(Math.max(0,v-eb)));let mx=0;for(let j=0;j<TL;j++)if(t[j]>mx)mx=t[j];
    const base=0,thr=.12*mx;
    const pk=[];for(let j=2;j<TL-2;j++){const v=t[j];if(v>thr&&v>=t[j-1]&&v>=t[j+1]&&v>=t[j-2]&&v>=t[j+2]){if(pk.length&&j-pk[pk.length-1]<fsd*.0008){if(v>t[pk[pk.length-1]])pk[pk.length-1]=j}else pk.push(j)}}
    if(!pk.length)return{on:PRE,pulse:0};
    const cross=p=>{const h=base+.5*(t[p]-base);let j=p;while(j>0&&t[j-1]>h)j--;return j>0?j-1+(h-t[j-1])/(t[j]-t[j-1]||1):j};
    const on=cross(pk[0]),T=2*3600/(S.bph||28800),maxP=fsd*T/Math.PI*Math.asin(Math.min(1,S.lift/220));
    let last=pk[0];for(const p of pk)if(p-pk[0]<=maxP)last=p;
    return{on,pulse:last>pk[0]?cross(last)-on:0}}
  function build(){
    for(const p of[0,1]){const L=S.seg[p];if(L.length<4)return false;let t=new Float32Array(TL);
      for(const g of L)for(let j=0;j<TL;j++)t[j]+=g.v[j]/L.length;
      for(let it=0;it<2;it++){const nt=new Float32Array(TL);for(const g of L){g.s=corrBest(t,Math.round(g.s)-12,Math.round(g.s)+12);const v=segAt(g.s);for(let j=0;j<TL;j++)nt[j]+=v[j]/L.length}t=nt}
      S.tpl[p]=t}
    for(const p of[0,1])S.on[p]=onsetOf(S.tpl[p]).on;
    S.beats=[];for(const p of[0,1])for(const g of S.seg[p])S.beats.push({k:g.k,s:g.s,p:g.k&1});S.beats.sort((a,b)=>a.k-b.k);
    return true}
  function step(){
    if(S.state==='listen'){
      if(cnt-S.lastDetect<fsd*.5)return;S.lastDetect=cnt;
      const b=detect();if(!b)return;
      S.bph=b;S.P=fsd*3600/b;const[pi]=peakIn(cnt-Math.round(2.2*S.P),cnt-Math.round(.2*S.P));
      S.state='acquire';S.k=0;S.next=pi;S.seg=[[],[]];S.tpl=[null,null];S.beats=[];S.miss=0;S.t0=pi;return}
    const W=S.state==='acquire'?Math.round(S.P*.3):Math.round(Math.min(S.P*.25,fsd*.006));
    while(cnt>S.next+W+TL+2){
      const a=Math.round(S.next-W),b=Math.round(S.next+W);
      const fl=floor(Math.round(S.next-S.P*.5),Math.round(S.next+S.P*.5));
      const[pi,pv]=peakIn(a,b+PRE);
      const ok=pv>fl*10;
      if(S.state==='acquire'){
        if(ok){S.miss=0;const s=pi-PRE;S.seg[S.k&1].push({k:S.k,s,v:segAt(s)});S.next=pi+S.P}else{S.miss++;S.next+=S.P}
        S.k++;
        if(S.miss>6){reset();return}
        if(S.seg[0].length>=8&&S.seg[1].length>=8){if(build()){S.state='track';S.next=S.beats[S.beats.length-1].s+PRE+S.P;S.lastFit=cnt;S.start=S.beats[0].s;S.peakLvl=pv}else{reset();return}}
        continue}
      /* track */
      const p=S.k&1,t=S.tpl[p];
      if(ok){const s=corrBest(t,a-PRE,b-PRE);S.beats.push({k:S.k,s,p});S.miss=0;
        const v=segAt(s);for(let j=0;j<TL;j++)t[j]+=.03*(v[j]-t[j]);
        S.next=s+PRE+(S.Pfit||S.P);S.peakLvl=pv}
      else{S.miss++;S.next+=(S.Pfit||S.P);if(S.miss>12){reset();return}}
      S.k++}
    const keep=cnt-fsd*Math.max(S.avg,30)-fsd;while(S.beats.length&&S.beats[0].s<keep)S.beats.shift();
    if(S.state==='track'&&cnt-S.lastFit>fsd*.25){S.lastFit=cnt;fit()}
  }
  function fit(){
    for(const p of[0,1])S.on[p]=onsetOf(S.tpl[p]).on;
    const from=cnt-fsd*S.avg;let B=S.beats.filter(x=>x.s>=from);if(B.length<12){return}
    const solve=B=>{let n=0,sk=0,sp=0,st=0,skk=0,skp=0,spp=0,skt=0,spt=0;
      for(const x of B){const t=x.s+S.on[x.p],k=x.k,p=x.p;n++;sk+=k;sp+=p;st+=t;skk+=k*k;skp+=k*p;spp+=p*p;skt+=k*t;spt+=p*t}
      const A=[[n,sk,sp],[sk,skk,skp],[sp,skp,spp]],y=[st,skt,spt];
      const det=m=>m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])-m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])+m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]);
      const d=det(A);if(!d)return null;const r=[];for(let c=0;c<3;c++){const m=A.map((row,i)=>row.map((v,j)=>j===c?y[i]:v));r.push(det(m)/d)}return r};
    let r=solve(B);if(!r)return;
    const res=B.map(x=>x.s+S.on[x.p]-(r[0]+r[1]*x.k+r[2]*x.p)),ab=res.map(Math.abs).sort((a,b)=>a-b),mad=ab[ab.length>>1]||1e-9;
    const B2=B.filter((x,i)=>Math.abs(res[i])<=Math.max(5*mad,fsd*.00005));if(B2.length>=12&&B2.length<B.length){r=solve(B2)||r;B=B2}
    const[a,b,c]=r;S.Pfit=b;
    const Pn=fsd*3600/S.bph;
    const rate=(Pn/b-1)*86400+S.cal;
    /* standard error of the slope, for "settled" */
    let ss=0;for(const x of B){const e=x.s+S.on[x.p]-(a+b*x.k+c*x.p);ss+=e*e}
    let mk=0;for(const x of B)mk+=x.k;mk/=B.length;let sxx=0;for(const x of B)sxx+=(x.k-mk)**2;
    const seB=Math.sqrt(ss/Math.max(1,B.length-3)/sxx),rateErr=Pn/(b*b)*seB*86400;
    const be=Math.abs(c)/fsd*1000;
    const T=2*3600/S.bph;let amp=null;
    const o0=onsetOf(S.tpl[0]),o1=onsetOf(S.tpl[1]);
    const A=o=>o.pulse>0?S.lift/(2*Math.sin(Math.PI*(o.pulse/fsd)/T)):0,A0=A(o0),A1=A(o1);
    if(A0>120&&A0<360&&A1>120&&A1<360&&Math.abs(A0-A1)<60)amp=(A0+A1)/2;
    else if(S.bph===3600)amp=null;
    const span=(B[B.length-1].s-B[0].s)/fsd;
    S.res={rate,rateErr,be,amp,bph:S.bph,span,n:B.length};
  }
  function trace(sec){ /* beat deviations from the nominal grid, ms (positive = watch ahead) */
    if(S.state!=='track'||!S.beats.length)return[];
    const Pn=fsd*3600/S.bph*(1+S.cal/86400),last=S.beats[S.beats.length-1],from=last.s-fsd*sec,b0=S.beats.find(x=>x.s>=from)||last;
    return S.beats.filter(x=>x.s>=from).map(x=>({x:(x.s-last.s)/fsd,y:-((x.s+S.on[x.p])-(b0.s+S.on[b0.p])-(x.k-b0.k)*Pn)/fsd*1000,p:x.p}))}
  function scope(){ /* the averaged tic and toc sounds, from 2 ms before the first sound, for drawing */
    if(!S.tpl[0])return null;return[0,1].map(p=>{const t=S.tpl[p],o=Math.max(0,Math.floor(S.on[p]-fsd*.002));return{v:t.slice(o),fsd}})}
  return{push,S,reset,trace,scope,fsd,set(o){Object.assign(S,o)}};
}
/* TG-ENGINE-END */
module.exports=TGEngine;
