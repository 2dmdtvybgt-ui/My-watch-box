// Copy of the beta's timegrapher engine (a port of tg, GPL v2, see LICENSE-tg) for testing: node tools/tg-test-engine.js
/* TG-ENGINE-START */
/*  Timegrapher engine: a JavaScript port of the analysis in tg by Marcello Mamino (https://github.com/vacaboja/tg,
    fork https://github.com/xyzzy42/tg), src/algo.c and src/computer.c.
    tg: Copyright (C) 2015 Marcello Mamino. This port: My Watch Box, 2026.
    This program is free software; you can redistribute it and/or modify it under the terms of the GNU General Public
    License version 2 as published by the Free Software Foundation. It is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
    See the GNU General Public License for more details (LICENSE-tg in this repository).

    What tg does, step by step (kept here):
    - input high-pass 3 kHz (Q 1/√2); |x| low-passed at 3 kHz = the sound's envelope;
    - buffers of the last 2, 4, 8 and 16 s; the longest one whose period is steady (σ < period/10 000) is used;
    - noise suppressor: 20 ms stretches louder than twice the median loudness are blanked (knocks, voices);
    - autocorrelation (FFT) of the envelope gives the oscillation period (2 beats), refined over many cycles;
    - the envelope folded at the period with a trimmed mean (top 20 % dropped) gives the average tic + toc sound;
    - beat error = period/2 − tic-to-toc distance (autocorrelation of the folded sound);
    - amplitude = lift angle · 0.5 / sin(π · pulse / period), pulse = from the unlocking sound to the loudest one,
      found above a noise threshold that is raised until tic and toc agree (135–360°, within 60°);
    - rate = (7200 / (bph · period) − 1) · 86 400 s/d, with the sample rate corrected by the phone calibration.
    Changes in this port: works on the envelope decimated to fs/3 (16 kHz) for speed; the period, tic-to-toc and folding
    use sub-sample (parabolic / fractional) positions instead of whole samples; beat positions for the trace come from
    matching the folded sound. */
function TGEngine(fs){
  const D=fs>=88000?6:3,sr=fs/D;               /* envelope sample rate (16 kHz from 48 kHz) */
  const LEN=Math.round(sr*17); let cnt=0;
  /* Several listening bands at once (each a high-pass like tg's input filter, then the same envelope); every 2 s the
     band in which the ticks stand out most from the noise is picked (tg leaves this to the user's filter settings).
     A quiet watch or a noisy room often sounds clearer higher up, where hum, voices and the table don't reach. */
  const BANDS=[1500,3000,5000,8000].filter(f=>f<fs*.42);
  /* tg's biquads: make_hpq(3000, 1/√2) on the input, make_lp(3000) on |x| */
  const hpq=(f,q)=>{const w=2*Math.PI*f,a=Math.sin(w)/(2*q),c=Math.cos(w),n=1/(1+a);return{a0:n*(1+c)/2,a1:-n*(1+c),a2:n*(1+c)/2,b1:-2*n*c,b2:n*(1-a),z1:0,z2:0}};
  const lp=f=>{const K=Math.tan(Math.PI*f),n=1/(1+K*Math.SQRT2+K*K);return{a0:K*K*n,a1:2*K*K*n,a2:K*K*n,b1:2*(K*K-1)*n,b2:(1-K*Math.SQRT2+K*K)*n,z1:0,z2:0}};
  const run=(f,x)=>{const o=x*f.a0+f.z1;f.z1=x*f.a1+f.z2-f.b1*o;f.z2=x*f.a2-f.b2*o;return o};
  const BD=BANDS.map(f=>({f,hp:hpq(f/fs,Math.SQRT1_2),lp:lp(Math.min(3000,f)/fs),env:new Float32Array(LEN),pw:new Float32Array(LEN),aE:0,aP:0,snr:0}));
  let band=BD.findIndex(b=>b.f===3000),accN=0,env=BD[band].env,pw=BD[band].pw,lastBand=0;
  const S={bphSet:0,lift:52,avg:20,cal:0,bph:0,state:'listen',res:null,level:0,snr:0,step:0,lastProc:0,events:[],wf:null,period:0,tic:0,toc:0,cnt:0};
  const STEPS=[2,4,8,16],PRESET=[12000,14400,17280,18000,19800,21600,25200,28800,36000,43200,72000];
  function reset(){S.state='listen';S.res=null;S.bph=0;S.events=[];S.wf=null;S.step=0;S.lastProc=cnt}
  function push(buf){let sq=0;
    const nb=BD.length;
    for(let i=0;i<buf.length;i++){const x=buf[i];sq+=x*x;
      for(let k=0;k<nb;k++){const b=BD[k],y=run(b.hp,x);b.aP+=y*y;b.aE+=run(b.lp,Math.abs(y))}
      if(++accN===D){const j=cnt%LEN;for(let k=0;k<nb;k++){const b=BD[k];b.env[j]=b.aE/D;b.pw[j]=b.aP;b.aE=0;b.aP=0}cnt++;accN=0}}
    S.level=Math.sqrt(sq/buf.length);S.cnt=cnt;
    if(cnt-lastBand>=sr*2&&cnt>=sr*4){lastBand=cnt;pickBand()}
    if(cnt-S.lastProc>=sr*.5){S.lastProc=cnt;process()}}
  function pickBand(){ /* the folded sound's peak over its noise, per band, from the last 4 s */
    const n=Math.round(sr*4),keepE=env,keepP=pw;
    for(const b of BD){env=b.env;pw=b.pw;const A=analyse(prepare(n),S.bphSet||(S.res?S.bph:0));
      /* without a lock: how much the loudest millisecond stands out (98th percentile over the median), scaled below any locked band */
      if(A&&A.snr>2.5)b.snr=A.snr;else{const M=Math.round(sr/1000),m=[],st=cnt-n;for(let i=0;i+M<=n;i+=M){let v=0;for(let j=0;j<M;j++){const e=b.env[(st+i+j)%LEN];if(e>v)v=e}m.push(v)}
        m.sort((x,y)=>x-y);b.snr=Math.min(1,(m[Math.floor(m.length*.98)]/(m[m.length>>1]||1e-12))/40)}}
    env=keepE;pw=keepP;
    let best=band;for(let k=0;k<BD.length;k++)if(BD[k].snr>BD[best].snr*1.25)best=k;
    if(best!==band){band=best;env=BD[band].env;pw=BD[band].pw;S.step=0}
    S.band=BD[band].f}
  /* ---- helpers ported from algo.c ---- */
  function vmax(v,a,b){let m=v[a],mi=a;for(let i=a+1;i<b;i++)if(v[i]>m){m=v[i];mi=i}return[m,mi]}
  function median(arr){const v=Float64Array.from(arr).sort();return v[v.length>>1]}
  function peak(buff,a,b){ /* peak_detector: a single clear peak between a and b, else -1 */
    a=Math.max(0,Math.floor(a));b=Math.min(buff.length-1,Math.ceil(b));if(b-a<3)return-1;
    const[max,im]=vmax(buff,a,b+1);if(max<=0)return-1;
    const med=median(buff.subarray(a,b+1));let i;
    for(i=a+1;i<im;i++)if(buff[i]<=med)break;if(i===im)return-1;
    for(i=im+1;i<=b;i++)if(buff[i]<=med)break;if(i===b+1)return-1;
    let c=0,down=1;for(i=a+1;i<=b;i++){if(buff[i]>(max+med)/2){c+=down;down=0}if(buff[i]<med)down=1}
    return c>20?-1:im}
  const para=(v,i)=>{if(i<=0||i>=v.length-1)return i;const y0=v[i-1],y1=v[i],y2=v[i+1],d=y0-2*y1+y2;return d<0?i+.5*(y0-y2)/d:i};
  function fft(re,im,inv){ /* in-place radix-2 */
    const n=re.length;for(let i=1,j=0;i<n;i++){let b=n>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){let t=re[i];re[i]=re[j];re[j]=t;t=im[i];im[i]=im[j];im[j]=t}}
    for(let len=2;len<=n;len<<=1){const ang=(inv?2:-2)*Math.PI/len,wr=Math.cos(ang),wi=Math.sin(ang),h=len>>1;
      for(let i=0;i<n;i+=len){let cr=1,ci=0;for(let j=0;j<h;j++){const a=i+j,b=a+h,xr=re[b]*cr-im[b]*ci,xi=re[b]*ci+im[b]*cr;re[b]=re[a]-xr;im[b]=im[a]-xi;re[a]+=xr;im[a]+=xi;const t=cr*wr-ci*wi;ci=cr*wi+ci*wr;cr=t}}}}
  function autocorr(x,n){let N=1;while(N<2*n)N<<=1;const re=new Float64Array(N),im=new Float64Array(N);re.set(x.subarray(0,n));fft(re,im,false);
    for(let i=0;i<N;i++){re[i]=re[i]*re[i]+im[i]*im[i];im[i]=0}fft(re,im,true);const o=new Float64Array(n);for(let i=0;i<n;i++)o[i]=re[i]/N;return o}
  function tmean(x){const n=x.length;if(n<2)return x[0]||0;const v=Float64Array.from(x).sort();const k=n<=5?1:n<=10?2:Math.ceil(n/5);let s=0;for(let i=0;i<n-k;i++)s+=v[i];return s/(n-k)}
  function smooth(inp,window,size){const out=new Float64Array(Math.max(0,size-window));const k=1-1/window;let r=0,u=0;
    for(let i=0;i<window;i++){u*=k;if(inp[i]>u)u=inp[i];r+=u}let w=0;
    for(let i=0;i+window<size;i++){out[i]=r;u*=k;w*=k;const x=inp[i+window],y=inp[i];if(x>u)u=x;if(y>w)w=y;r+=u-w}return out}
  /* ---- one buffer (step) ---- */
  function prepare(n){ /* last n envelope samples: noise suppressor, mean removal, taper, autocorrelation */
    const s=new Float64Array(n),p=new Float64Array(n),st=cnt-n;
    for(let i=0;i<n;i++){const j=(st+i)%LEN;s[i]=env[j];p[i]=pw[j]}
    const win=Math.round(sr/50),b=new Float64Array(n-win+1);let r=0;for(let i=0;i<win;i++)r+=p[i];
    for(let i=0;;i++){b[i]=r;if(i+win>=n)break;r+=p[i+win]-p[i]}
    const step=Math.round(sr/2),mx=[];for(let i=0;i+step-1<b.length;i+=step)mx.push(vmax(b,i,i+step)[0]);const k=mx.length?median(mx):Infinity;
    let blank=0;for(let i=0;i<n;i++){let j=i-(win>>1);j=j<0?0:j>n-win?n-win:j;if(b[j]>2*k){s[i]=0;blank++}}
    let avg=0;for(let i=0;i<n;i++)avg+=s[i];avg/=n;for(let i=0;i<n;i++)s[i]-=avg;
    const T=Math.round(sr/10);for(let i=0;i<T;i++){const w=(1-Math.cos(i*Math.PI/T))/2;s[i]*=w;s[n-1-i]*=w}
    return{s,sc:autocorr(s,n),n,blank:blank/n}}
  function estimatePeriod(sc){
    let[,fe]=vmax(sc,Math.round(sr/12),Math.round(sr));
    fe=peak(sc,Math.max(sr/12,fe-sr/12),fe+sr/12);if(fe<0)return-1;
    let est=fe,factor=1;
    for(let f=2;fe/f>sr/12;f++){const ne=peak(sc,fe/f-sr/50,fe/f+sr/50);if(ne>-1&&sc[ne]>.9*sc[fe]){est=ne;factor=f}}
    const[m]=vmax(sc,Math.round(est*1.5-sr/50),Math.round(est*1.5+sr/50)+1);
    if(m<.2*sc[est]){if(fe*2/factor<sr)return peak(sc,fe*2/factor-sr/50,fe*2/factor+sr/50);return-1}
    return est}
  function computePeriod(B,bph){
    const sc=B.sc;let est=bph?peak(sc,7200*sr/bph-sr/50,7200*sr/bph+sr/50):estimatePeriod(sc);if(est<0)return null;
    const delta=sr*.02;let ne=est,sum=0,sq=0,c=0;
    for(let cy=1;;cy++){const inf=Math.floor(ne*cy-delta),sup=Math.ceil(ne*cy+delta);if(sup>B.n*2/3)break;
      const pk=peak(sc,inf,sup);if(pk<0)return null;ne=para(sc,pk)/cy;
      if(ne<est-delta||ne>est+delta)return null;
      if(inf>B.n/3){sum+=ne;sq+=ne*ne;c++}}
    if(c>0)est=sum/c;
    return{period:est,sigma:c>1?Math.sqrt(Math.max(0,(sq-c*est*est)/(c-1))):0}}
  function fold(s,n,period,phase,size){ /* trimmed mean of the envelope folded at the (fractional) period */
    const w=new Float64Array(size);const cyc=Math.floor((n-phase-size)/period)+1;const bin=new Float64Array(Math.max(1,cyc));
    for(let i=0;i<size;i++){let m=0;for(let j=0;j<cyc;j++){const x=phase+i+j*period,a=Math.floor(x),f=x-a;if(a+1>=n)break;bin[m++]=s[a]*(1-f)+s[a+1]*f}w[i]=m?tmean(bin.subarray(0,m)):0}
    const sub=[];const stp=Math.max(1,Math.ceil(size/100));for(let i=0;i<size;i+=stp)sub.push(w[i]);const nl=median(sub);for(let i=0;i<size;i++)w[i]-=nl;
    return w}
  function phaseOf(s,n,period){ /* compute_phase: first Fourier component of the cycle-averaged envelope */
    const cnt=Math.floor(period),acc=new Float64Array(cnt);let J=0;for(let j=0;Math.round(j*period)+cnt<=n;j++){const o=Math.round(j*period);for(let i=0;i<cnt;i++)acc[i]+=s[o+i];J++}
    let x=0,y=0;for(let i=0;i<cnt;i++){const a=i*2*Math.PI/period;x+=acc[i]*Math.cos(a);y+=acc[i]*Math.sin(a)}
    return period*(Math.PI+Math.atan2(y,x))/(2*Math.PI)}
  function analyse(B,bph){
    const P=computePeriod(B,bph);if(!P)return null;
    const minB=bph||12000;if(P.period>=1.2*7200*sr/minB)return null;
    const period=P.period,size=Math.ceil(period);
    const phase=phaseOf(B.s,B.n,period/2);
    const w=fold(B.s,B.n,period,phase,size);
    const wsc=autocorr(w,size);
    let t2t=peak(wsc,Math.floor(period/2)-sr/50,Math.floor(period/2)+sr/50);if(t2t<0)return null;t2t=para(wsc,t2t);
    let be=period/2-t2t;
    const T=Math.round(t2t),fw=new Float64Array(size-T);for(let i=0;i<size-T;i++)fw[i]=w[i]+w[i+T];
    const win=Math.max(1,Math.round(sr/2000)),sw=smooth(fw,win,size-T);const[mx,mi]=vmax(sw,0,sw.length);if(mx<=0)return null;
    const tic=mi,toc=tic+t2t;
    /* compute_amplitude */
    const win2=Math.max(1,Math.round(sr/1000)),wx=new Float64Array(size+win2);wx.set(w);for(let i=0;i<win2;i++)wx[size+i]=w[i];
    const sm=smooth(wx,win2,size+win2);const at=j=>sm[((j%size)+size)%size];
    let nmax=0;for(const t of[tic,toc]){let j=Math.floor(t+period/8);for(let i=0;i<period/8;i++,j++)if(at(j)>nmax)nmax=at(j)}
    const[gmax]=vmax(sm,0,sm.length);let thr=Math.max(.01*gmax,1.4*nmax),amp=-1;
    while(thr<.2*gmax){const pul=[];let ok=true;
      for(const t of[toc,tic]){let j=Math.floor(t+7*period/8),i=0,m=0;
        for(;i<period/8;i++,j++)if(at(j)>thr)break;
        for(;i<period/8;i++,j++){const x=at(j);if(x>m)m=x;else break}
        if(i<period/8)pul.push(period/8-i-1);else{ok=false;break}}
      if(ok){const[toP,tiP]=pul,ta=.5/Math.sin(Math.PI*tiP/period),oa=.5/Math.sin(Math.PI*toP/period),A1=S.lift*ta,A2=S.lift*oa;
        if(A1>135&&A1<360&&A2>135&&A2<360&&Math.abs(A1-A2)<60){amp=(ta+oa)/2;be=period/2-Math.abs(toc-tic+tiP-toP);break}}
      thr*=1.4}
    return{period,sigma:P.sigma,be,amp:amp>0?amp*S.lift:null,w,phase,tic,toc,t2t,snr:gmax/Math.max(nmax,gmax*1e-3)}}
  function process(){
    let step=S.step;const ok=[];let used=-1,R=null;const tried=new Set();
    while(step>=0&&step<STEPS.length&&!tried.has(step)){tried.add(step);
      const n=Math.round(sr*STEPS[step]);if(cnt<n){step--;continue}
      const B=prepare(n),A=analyse(B,S.bphSet||0);
      if(A&&A.sigma<A.period/10000){used=step;R={A,B,n};if(step+1<STEPS.length&&!tried.has(step+1))step++;else break}
      else step--}
    if(used<0){S.step=0;S.state=S.res?'track':'listen';if(S.res&&cnt-S.resAt>sr*3){S.res=null;S.state='listen';S.events=[]}return}
    S.step=used;const{A,B,n}=R;
    const srCal=sr*(1+S.cal/86400),bph=S.bphSet||nearest(7200/(A.period/srCal));
    S.bph=bph;S.period=A.period;S.wf=A.w;S.tic=A.tic;S.toc=A.toc;
    const rate=(7200/(bph*A.period/srCal)-1)*86400;
    S.res={band:BD[band].f,rate,be:Math.abs(A.be)/sr*1000,amp:A.amp,bph,span:STEPS[used],step:used,snr:A.snr,rateErr:A.sigma/A.period*86400};S.resAt=cnt;S.state='track';
    locate(B,A,n)}
  function nearest(b){let best=PRESET[0];for(const p of PRESET)if(Math.abs(p-b)<Math.abs(best-b))best=p;return best}
  /* beat positions in the newest part of the buffer, for the paper strip: each half of the folded sound is matched
     around where its beats should be (like tg's locate_events) */
  function locate(B,A,n){
    const per=A.period,L=Math.min(Math.round(per/2),Math.round(sr*.03)),st=cnt-n;
    const tpl=[A.tic,A.toc].map(t=>{const a=new Float64Array(L);for(let i=0;i<L;i++)a[i]=A.w[(Math.round(t-sr*.004)+i+A.w.length*4)%A.w.length];return a});
    const from=S.events.length?S.events[S.events.length-1].t+per*.25:cnt-sr*2;
    const res=[];
    for(const[q,t0]of[[0,A.tic],[1,A.toc]]){
      let x=A.phase+t0-sr*.004;const k0=Math.ceil((from-st-x)/per);x+=k0*per;
      for(;x+L+sr*.006<n;x+=per){if(st+x<from)continue;const a=Math.round(x-sr*.004),b=Math.round(x+sr*.004);let bi=-1,bv=-Infinity;const sc=[];
        for(let s=a;s<=b;s++){let v=0;for(let i=0;i<L;i++)v+=tpl[q][i]*B.s[s+i];sc.push(v);if(v>bv){bv=v;bi=s}}
        const ii=bi-a,pos=(ii>0&&ii<sc.length-1)?bi+ (()=>{const y0=sc[ii-1],y1=sc[ii],y2=sc[ii+1],d=y0-2*y1+y2;return d<0?.5*(y0-y2)/d:0})():bi;
        res.push({t:st+pos+sr*.004,p:q})}}
    res.sort((a,b)=>a.t-b.t);for(const e of res)S.events.push(e);
    const keep=cnt-sr*70;while(S.events.length&&S.events[0].t<keep)S.events.shift()}
  function trace(sec){
    if(!S.res||!S.events.length)return[];const Pb=sr*3600/S.bph*(1+S.cal/86400),last=S.events[S.events.length-1];
    const E=S.events.filter(e=>e.t>=last.t-sr*sec);if(!E.length)return[];const t0=E[0].t;
    return E.map(e=>{const k=Math.round((e.t-t0)/Pb),d=e.t-t0-k*Pb;return{x:(e.t-last.t)/sr,y:-d/sr*1000,p:e.p}})}
  function scope(){if(!S.wf||!S.res)return null;const w=S.wf,size=w.length,o=x=>{const a=new Float32Array(Math.round(sr*.04));for(let i=0;i<a.length;i++){const v=w[((Math.round(x-sr*.006)+i)%size+size)%size];a[i]=Math.max(0,v)**2}return{v:a,fsd:sr}};
    const t=S.tic<S.toc?[S.tic,S.toc]:[S.toc,S.tic];return[o(t[0]),o(t[1])]} /* the scope squares back to energy so it draws like before */
  return{push,S,reset,trace,scope,fsd:sr,set(o){Object.assign(S,o)}};
}
function tgWorkerMain(){let E=null;onmessage=m=>{const d=m.data;
  if(d.init){E=TGEngine(d.init.fs);E.set(d.init.set);return}if(!E)return;
  if(d.set){E.set(d.set);if(d.reset)E.reset();return}if(d.reset){E.reset();return}
  if(d.buf){const before=E.S.lastProc;E.push(d.buf);if(E.S.lastProc!==before||d.level)postMessage({S:{state:E.S.state,bph:E.S.bph,res:E.S.res,level:E.S.level,step:E.S.step},trace:E.trace(30)})}}}
/* TG-ENGINE-END */
module.exports=TGEngine;
