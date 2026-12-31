# How the app looks: every screen, dialog, empty, error and loading state on small to large iPhones, light and dark.
# Looks for texts cut off, outside the screen, over each other or under the menu, sideways scrolling, weak contrast, tiny tap areas,
# buttons and fields without a name for VoiceOver, and things that are invisible but can still be reached.
# python3 tests/screens.py          everything (about 2 minutes)
# python3 tests/screens.py "320 light"     one size
from lib import *

SIZES = {320: (568, 20, 0), 375: (667, 20, 0), 390: (844, 47, 34), 430: (932, 59, 34)}  # width: (height, top and bottom safe area)

part = lambda x: f"[...document.querySelectorAll('#panel [data-dtab={x}]')].find(b=>b.offsetParent)?.click()"
tab = lambda x: f"document.querySelector('#tabs [data-tab=\"{x}\"]').click()"
click = lambda css: f"document.querySelector('{css}').click()"
find = lambda css, t: f"{{const q=document.querySelector('{css}');q.value='{t}';q.dispatchEvent(new Event('input',{{bubbles:true}}));if(!q.value)q.blur()}}"
EDIT, CLOSE, SPBACK = "[...document.querySelectorAll('#panel [data-edit]')].find(b=>b.offsetParent)?.click()", 'closeSheet()', "document.querySelectorAll('.spage').forEach(spClose)"
TOP, END, PEND = "document.querySelector('#scr').scrollTop=0", "document.querySelector('#scr').scrollTop=1e6", "document.querySelectorAll('#panel .pbody').forEach(e=>e.scrollTop=1e6);0"
WARN = "for(const[k,v]of Object.entries({f_paid:'abc',f_year:'3999',f_caseSize:'999',f_ref:'T120.407.11.041.0'})){const e=document.getElementById(k);if(e){e.value=v;for(const t of['input','change','blur'])e.dispatchEvent(new Event(t,{bubbles:true}))}}"
CANDS = "showCands({candidates:[{brand:'Seiko',model:'Prospex Alpinist',ref:'SPB121J1'},{brand:'Seiko',model:'Prospex Alpinist Mechanical GMT with a very long name',ref:'SPB379'},{brand:'Seiko',model:'Sarb017'}]},'photo')"
PICK = "window.mr??=Math.random;for(let v=0;v<1;v+=.01){{Math.random=()=>v;if(app.pick(1).{})break}}".format  # the draw will stop at this watch
HOLD = lambda css, n=0: [f"{{const e=document.querySelectorAll('{css}')[{n}],r=e.getBoundingClientRect(),t=new Touch({{identifier:1,target:e,clientX:r.x+r.width/2,clientY:r.y+30}});e.dispatchEvent(new TouchEvent('touchstart',{{touches:[t],changedTouches:[t],bubbles:true}}));setTimeout(()=>e.dispatchEvent(new TouchEvent('touchend',{{touches:[],changedTouches:[t],bubbles:true,cancelable:true}})),500)}}", 1000, "if(!document.querySelector('#hold.open [data-hm]'))throw new Error('the menu didn’t open')"]  # a finger rests on a watch
LET = ["document.querySelector('#hold').dispatchEvent(new Event('touchstart'));document.querySelector('#hold').click()", 450]
MONTH = '#panel .cmbv .cpane:nth-child(2) '  # the calendar on a watch's page: the month in the middle
STATES = [  # (name, steps to open it, steps to close it)
    ('home', [tab('home'), TOP], []), ('home, end', [END], [TOP]), ('home, search', [find('#hq', 'sei')], []), ('home, nothing found', [find('#hq', 'zzzz')], [find('#hq', '')]),
    ('home, backup reminder', ["document.querySelector('#notice .avno').click()", "Object.assign(app.meta,{lastBackup:1,backupSnooze:0});renderNotice()"], [click('[data-nclose=backup]')]),
    ('pick, running', [PICK('w9'), click('#pkTab'), 300], []), ('pick, very long name', [2300], []), ('pick, usual name', [PICK('w1'), click('[data-pkmore]'), 2300], []), ('pick, saved', [click('[data-pkwear]'), 400], ['Math.random=window.mr', 1900, click('#toastBtn'), 300]),
    ('collection', [tab('collection'), TOP], []), ('collection, scrolled', ["document.querySelector('#scr').scrollTop=300"], []), ('collection, end', [END], [TOP]), ('collection, prices', [click('#priceBtn')], []), ('collection, menu', [click('#viewBtn')], ['toggleMenu(false)']),
    ('collection, filter', ["document.querySelectorAll('#sfilter button')[1].click()"], ["document.querySelector('.sfclear')?.click()"]), ('collection, photos', ["document.querySelectorAll('#seg [data-view]')[1].click()"], ["document.querySelectorAll('#seg [data-view]')[0].click()"]),
    ('collection, nothing found', [find('#q', 'zzzz qqq')], [find('#q', ''), click('#priceBtn')]), ('wishlist', [tab('wishlist')], []), ('collection, list menu', [tab('collection'), click('[data-lsw]')], []), ('sold', [click('[data-golist=sold]')], []), ('sold, add menu', [click('#stats [data-add]')], []), ('from collection', [click('[data-addby=coll]'), 300], []), ('from collection, two ticked', ["[...document.querySelectorAll('[data-fctog]')].slice(0,2).forEach(x=>x.click())"], []), ('from collection, scrolled', ["document.querySelector('#panel').scrollTop=200;document.querySelector('.pbody').scrollTop=200"], [CLOSE]),
    ('wrist log', [tab('analytics'), TOP], []), ('wrist log, scrolled', ["document.querySelector('#scr').scrollTop=520"], []), ('wrist log, end', [END], [TOP]), ('wrist log, year', [click('[data-hcal=year]')], [click('[data-hcal=month]')]),
    ('timegrapher', [tab('timegrapher'), TOP], []), ('timegrapher, end', [END], [TOP]), ('timegrapher, moon', [click('[data-tgx]'), 500, END], [click('[data-tgx]'), 400, TOP]),
    ('timegrapher, table', ["{const T=app.tg;T.watch='w1';T.saved={'Dial up':{rate:3.4,amp:281,be:.3},'Dial down':{rate:-6.2,amp:275,be:.2},'Crown down':{rate:12.9,amp:244,be:.4}};tgPaintTG(true)}", "document.querySelector('#tgTable').scrollIntoView({block:'center'})"], ["{const T=app.tg;T.saved={};T.watch=null;tgPaintTG(true)}", TOP]),
    ('timegrapher, result', ["{const T=app.tg;T.snap={S:{state:'track',bph:28800,step:3,res:{rate:-12.4,amp:284,be:.24,snr:12,step:3,bph:28800}},trace:[]};T.hist=[-12,-12,-13,-12,-12,-12];tgPaintTG(true)}"], []), ('timegrapher, save to', ['tgPick()'], ['tgPickClose()']),
    ('timegrapher, guide', ["{const T=app.tg;T.snap=null;T.hist=[];tgPaintTG(true)}", click('.tgcog')], []), ('timegrapher, guide end', ["document.querySelector('#tgPage').scrollTop=1e6"], ['tgPageOpen(false)']),
    ('watch, overview', [tab('collection'), "showDetail('w1')", part('overview')], []), ('watch, overview end', [PEND], []), ('watch, specs', [part('specs')], []), ('watch, specs end', [PEND], []), ('watch, journal', [part('journal')], []), ('watch, its calendar', ["document.querySelector('#panel .pbody').scrollTop+=document.querySelector('#panel .hcal').getBoundingClientRect().top-innerHeight*.35", click(MONTH + '.hday:not(.worn):not(.future)'), 450], []),
    ('watch, a worn day', [f"document.querySelector('{MONTH}.hday.worn')||document.querySelector('#panel [data-hm=\"-1\"]').click()", 450, click(MONTH + '.hday.worn'), 700], []), ('watch, its year', [click('#panel [data-hcal=year]')], [click('#panel [data-hcal=month]')]),
    ('watch, accuracy scrolled', ["document.querySelector('#panel .acc').scrollIntoView({block:'center'})"], []), ('watch, journal end', [PEND], []),
    ('add to journal', ["void addJournal('w1')"], [click('#jCancel')]), ('service date', ["void addJournal('w1',true)"], [click('#jCancel')]), ('photo, full screen', [part('overview'), "document.querySelector('#panel').scrollTop=0", 'openPview()'], ['closePview()']),
    ('edit, overview', [EDIT, part('overview')], []), ('edit, overview end', [PEND], []), ('edit, specs', [part('specs')], []), ('edit, specs end', [PEND], []), ('edit, journal', [part('journal')], []), ('edit, warnings', [part('overview'), WARN, "document.querySelector('#panel .fwarn')?.scrollIntoView({block:'center'})"], []),
    ('discard changes', ['leaveEdit()'], [click('#cOk'), 300, CLOSE]), ('watch, long names', ["showDetail('w9')", part('overview')], [CLOSE]), ('watch, no photo', ["showDetail('w5')", part('overview')], [CLOSE]), ('wishlist watch', ["showDetail('w6')", part('overview')], []),
    ('bought', ["void markBought('w6')"], [click('#pCancel')]), ('wishlist watch, end', [PEND], [CLOSE]), ('sold watch', ["showDetail('w8')", part('overview'), PEND], [CLOSE]), ('sold question', ["void markSold('w4')"], [click('#cCancel')]),
    ('add menu', [tab('collection'), click('[data-add]')], ['addMenu()']), ('by reference', ['void askRef()'], [click('#rCancel')]), ('new watch', ['showEditor()'], []), ('new watch, looking up', ["document.querySelector('#f_brand').value='Seiko';document.querySelector('#f_model').value='Alpinist';void autoFill()"], []),
    ('new watch, which one', [CANDS], ['dropDraft();0', CLOSE]), ('compare, pick', [tab('collection'), click('#cmpTop')], []), ('compare', ["document.querySelectorAll('[data-cmptog]')[0].click()", "document.querySelectorAll('[data-cmptog]')[4].click()", click('[data-cmpgo]')], []), ('compare, end', [PEND], [CLOSE]),
    ('wrist check', [tab('home'), click('.hwlog')], []), ('wrist check, end', ["document.querySelector('#wsbody').scrollTop=1e6"], ['wsClose()']), ('recently deleted', ['showTrash()'], [CLOSE]),
    ('profile', [tab('home'), click('.hprof'), TOP], []), ('profile, scrolled', ["document.querySelector('#scr').scrollTop=430"], []), ('profile, notifications', ["Object.defineProperty(Notification,'permission',{get:()=>'granted',configurable:true});app.meta.note={wrist:1,svc:1,time:'08:00'};noteShow();document.querySelector('[data-nopen]').scrollIntoView({block:'center'})"], []), ('one notification', ["nOpen('svc')"], ['nClose()', 500]), ('one notification, off', ["nOpen('backup')"], ['nClose()', 500, "app.meta.note=undefined;noteShow()"]), ('profile, a note over it', [TOP, click('.ibtn'), 500], [click('.inote.open'), 300]), ('profile, end', [END], []), ('profile, the end with a note over it', ["[...document.querySelectorAll('.ibtn')].pop().click()", 500], ['inoteShow()', 300, TOP]), ('profile photo', ['avOpen()'], ['avClose()']), ('export', ['expMenu()'], ["document.querySelector('#xpSheet').classList.remove('open')"]),
    ('held watch', [tab('collection'), TOP, *HOLD('#grid .card')], LET), ('held watch with a photo', HOLD('#grid .card', 1), LET), ('held watch on Home', [tab('home'), TOP, *HOLD('#homeView .hcard', 1)], [*LET, click('.hprof')]),
    ('import', [click('[data-sprestore]')], []), ('import, the question', ["{const t=new DataTransfer(),i=document.querySelector('#impfile');t.items.add(new File(['{}'],'x.json'));i.files=t.files;i.dispatchEvent(new Event('change'))}"], [click('#cCancel'), SPBACK]),
    ('backup, one more tap', ["navigator.canShare=()=>true;navigator.share=async()=>{throw new DOMException('','NotAllowedError')};void exportBackup()", 500], [click('#cCancel'), 'delete navigator.canShare;delete navigator.share']),
    ('notifications after an import', ["void askConfirm('Turn notifications on?','Imported 123 watches, 456 photos and your settings. In the backup these were on: Wrist check 07:15, Service and warranty 18:30, Backup reminder 20:00. This app needs your permission for them.','Turn on',true,'Not now')"], [click('#cCancel')]), ('licences', [click('[data-splic]')], [SPBACK]), ('erase everything', ['void wipeAll()'], [click('#cCancel')]), ('message', [tab('collection'), "toast('Moved to Collection',()=>{})"], ['hideToast()']), ('new version', ["toast('A new version is ready.',()=>{},'Reload')"], ['hideToast()']),
    ('a new, empty app', ['void wipeAll()', click('#cOk'), 400, click('#cOk'), 1500, 'hideToast()', tab('home'), TOP], []), ('a new app, Collection', [tab('collection')], []), ('a new app, Wrist log', [tab('analytics')], [])]

CHECK = r"""loose=>{ /* loose: the page is scrolled under its header or a menu lies over it, so only texts of the same layer are compared */
 const W=innerWidth,H=innerHeight,out=[],de=document.documentElement,at=(x,y)=>document.elementFromPoint(x,y),memo=new Map();
 const id=e=>(e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+'.'+String(e.className.baseVal??e.className).trim().split(/\s+/).slice(0,2).join('.')).replace(/\.$/,'').slice(0,46),say=(what,e,more='')=>out.push(what+': '+id(e)+(more?' '+more:''));
 const seen=e=>{if(!e||e.nodeType!==1)return true;if(memo.has(e))return memo.get(e);const s=getComputedStyle(e),v=s.display!=='none'&&s.visibility!=='hidden'&&+s.opacity>=.06&&seen(e.parentElement);memo.set(e,v);return v};
 const layer=e=>e.closest('#vmenu,#addmenu,.inote,#toast,#dock,.phead,.hstick,.lstick,.dseg.stuck,.bar,.hbt,.confirm,.sheet,.wsheet,.tgpage')||0;
 // sideways scrolling
 for(const e of [de,document.body,...document.querySelectorAll('#scr,#sheet,#panel,.tgpage,.wsheet,.avpanel,.tgpkp,.cbox')])if(e.clientWidth&&seen(e)&&e.scrollWidth-e.clientWidth>1&&!/hidden|clip/.test(getComputedStyle(e).overflowX))say('scrolls sideways',e,'+'+(e.scrollWidth-e.clientWidth));
 // texts that are really on top: cut off, outside the screen, over each other
 const T=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while(n=w.nextNode()){const t=n.textContent.replace(/\s+/g,' ').trim(),e=n.parentElement;if(!t||!e||/^(SCRIPT|STYLE|OPTION|TITLE)$/i.test(e.tagName)||e.closest('.vh,.sr,[hidden]')||!seen(e))continue;
  const r=document.createRange();r.selectNodeContents(n);const b=r.getBoundingClientRect();if(b.width<1||b.height<1||b.bottom<0||b.top>H||b.right<-W||b.left>2*W)continue;
  let L=-1e9,T0=-1e9,R=1e9,B=1e9,dots=false,moves=false;
  for(let p=e;p&&p!==document.body;p=p.parentElement){const s=getComputedStyle(p);if(/auto|scroll/.test(s.overflowX)&&p.scrollWidth>p.clientWidth+1)moves=true;if(s.textOverflow==='ellipsis'&&/hidden|clip/.test(s.overflowX)||s.webkitLineClamp&&s.webkitLineClamp!=='none')dots=true;
   if(s.overflowX!=='visible'||s.overflowY!=='visible'||s.webkitMaskBoxImageSource&&s.webkitMaskBoxImageSource!=='none'){const q=p.getBoundingClientRect();L=Math.max(L,q.left);R=Math.min(R,q.right);T0=Math.max(T0,q.top);B=Math.min(B,q.bottom)}if(s.position==='fixed')break}
  const l=Math.max(b.left,L,0),q=Math.min(b.right,R,W),u=Math.max(b.top,T0,0),d=Math.min(b.bottom,B,H);if(q<=l||d<=u)continue;const h=at((l+q)/2,(u+d)/2);if(!h||!(h===e||e.contains(h)||h.contains(e)))continue;
  if(!moves){if(b.left<-1&&L<-1||b.right>W+1&&R>W+1)say('outside the screen',e,'"'+t.slice(0,30)+'"');else if(!dots&&(b.right>R+1.5||b.left<L-1.5))say('cut off',e,'"'+t.slice(0,30)+'" '+Math.round(Math.max(b.right-R,L-b.left))+' px')}
  T.push({e,t,l,r:q,t0:u,b:d})}
 for(let i=0;i<T.length;i++)for(let j=i+1;j<T.length;j++){const a=T[i],b=T[j];if(!a.e.closest('#pkTab')!==!b.e.closest('#pkTab'))continue;/* that button floats over the page on its own glass */if(loose&&layer(a.e)!==layer(b.e)||a.e===b.e||a.e.contains(b.e)||b.e.contains(a.e))continue;if(Math.min(a.r,b.r)-Math.max(a.l,b.l)>3&&Math.min(a.b,b.b)-Math.max(a.t0,b.t0)>4)say('over each other',a.e,'"'+a.t.slice(0,18)+'" and '+id(b.e)+' "'+b.t.slice(0,18)+'"')}
 // a card as wide as the page: boxes and pictures in it are equally far from all its four sides (owner, Dec 29 2026: 16px); lists have rows, a side where letters or an icon stand closer isn't measured
 const alpha=c=>{const m=/rgba?\(([^)]+)\)/.exec(c);if(!m)return /transparent/.test(c)?0:1;const p=m[1].split(/[ ,/]+/).map(parseFloat);return p.length<4?1:p[3]};
 for(const c of document.querySelectorAll('.hbox,.acc,.notice,.pcard,.tgcard,.tggc,.wscard,.tgpkr,.bub>div,.anpage>div,.panel .pbody>div')){const s=getComputedStyle(c),r=c.getBoundingClientRect();if(!r.height||r.bottom<0||r.top>H||r.width<W-90||alpha(s.backgroundColor)<.5||s.webkitMaskBoxImageSource==='none'&&parseFloat(s.borderTopLeftRadius)<18||c.matches('.form,.jlist,.cpick,dl')||!seen(c))continue;
  const m={l:[1e9,0],r:[1e9,0],t:[1e9,0],b:[1e9,0]},add=(q,e,box)=>{let l=q.left,t=q.top,R=q.right,b=q.bottom;for(let p=e;p&&p!==c;p=p.parentElement)if((p!==e||!box)&&getComputedStyle(p).overflowX!=='visible'){const y=p.getBoundingClientRect();l=Math.max(l,y.left);t=Math.max(t,y.top);R=Math.min(R,y.right);b=Math.min(b,y.bottom)}if(R-l<2||b-t<2)return;
   for(const[k,v]of[['l',l-r.left],['r',r.right-R],['t',t-r.top],['b',r.bottom-b]])if(v<m[k][0]-.3)m[k]=[v,box,e]};
  const x=document.createTreeWalker(c,NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT);let n;while(n=x.nextNode()){if(n.nodeType===3){const p=n.parentElement;if(!n.textContent.trim()||!seen(p)||p.closest('svg,option,.vh,.sr'))continue;const g=document.createRange();g.selectNodeContents(n);const f=parseFloat(getComputedStyle(p).fontSize);for(const q of g.getClientRects()){const y=(q.top+q.bottom)/2;add({left:q.left,right:q.right,top:y-f*.36,bottom:y+f*.36},p,0)}continue}
   if(!seen(n)||n.parentElement.closest('svg'))continue;if(n.tagName==='svg'){add(n.getBoundingClientRect(),n,0);continue}const z=getComputedStyle(n),row=n.closest('.jrow'),q=n.getBoundingClientRect();if(n.tagName==='IMG'||alpha(z.backgroundColor)>.02&&!(q.width>r.width-3)&&!n.matches('.jin'))add(q,n,row&&c.contains(row)?0:1)}
  const v=Object.entries(m).filter(([,a])=>a[1]&&a[0]<60),a=v.map(([,a])=>a[0]);if(v.length>1&&Math.max(...a)-Math.min(...a)>1)say('uneven margins',c,v.map(([k,a])=>({l:'left',r:'right',t:'top',b:'bottom'}[k]+' '+a[0].toFixed(1))).join(', '))}
 // a page at rest: the blurred band of its top bar ends above the first thing on it (owner, Dec 29 2026: it cut the top off a watch's photo)
 {const h=document.querySelector('.sheet.open .panel>.phead'),b=h&&h.parentElement.querySelector('.pbody'),z=h&&getComputedStyle(h,'::before');if(b&&b.scrollTop<=0&&seen(h)&&z.content!=='none'&&+z.opacity>.05){const end=h.getBoundingClientRect().bottom-parseFloat(z.bottom);
  for(const e of b.querySelectorAll('img,svg,canvas,button,.pic,.hbox,.jlist,.form,.dtile'))if(seen(e)&&!e.parentElement.closest('svg')){const t=e.getBoundingClientRect().top;if(t<end-.4){say('under the top bar',e,'by '+(end-t).toFixed(1));break}}}}
 // the end of a page isn't under the menu
 const scr=document.querySelector('#scr'),bar=document.querySelector('#tabs');
 if(seen(bar)&&!document.querySelector('.sheet.open,.wsheet.open,.tgpage.open')&&scr.scrollHeight>scr.clientHeight+4&&scr.scrollTop+scr.clientHeight>=scr.scrollHeight-2){const y=bar.getBoundingClientRect().top,x=T.filter(x=>scr.contains(x.e)).sort((a,b)=>b.b-a.b)[0];if(x&&x.b>y+1)say('under the menu',x.e,'"'+x.t.slice(0,30)+'"')}
 // contrast of texts (WCAG AA) against the plain colours under them
 const cv=document.createElement('canvas');cv.width=cv.height=1;const g=cv.getContext('2d',{willReadFrequently:true}),px=c=>{g.clearRect(0,0,1,1);g.fillStyle='#000';g.fillStyle=c;g.fillRect(0,0,1,1);const d=g.getImageData(0,0,1,1).data;return[d[0],d[1],d[2],d[3]/255]},over=(f,b)=>[0,1,2].map(i=>f[i]*f[3]+b[i]*(1-f[3])).concat(1),lum=c=>{const f=c.slice(0,3).map(v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4);return .2126*f[0]+.7152*f[1]+.0722*f[2]};
 for(const{e,t}of T){if(e.closest('svg,[disabled],[aria-disabled=true]'))continue;const s=getComputedStyle(e),st=[];for(let p=e;p;p=p.parentElement){const c=px(getComputedStyle(p).backgroundColor);if(c[3]>0)st.push(c);if(c[3]>=1)break}
  let bg=st.length&&st[st.length-1][3]>=1?st.pop():px(getComputedStyle(document.body).backgroundColor);while(st.length)bg=over(st.pop(),bg);const a=lum(over(px(s.color),bg)),b=lum(bg),c=(Math.max(a,b)+.05)/(Math.min(a,b)+.05),fs=parseFloat(s.fontSize),big=fs>=24||fs>=18.66&&+s.fontWeight>=700;if(c<(big?3:4.5)-.01)say('weak contrast',e,c.toFixed(2)+' "'+t.slice(0,24)+'"')}
 // every button is one of the kinds of docs/design.md "Buttons" (owner, Dec 29 2026: as few kinds and sizes as possible)
 {const bh=Math.min((W-96)/7,48),cal=Math.min((W-100)/7,49),near=(a,...v)=>v.some(b=>Math.abs(a-b)<.6),KINDS=[
   ['.haddw,.ladd,.tgrun,.tgsave,.tgcheck,.tgxb,.bkbtn,.wtmore,.jadd,.cchg,.tgclear,.clink,.pgdel,.wact,.delwatch,.avgrp button,.tacts button,.nbtns button,.cbtns button,.dseg button,.cgo',[64,bh,cal],'17px 600','26px'],
   ['.sfilter button,.wtchips button,.stchip,.wyrs button,.jtypes button',[30],'15px 600',''],
   ['.lsort,.cnav,.wsplus',[bh,cal],'','26px'],['.pkgo',[bh],'17px 600',''],['.pkno',[bh],'',''],
   ['.editbtn,.cambar [data-camlib]',[bh],'17px 600',''],['.back,.cmpbtn,.hacts button,.morebtn,.pvx,.cambar [data-camclose]',[bh],'','']],
  REST='.ibtn,.jdel,.cseg button,.seg button,.tabs button,.lens *,.card,.ghost-card,.hcard,.pcard,.stat,.prow,.wsrow,.cprow,.tgpkr,.svcr,.hbar,.dprow,.hday,.cym,.wsday,.pt,.cands [data-cand],.lsw,.hsh,.vmenu button,.addmenu button,.nrow,.form button,.avtxt,.wsdone,.tgpkh button,.pgsel,#toastBtn,.ejchk,.wsx,.pcpen,.pcav,.sw,.wcol button,.shutter,.avcbar button,.pkx,.wsback';
  for(const b of document.querySelectorAll('button')){if(!seen(b)||b.closest('.lens'))continue;const k=KINDS.find(k=>b.matches(k[0])),c=getComputedStyle(b),h=b.offsetHeight&&b.getBoundingClientRect().height,t=(b.getAttribute('aria-label')||b.textContent).trim().slice(0,20);
   if(!k){if(!b.matches(REST))say('button of no kind',b,'"'+t+'"');continue}
   if(!near(h,...k[1])&&c.transform==='none'&&!(W<375&&b.matches('.ladd'))/* as high as the price beside it, two lines on the narrowest phone */)say('button of another height',b,h.toFixed(1)+' "'+t+'"');
   if(k[2]&&W>=375&&!b.style.fontSize&&c.fontSize+' '+c.fontWeight!==k[2])say('button with another font',b,c.fontSize+' '+c.fontWeight+' "'+t+'"');
   if(k[3]&&c.webkitMaskBoxImageWidth!==k[3])say('button of another shape',b,'"'+t+'"')}}
 // tap areas, names for VoiceOver, invisible but reachable
 const same=(b,x,y)=>{const h=at(x,y);return h&&(h===b||b.contains(h)||h.tagName==='LABEL'&&h.contains(b))},name=e=>(e.getAttribute('aria-label')||e.getAttribute('title')||document.getElementById(e.getAttribute('aria-labelledby')||'-')?.textContent||(e.labels?[...e.labels].map(x=>[...x.childNodes].filter(c=>c!==e).map(c=>c.textContent).join(' ')).join(' '):'')||(/^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName)?'':e.innerText||e.textContent)||'').trim();
 for(const b of document.querySelectorAll('button,a[href],input:not([type=hidden]):not([type=file]),select,textarea,summary,[role=button],[role=switch],[role=radio],[tabindex]:not([tabindex="-1"])')){
  const r=b.getBoundingClientRect();if(!r.width||!r.height||b.closest('[inert],[aria-hidden=true],[hidden]')||b.disabled)continue;const s=getComputedStyle(b);if(s.visibility==='hidden')continue;
  if(!seen(b)){if(b.tabIndex>=0&&b.checkVisibility()&&!b.closest('.dfield')/* the date is shown by the text under its field */)say('invisible but reachable',b,'"'+name(b).slice(0,20)+'"');continue}if(!name(b))say('no name',b,(b.parentElement.id||b.parentElement.className||'').toString().slice(0,30));
  const x=r.left+r.width/2,y=r.top+r.height/2;if(x<0||x>W||y<0||y>H||!same(b,x,y))continue;const go=(dx,dy)=>{let k=0;while(k<30&&same(b,x+dx*(k+1),y+dy*(k+1)))k++;return k},l=go(-1,0),q=go(1,0),u=go(0,-1),d=go(0,1),ww=l+q+1,hh=u+d+1;
  /* partly under a header or a menu is fine, so is a number at the edge of a wheel */if((ww<30||hh<30)&&!b.closest('.wcol')&&y-u>2&&y+d<H-2&&x-l>2&&x+q<W-2/* a chip cut by the screen's edge in a row that scrolls */&&!([[x-l-2,y],[x+q+2,y],[x,y-u-2],[x,y+d+2]].some(([i,j])=>{const k=at(i,j);return k&&layer(k)!==layer(b)})))say('small tap area',b,ww+'x'+hh+' "'+name(b).slice(0,20)+'"')}
 return[...new Set(out)]}"""


def look(p, ok, w, scheme):
    b, s, d = launch(p), Site(), box(); d['watches'][1]['warranty'] = day(20); d['watches'][0]['tg'] += [dict(at='2025-12-20T10:00:00Z', rate=-7.5, amp=270, be=.4, pos='Dial up'), dict(at='2026-05-05T10:00:00Z', rate=9.1, amp=262, be=.4, pos='Dial up')]; h, top, bottom = SIZES[w]; a = App(b, s, d, w=w, h=h, scheme=scheme, safe=(top, bottom), specs=lambda q: None if q.get('brand') else {'ok': False, 'error': 'empty'})
    # the iPhone's own font isn't available here; Inter is about as wide (a little wider), so a text that fits with it fits on the phone too
    a.pg.add_style_tag(content='*,*::before,*::after{animation-duration:0s!important;animation-delay:0s!important;transition:none!important}body,h1,h2,h3,button,input,select,textarea{font-family:Inter,monospace!important}'); all_ = {}
    wide = "f=>{const c=document.createElement('canvas').getContext('2d');c.font='40px '+f;return c.measureText('Will it fit?').width}"
    if a.js(wide, 'Inter,monospace') == a.js(wide, 'monospace'): raise AssertionError('install the Inter font first (sudo apt-get install fonts-inter)')
    def step(x):
        if isinstance(x, int): return a.wait(x)
        try: a.js(x)
        except Exception as e: raise AssertionError(f'{name}: {x[:60]}: {" ".join(str(e).split())[:140]}')
        a.wait(110)
    for name, steps, back in STATES:
        for x in steps: step(x)
        a.wait(260)
        for x in a.js(CHECK, any(k in name for k in ('end', 'scrolled', 'menu', 'message', 'new version', 'table', 'warnings', 'notifications', 'note over'))): all_.setdefault(x, []).append(name)
        for x in back: step(x)
        ok.n += 1
    for x, where in all_.items(): ok(x, False, 'on: ' + ', '.join(where[:4]) + (f' and {len(where) - 4} more' if len(where) > 4 else ''))
    c = a.js("[[...document.querySelectorAll('meta[name=theme-color]')].find(m=>matchMedia(m.media).matches)?.content,getComputedStyle(document.body).backgroundColor]"); want = {'light': ['#f2f2f7', 'rgb(242, 242, 247)'], 'dark': ['#000000', 'rgb(0, 0, 0)']}[scheme]
    ok('the phone’s top bar has the colour of the page', c == want, c); ok('no errors', not a.errors, a.errors)


JOBS = [(look, (w, m)) for w, m in ((320, 'light'), (430, 'dark'), (390, 'dark'), (390, 'light'), (375, 'light'), (430, 'light'))]  # the owner's iPhone: 430 px wide, dark
if __name__ == '__main__': run('screens', JOBS)
