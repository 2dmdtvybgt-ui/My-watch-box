// Synthetic watch: known rate, beat error, amplitude; checks what the engine measures.
const TGEngine = require('./tg-engine.js');
function rnd(seed){let s=seed>>>0;return()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296}}
function synth({fs=48000,bph=28800,rate=0,be=0,amp=280,lift=52,sec=40,noise=0.01,hum=0.05,seed=1,clockPpm=0,jitter=0.00005,weak=1}){
  const r=rnd(seed),n=Math.round(fs*sec),x=new Float32Array(n);
  const Pb=3600/bph/(1+rate/86400); // true beat period (s)
  const T=2*3600/bph, tp=T/Math.PI*Math.asin(lift/(2*amp)); // pulse time
  const fsTrue=fs*(1+clockPpm*1e-6); // phone sample clock error
  const burst=(t0,a,f,dec)=>{const i0=Math.floor(t0*fsTrue);for(let i=Math.max(0,i0);i<Math.min(n,i0+Math.round(fs*dec*8));i++){const t=(i-t0*fsTrue)/fsTrue;if(t<0)continue;x[i]+=a*Math.exp(-t/dec)*Math.sin(2*Math.PI*f*t+r()*0.3)*(0.6+0.8*r())}};
  for(let k=0,t=0.05;t<sec;k++,t=0.05+k*Pb){
    const tk=t+(k&1?be/1000:0)+(r()-.5)*2*jitter;
    const g=0.7+0.6*r();
    burst(tk,0.25*g*weak,4200,0.0004);            // unlock
    burst(tk+0.0018,1.0*g*weak,5200,0.0005);      // impulse
    burst(tk+tp,0.6*g*weak,3800,0.0006);          // drop
  }
  for(let i=0;i<n;i++)x[i]+=noise*(r()*2-1)+hum*Math.sin(2*Math.PI*50*i/fs);
  return x;
}
function run(opt,set={}){
  const fs=opt.fs||48000,e=TGEngine(fs);e.set({lift:opt.lift||52,avg:set.avg||20,bphSet:set.bph||0,cal:set.cal||0});
  const x=synth(opt);let firstAt=null;
  for(let i=0;i<x.length;i+=2048){e.push(x.subarray(i,i+2048));if(!firstAt&&e.S.res)firstAt=i/fs}
  return {res:e.S.res,state:e.S.state,bph:e.S.bph,first:firstAt,snr:e.S.snr};
}
const cases=[
  {name:'28800 +5 s/d be0.6 A280',o:{rate:5,be:0.6,amp:280}},
  {name:'21600 -12 s/d be0.2 A250',o:{bph:21600,rate:-12,be:0.2,amp:250}},
  {name:'18000 +30 s/d be1.5 A220',o:{bph:18000,rate:30,be:1.5,amp:220}},
  {name:'36000 0 s/d be0.1 A300',o:{bph:36000,rate:0,be:0.1,amp:300}},
  {name:'25200 +2 be0.4 A270 noisy',o:{bph:25200,rate:2,be:0.4,amp:270,noise:0.08}},
  {name:'28800 -3 be0.3 A180 lift53',o:{rate:-3,be:0.3,amp:180,lift:53}},
  {name:'19800 +8 be0.8 A240',o:{bph:19800,rate:8,be:0.8,amp:240}},
  {name:'28800 +1 be0.2 A290 weak',o:{rate:1,be:0.2,amp:290,weak:0.15,noise:0.02}},
  {name:'28800 phone +20ppm (1.73 s/d)',o:{rate:0,be:0.3,amp:280,clockPpm:20}},
];
for(const c of cases){const r=run(c.o);const R=r.res;
  console.log(c.name.padEnd(32),'bph',r.bph,'first',r.first&&r.first.toFixed(1)+'s',R?`rate ${R.rate.toFixed(2)}±${R.rateErr.toFixed(2)} be ${R.be.toFixed(2)} amp ${R.amp?R.amp.toFixed(0):'-'} n ${R.n}`:'NO RESULT '+r.state+' snr '+(r.snr||0).toFixed(1));}
// noise only: should never lock
{const fs=48000,e=TGEngine(fs);const r=rnd(5);const x=new Float32Array(fs*15);for(let i=0;i<x.length;i++)x[i]=0.05*(r()*2-1)+0.1*Math.sin(2*Math.PI*50*i/fs);for(let i=0;i<x.length;i+=2048)e.push(x.subarray(i,i+2048));console.log('noise only: state',e.S.state,'res',!!e.S.res);}
// quartz calibration: 3600 bph single tick per second
{const r=run({bph:3600,rate:0,be:0,amp:280,sec:70,clockPpm:-15},{bph:3600,avg:60});console.log('quartz 3600, phone -15ppm (expect -1.30):',r.res&&r.res.rate.toFixed(2),r.state);}
