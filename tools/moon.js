/* Moon phases after Jean Meeus, Astronomical Algorithms (2nd ed.), ch. 47-49.
   Phase event times are accurate to about a minute; illumination to well under 1 %.
   Kept in sync with the copy in beta/index.html (between MOON-START and MOON-END). */
/* MOON-START */
const MOON=(()=>{
  const R=Math.PI/180,S=x=>Math.sin(x*R),C=x=>Math.cos(x*R);
  /* JDE (TT) of the phase q (0 new, .25 first quarter, .5 full, .75 last quarter) for lunation k (integer) */
  function phaseJDE(k,q){
    k+=q;const T=k/1236.85,T2=T*T,T3=T2*T,T4=T3*T;
    let jde=2451550.09766+29.530588861*k+0.00015437*T2-0.000000150*T3+0.00000000073*T4;
    const E=1-0.002516*T-0.0000074*T2,E2=E*E;
    const M=2.5534+29.10535670*k-0.0000014*T2-0.00000011*T3;
    const Mp=201.5643+385.81693528*k+0.0107582*T2+0.00001238*T3-0.000000058*T4;
    const F=160.7108+390.67050284*k-0.0016118*T2-0.00000227*T3+0.000000011*T4;
    const O=124.7746-1.56375588*k+0.0020672*T2+0.00000215*T3;
    let c;
    if(q===0||q===.5){const n=q===0;
      c=(n?-0.40720:-0.40614)*S(Mp)+(n?0.17241:0.17302)*E*S(M)+(n?0.01608:0.01614)*S(2*Mp)+(n?0.01039:0.01043)*S(2*F)
       +(n?0.00739:0.00734)*E*S(Mp-M)-(n?0.00514:0.00515)*E*S(Mp+M)+(n?0.00208:0.00209)*E2*S(2*M)-0.00111*S(Mp-2*F)
       -0.00057*S(Mp+2*F)+0.00056*E*S(2*Mp+M)-0.00042*S(3*Mp)+0.00042*E*S(M+2*F)+0.00038*E*S(M-2*F)-0.00024*E*S(2*Mp-M)
       -0.00017*S(O)-0.00007*S(Mp+2*M)+0.00004*S(2*Mp-2*F)+0.00004*S(3*M)+0.00003*S(Mp+M-2*F)+0.00003*S(2*Mp+2*F)
       -0.00003*S(Mp+M+2*F)+0.00003*S(Mp-M+2*F)-0.00002*S(Mp-M-2*F)-0.00002*S(3*Mp+M)+0.00002*S(4*Mp)}
    else{
      c=-0.62801*S(Mp)+0.17172*E*S(M)-0.01183*E*S(Mp+M)+0.00862*S(2*Mp)+0.00804*S(2*F)+0.00454*E*S(Mp-M)+0.00204*E2*S(2*M)
       -0.00180*S(Mp-2*F)-0.00070*S(Mp+2*F)-0.00040*S(3*Mp)-0.00034*E*S(2*Mp-M)+0.00032*E*S(M+2*F)+0.00032*E*S(M-2*F)
       -0.00028*E2*S(Mp+2*M)+0.00027*E*S(2*Mp+M)-0.00017*S(O)-0.00005*S(Mp-M-2*F)+0.00004*S(2*Mp+2*F)-0.00004*S(Mp+M+2*F)
       +0.00004*S(Mp-2*M)+0.00003*S(Mp+M-2*F)+0.00003*S(3*M)+0.00002*S(2*Mp-2*F)+0.00002*S(Mp-M+2*F)-0.00002*S(3*Mp+M);
      const W=0.00306-0.00038*E*C(M)+0.00026*C(Mp)-0.00002*C(Mp-M)+0.00002*C(Mp+M)+0.00002*C(2*F);
      c+=q===.25?W:-W}
    const A=[[299.77,0.107408,-0.009173,325],[251.88,0.016321,0,165],[251.83,26.651886,0,164],[349.42,36.412478,0,126],
      [84.66,18.206239,0,110],[141.74,53.303771,0,62],[207.14,2.453732,0,60],[154.84,7.306860,0,56],[34.52,27.261239,0,47],
      [207.19,0.121824,0,42],[291.34,1.844379,0,40],[161.72,24.198154,0,37],[239.56,25.513099,0,35],[331.55,3.592518,0,23]];
    let a=0;for(const [x,y,z,w] of A)a+=w*1e-6*S(x+y*k+z*T2);
    return jde+c+a}
  /* ΔT = TT − UT, Espenak & Meeus polynomial for 2005–2050 (about 69 s in 2026) */
  const dT=y=>{const t=y-2000;return 62.92+0.32217*t+0.005589*t*t};
  const jdeToDate=j=>{const ms=(j-2440587.5)*864e5;const y=new Date(ms).getUTCFullYear();return new Date(ms-dT(y)*1000)};
  const dateToK=d=>(d.getUTCFullYear()+(d-Date.UTC(d.getUTCFullYear(),0,1))/(365.2425*864e5)-2000)*12.3685;
  /* all phase events around a date, sorted */
  function events(d){const k0=Math.floor(dateToK(d)),out=[];
    for(let k=k0-2;k<=k0+2;k++)for(const q of[0,.25,.5,.75])out.push({q,at:jdeToDate(phaseJDE(k,q))});
    return out.sort((a,b)=>a.at-b.at)}
  /* illuminated fraction, Meeus ch. 48 (low precision) */
  function illum(d){const T=((d-Date.UTC(2000,0,1,12))/864e5+dT(d.getUTCFullYear())/86400)/36525;
    const D=297.8501921+445267.1114034*T-0.0018819*T*T,M=357.5291092+35999.0502909*T-0.0001536*T*T,
      Mp=134.9633964+477198.8675055*T+0.0087414*T*T;
    const i=180-D-6.289*S(Mp)+2.100*S(M)-1.274*S(2*D-Mp)-0.658*S(2*D)-0.214*S(2*Mp)-0.110*S(D);
    return (1+C(i))/2}
  const NAMES={0:'New Moon',.25:'First Quarter',.5:'Full Moon',.75:'Last Quarter'};
  const BETWEEN={0:'Waxing Crescent',.25:'Waxing Gibbous',.5:'Waning Gibbous',.75:'Waning Crescent'};
  const sameDay=(a,b)=>a.getFullYear()===b.getFullYear()&&a.getMonth()===b.getMonth()&&a.getDate()===b.getDate();
  /* the phase for a moment, named like the US Naval Observatory: a principal phase on the local calendar day of the event */
  function now(d=new Date()){const ev=events(d);
    const today=ev.find(e=>sameDay(e.at,d)),last=ev.filter(e=>e.at<=d).pop(),nextFull=ev.find(e=>e.q===.5&&e.at>d);
    const waxing=last.q===0||last.q===.25;
    return {name:today?NAMES[today.q]:BETWEEN[last.q],illum:illum(d),waxing,nextFull:nextFull.at,events:ev}}
  return {now,events,illum,phaseJDE}})();
/* MOON-END */
if(typeof module!=='undefined')module.exports=MOON;
