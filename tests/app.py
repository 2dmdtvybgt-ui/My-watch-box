# How the app works: backups, dates, lookups, photos, the question after a service, opening without internet, everyday taps, the Timegrapher.
# python3 tests/app.py            everything (about 2 minutes)
# python3 tests/app.py lookup     only the tests with „lookup“ in their name
import array, json, math, random, re, tempfile, wave, zoneinfo
from lib import *

TICK = "document.querySelector('[data-save]').click()"
VALUES = "['brand','model','ref','caliber','caseSize','jewels'].map(k=>k+'='+(document.getElementById('f_'+k)?.value??'')).join(' ')"
photos = lambda w: w.get('photos') or ([w['photo']] if w.get('photo') else [])


def plain(d):
    """a backup without the photos' names, which are new in every phone"""
    p = d.get('photos') or {}
    return {w['id']: {k: [p.get(x) for x in v] if k == 'photos' else p.get(v) if k in ('photo', 'photoOrig', 'photoClean') else v for k, v in w.items()} for w in d['watches']}


def backup(p, ok):
    b, s = launch(p), Site(); a = App(b, s, box()); a.js("wristCheck('w5')"); a.wait(200); a.js("write('w2',{...app.watches.find(w=>w.id==='w2'),id:undefined,notes:'žluťoučký kůň “quotes” <b>&amp;</b> 時計'})"); a.wait(300)
    def save(a):
        with a.pg.expect_download() as d: a.js('void exportBackup()')
        return json.loads(open(d.value.path(), encoding='utf-8').read())
    one = save(a); ok('the backup holds everything', len(one['watches']) == 10 and len(one['photos']) == 6 and one['prefs'].get('name') == 'Test', (len(one['watches']), len(one['photos'])))
    c = App(b, s, one); two = save(c); x, y = plain(one), plain(two)
    ok('restored on another phone: the same watches', set(x) == set(y))
    for i in x:
        diff = [k for k in set(x[i]) | set(y.get(i, {})) if x[i].get(k) != y.get(i, {}).get(k)]; ok(f'{i}: nothing lost or changed', not diff, diff)
    ok('settings', all(two['prefs'].get(k) == one['prefs'].get(k) for k in ('name', 'accent', 'currency')), two['prefs']); ok('no errors', not a.errors + c.errors, a.errors + c.errors)


# a made-up notification centre of the phone: permission, delivery addresses
PUSH = """(()=>{const G=()=>JSON.parse(localStorage.fake||'null'),mk=x=>x&&({endpoint:x,toJSON:()=>({endpoint:x,keys:{p256dh:'P',auth:'A'}}),unsubscribe:async()=>{localStorage.fake='null';return true}});
  if(!window.PushManager)return;PushManager.prototype.getSubscription=async()=>mk(G());PushManager.prototype.subscribe=async o=>{window.asked=o;localStorage.fake=JSON.stringify('https://web.push.apple.com/s'+(localStorage.n=+(localStorage.n||0)+1));return mk(G())};
  window.perm='default';Object.defineProperty(Notification,'permission',{get:()=>localStorage.perm||'default'});Notification.requestPermission=async()=>localStorage.perm=window.allow===false?'denied':'granted'})()"""
# all the app keeps in the phone; photos by their content, their names are new in every phone
ALL = """async()=>{const db=await new Promise(r=>{const q=indexedDB.open('watchbox');q.onsuccess=()=>r(q.result)}),out={ls:{...localStorage},stores:[...db.objectStoreNames]};
  for(const s of out.stores){out[s]={};const rows=await new Promise(r=>{const o=[],c=db.transaction(s).objectStore(s).openCursor();c.onsuccess=()=>{const x=c.result;if(!x)return r(o);o.push([x.key,x.value]);x.continue()}});
    for(const[k,v]of rows)out[s][k]=v instanceof Blob?v.type+' '+[...new Uint8Array(await crypto.subtle.digest('SHA-256',await v.arrayBuffer()))].join():v}
  db.close();return out}"""


def everything(p, ok):
    """one file holds all the app remembers and one tap brings it into a new app (owner, Dec 31 2026)"""
    used = {k: set(re.findall(r, SOURCE)) for k, r in dict(prefs=r'\bprefs\.([a-z]\w*)', meta=r'\bMETA\.([a-z]\w*)', kv=r"IDB\.(?:get|put|del)\('kv','(\w+)'", ls=r"localStorage\.\w+Item\('([\w-]+)'").items()}
    ok('something new the app remembers: put it into the backup too (exportBackup, importAll) and then here', used == dict(prefs={'currency', 'weekStart', 'accent', 'meetup', 'pick', 'tgBph', 'tgLift', 'name', 'avatar'}, meta={'war', 'svcAsked', 'pick', 'note', 'lastBackup', 'backupCount', 'backupSnooze'}, kv={'prefs', 'meta', 'drafts', 'rates', 'notes', 'pushAt', 'open'}, ls={'wb-accent'}), used)
    b, s = launch(p), Site(); s.html = s.html.replace("&&location.protocol==='https:'", ''); size = dict(w=430, h=932, scheme='dark', safe=(59, 34))
    def phone(): a = App(b, s, open_=False, **size); a.pg.add_init_script(PUSH + ";Object.defineProperty(navigator,'standalone',{get:()=>true})"); a.go(); return a
    a = phone(); a.js("localStorage.perm='granted'"); a.restore(box())
    a.js("""async av=>{Object.assign(app.prefs,{accent:'purple',meetup:true,weekStart:0,tgBph:21600,tgLift:49,pick:false,name:'Tester',avatar:av});await app.kv('prefs',{...app.prefs});const T=new Date().toISOString().slice(0,10);
      Object.assign(app.meta,{war:{w1:{d:'2030-03-14',n:30}},svcAsked:{e1:T},pick:{hid:T},lastBackup:17e11,backupCount:3,note:{wrist:1,svc:1,hm:{wrist:'07:15',svc:'18:30',backup:'20:00'},since:1}});await app.kv('meta',{...app.meta});
      const db=await new Promise(r=>{const q=indexedDB.open('watchbox');q.onsuccess=()=>r(q.result)}),photo=async n=>{const c=document.createElement('canvas');c.width=c.height=50;const g=c.getContext('2d');g.fillStyle=n==='A'?'#c22':'#2c2';g.fillRect(0,0,50,50);const x=await new Promise(r=>c.toBlob(r,'image/jpeg'));await new Promise(r=>{const t=db.transaction('photos','readwrite');t.objectStore('photos').put(x,'draft'+n);t.oncomplete=r});return 'draft'+n},one=await photo('A'),two=await photo('BB'),{id,...w2}=app.watches.find(w=>w.id==='w2');db.close();
      await app.kv('drafts',{new:{o:{status:'collection',brand:'Draft',model:'New one',photos:[one],photo:one},base:'',at:Date.now(),auto:true},w2:{o:{...w2,model:'DS Action, edited',photos:[...w2.photos,two]},base:w2.updated||'',at:Date.now(),auto:false}});await app.kv('rates',{rates:{EUR:1,CZK:25},date:'2026-12-30',at:Date.now()})}""", data_url(png(60, 60, (200, 30, 30))))
    a.pg.reload(); a.wait(1300); one = a.js(ALL)
    # saving: a big backup takes longer than a tap counts, so the phone refuses the share sheet once; the sheet gets the file alone (a title would be saved as a second file)
    a.js("window.shared=[];navigator.canShare=()=>true;navigator.share=async x=>{shared.push(x);if(shared.length===1)throw new DOMException('late','NotAllowedError')};0"); a.tap('.hprof'); a.wait(500); a.tap('#settingsView .bkbtn'); a.wait(600)
    ok('one more tap when it took long', a.text('#cTitle') == 'Your backup is ready' and a.seen('#confirm .cbox'), a.text('#cTitle')); a.tap('#cOk'); a.wait(500); r = a.js("shared.map(x=>Object.keys(x).join()+x.files.length+x.files[0].name.replace(/\\d/g,'0'))"); ok('one file and nothing beside it', r == ['files1watch-quarter-backup-0000-00-00.json'] * 2, r)
    ok('  says what is in it', a.toast() == 'Saved in one file: 9 watches, 8 photos and your settings' and a.text('.lastb') == 'Today', (a.toast(), a.text('.lastb'))); file = a.js('shared[1].files[0].text()'); ok('  no delivery address of this phone', 'push.apple' not in file and '"key"' not in file)
    def choose(a, css, text=file):
        with a.pg.expect_file_chooser() as f: a.tap(css)
        f.value.set_files(dict(name='b.json', mimeType='application/json', buffer=text.encode())); a.wait(700)
    # a new app: Import backup on Home, the file, everything is there
    c = phone(); ok('a new app offers the import', 'Already have a backup?' in c.text('#notice')); choose(c, '#notice [data-import]'); c.until("document.querySelector('#confirm.open')"); c.wait(300)
    ok('no question before, only about notifications after', c.text('#cTitle') == 'Turn notifications on?' and c.text('#cMsg').startswith('Imported 9 watches, 8 photos and your settings. In the backup these were on: Wrist check 7:15, Service and warranty 18:30.') and c.seen('#confirm .cbox'), c.text('#cMsg'))
    c.phoned.clear(); c.tap('#cOk'); c.wait(1200); note = c.js('app.meta.note'); ok('  one tap turns them on at the same times', note.get('wrist') == note.get('svc') == 1 and not note.get('backup') and note['hm'] == {'wrist': '07:15', 'svc': '18:30', 'backup': '20:00'} and c.phoned[-1]['times'], (note, c.phoned)); two = c.js(ALL)
    def same(d):
        name = lambda x: d['photos'].get(x, 'lost ' + str(x)); w = lambda o: {k: [name(x) for x in v] if k == 'photos' else name(v) if k == 'photo' and v else v for k, v in o.items()}; m = d['kv']['meta']
        return dict(watches={k: w(v) for k, v in d['watches'].items()}, photos=sorted(d['photos'].values()), prefs=d['kv']['prefs'], accent=d['ls']['wb-accent'], drafts={k: {**v, 'o': w(v['o'])} for k, v in d['kv']['drafts'].items()}, rates=d['kv']['rates'], meta={k: m.get(k) for k in ('war', 'svcAsked', 'pick')}, note={k: m['note'].get(k) for k in ('wrist', 'svc', 'backup', 'hm')}, stores=d['stores'])
    x, y = same(one), same(two); ok('ten watches with their photos, nine settings', len(x['watches']) == 10 and len(x['photos']) == 8 and len(x['prefs']) == 9, (len(x['watches']), len(x['photos']), list(x['prefs'])))
    for k in x: ok(f'the same in the new app: {k}', x[k] == y[k], [(i, str(x[k].get(i))[:90], str(y[k].get(i))[:90]) for i in {**x[k], **y[k]} if x[k].get(i) != y[k].get(i)] if isinstance(x[k], dict) else (x[k], y[k]))
    ok('the file is the last backup, no reminder', c.js("app.meta.backupCount===10&&Date.now()-app.meta.lastBackup<9e5")); c.pg.reload(); c.wait(1300); ok('after reopening: the unfinished watch is offered', c.toast() == 'You started adding Draft New one.' and c.text('#notice') == '', (c.toast(), c.text('#notice')))
    # in an app with watches: Profile, Import; the question and the results can be seen
    c.tap('.hprof'); c.wait(500); c.tap('[data-sprestore]'); c.wait(600); choose(c, '#spRestore [data-import]'); ok('asks before it replaces anything', c.text('#cTitle') == 'Import this backup?' and c.seen('#confirm .cbox'), c.text('#cTitle')); c.tap('#cCancel'); c.wait(400)
    choose(c, '#spRestore [data-importworn]'); ok('the result is seen over the page', c.toast() == 'All of that is already here' and c.seen('#toast'), c.toast()); choose(c, '#spRestore [data-import]', 'nonsense'); c.tap('#cOk'); c.wait(400); ok('a wrong file: says so', c.toast() == 'That doesn’t look like a backup.' and c.seen('#toast'), c.toast())
    choose(c, '#spRestore [data-import]'); c.tap('#cOk'); c.wait(1200); ok('imported again: the page closes, nothing is doubled', c.toast().startswith('Imported 9 watches') and not c.js("!!document.querySelector('#spRestore.open')") and same(c.js(ALL)) == y, c.toast())
    # doctored: nothing of it is taken over
    bad = '"><img src=x onerror="window.xss=1">'; n = phone(); n.js('window.xss=0'); choose(n, '#notice [data-import]', json.dumps(dict(app='watchbox', watches=[dict(id='q', brand='Q')], prefs=dict(accent=bad, meetup=bad, weekStart=9, currency=bad, tgLift=bad), exported='2999-01-01', photos=dict(a='data:image/svg+xml;base64,PHN2Zz4=', b='data:image/png;base64,%%', c=5),
      state=dict(meta=dict(war=dict(q=bad), svcAsked=[bad], pick=dict(hid=bad)), notes=dict(on=[bad, '__proto__'], hm=dict(wrist=bad)), drafts=dict(new=dict(o=bad, at=1), q=dict(o=dict(brand=bad, photos=['a', bad]), at=5, base=5), zz=dict(o={}, at=1)), rates=dict(rates=dict(EUR=bad, X=1), at=bad)))))
    k = n.js(ALL)['kv']; ok('a doctored file changes nothing else', n.toast() == 'Imported 1 of 1 watches and 0 of 3 photos' and k['prefs'] == {'currency': 'CZK'} if 'prefs' in k else True, (n.toast(), k)); ok('  reminders, times and rates stay out', not k['meta'].get('note') and not k['meta'].get('lastBackup') and k['meta']['war'] == k['meta']['svcAsked'] == {} and 'rates' not in k and set(k['drafts']) == {'q'} and k['drafts']['q']['o']['photos'] == [], k)
    n.pg.reload(); n.wait(1000); ok('  no foreign code runs', not n.js('window.xss')); ok('no errors', not a.errors + c.errors + n.errors, a.errors + c.errors + n.errors)


def dates(p, ok, zone):
    """days stay the same days all around the world"""
    b, s, d = launch(p), Site(), box(); a = App(b, s, d, timezone_id=zone); src = {w['id']: w for w in d['watches']}
    w = a.watches()['w1']; ok('restored', sorted(w['worn']) == sorted(src['w1']['worn']) and sorted(e['d'] for e in w['events']) == sorted(e['d'] for e in src['w1']['events']) and w['acquired'] == src['w1']['acquired'], w['worn'])
    a.js("wristCheck('w5')"); a.wait(300); now = datetime.datetime.now(zoneinfo.ZoneInfo(zone)).date().isoformat(); ok('a wrist check gets the local day', a.watches()['w5'].get('worn') == [now], (a.watches()['w5'].get('worn'), now))
    a.js("(async()=>{const w={...app.watches.find(x=>x.id==='w1')};for(const k of['id','worn','events','lastService'])delete w[k];await write('w1',w)})()"); a.wait(300); a.js('t=>importWorn(t)', json.dumps(d)); a.wait(700)
    w = a.watches()['w1']; ok('wrist log and Journal from a backup', sorted(w.get('worn') or []) == sorted(src['w1']['worn']) and {e['d'] for e in src['w1']['events']} <= {e['d'] for e in w.get('events') or []}, w.get('worn'))
    z = zoneinfo.ZoneInfo(zone); at = lambda *t: datetime.datetime(*t, tzinfo=z).astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z'); T = [at(2026, 3, 2, 0, 30), at(2026, 3, 2, 23, 30), at(2026, 7, 2, 0, 15)]; put = "async([i,x])=>{const{id,...w}=app.watches.find(w=>w.id===i);await write(i,{...w,...x})}"
    a.js(put, ['w5', dict(tg=[dict(at=x, rate=i + 1, amp=280, be=.2, pos='Dial up') for i, x in enumerate(T)])]); a.js("showDetail('w5')"); a.wait(400); ok('a measurement just after midnight belongs to the new day: Overview', '02/07/2026' in a.text('#panel .dtiles'), a.text('#panel .dtiles'))
    x = a.js("[...document.querySelectorAll('#panel .jlist .jd')].map(e=>e.textContent)"); ok('  Timeline', x == ['02/07/2026', '02/03/2026', '02/03/2026'], x); x = a.js("[document.querySelectorAll('.accsvg circle').length,document.querySelector('.acch')?.textContent]"); ok('  chart', x == [2, '+3.0 s/d02/07/2026'], x)
    a.js("i=>{void delJournal('w5','t:'+i)}", T[2]); a.wait(400); ok('  the question before deleting it', '02/07/2026' in a.text('#confirm'), a.text('#confirm')); a.js("document.querySelector('#cCancel').click()"); a.wait(400); a.leave()
    n = datetime.date.fromisoformat(now); a.js(put, ['w10', dict(deletedAt=at(n.year, n.month, n.day, 0, 20))]); a.tab('home'); a.tap('.hprof'); a.wait(500); a.tap('[data-trash]'); a.wait(600); ok('  Recently deleted', 'Deleted ' + n.strftime('%d/%m/%Y') in a.text('.trow'), a.text('.trow')); a.leave()
    r = a.js("['2026-02-28','2024-02-29','2000-01-01'].map(app.okYmd).join()+'|'+['2026-02-30','2025-02-29','2026-13-01','2026-1-1','',null,5].map(app.okYmd).join()"); ok('days that don’t exist are refused', r == 'true,true,true|' + ','.join(['false'] * 7), r)
    ok('no errors', not a.errors, a.errors)


def odd_files(p, ok):
    """broken and doctored backups and photos"""
    b, s, d = launch(p), Site(), box(); a = App(b, s, d); good = json.dumps(d); a.js("window.xss=0")
    keep = lambda: {k: json.dumps(v, sort_keys=True) for k, v in a.watches().items() if k in {w['id'] for w in d['watches']}}; before = keep(); a.js("document.querySelector('.hprof').click()")
    files = {'empty': '', 'not json': 'hello', 'list': '[]', 'null': 'null', 'no watches': '{"watches":[]}', 'cut off': good[:len(good) // 2], 'watches is text': '{"watches":"abc"}', 'odd watches': '{"watches":[null,5,"x"]}',
             'proto': '{"watches":[{"__proto__":{"polluted":1},"id":"__proto__","brand":"P"}]}', 'same id twice': '{"watches":[{"id":"d1","brand":"A"},{"id":"d1","brand":"B"}]}', 'huge numbers': '{"watches":[{"id":"h1","brand":"H","paid":1e308,"year":"99999999999999999999"}]}'}
    for name, text in files.items():
        a.pg.set_input_files('#impfile', dict(name='x.json', mimeType='application/json', buffer=text.encode())); a.wait(250); a.js("document.querySelector('#confirm.open #cOk')?.click()"); a.wait(500); ok(name + ': the collection is untouched', keep() == before); a.js('hideToast()')
        a.js("document.querySelector('#settingsView')?.offsetParent||document.querySelector('.hprof')?.click()")
    ok('nothing leaked into the page', a.js('({}).polluted') is None)
    bad = '"><img src=x onerror="window.xss=1"><svg onload="window.xss=1">'; w = {k: bad for k in ('brand', 'model', 'ref', 'notes', 'about', 'styles', 'caliber', 'source', 'serial', 'condition', 'functions')}
    evil = [dict(w, id='x1', status='collection', worn=[day(-1), bad], events=[dict(id=bad, d=day(-3), k='note', n=bad), dict(id='q', d=bad, k=bad, n=bad)], specSources=['javascript:window.xss=1', bad], tg=[dict(at=bad, rate=bad, amp=bad, pos=bad)], photos=['p1', 'p2']), dict(w, id="'\"><img src=x onerror=window.xss=1>", status=bad)]
    faces = ['data:image/png;base64,AAAA" onerror="window.xss=1', 'data:image/svg+xml;base64,PHN2Zz4=', 'data:image/svg+xml,<svg onload=window.xss=1>', 'https://evil.example/x.png', bad]
    for i, face in enumerate(faces):
        c = App(b, s, dict(app='watchbox', v=2, watches=evil, prefs=dict(currency='CZK' if face != bad else bad, name=bad, accent=bad, avatar=face), photos=dict(p1=face, p2=face)), csp=False); c.js('window.xss=0')
        for t in ('home', 'collection', 'wishlist', 'sold', 'analytics'): c.js(f"document.querySelector('{'#homeView [data-goto=sold]' if t == 'sold' else f'#tabs [data-tab={t}]'}').click()"); c.wait(120)
        for t in ('overview', 'specs', 'journal'): c.js("showDetail('x1')"); c.wait(80); c.js(f"[...document.querySelectorAll('#panel [data-dtab={t}]')].find(b=>b.offsetParent)?.click()"); c.wait(80)
        c.js("app.edit('x1')"); c.wait(300); c.leave(); c.js("document.querySelector('.hprof')?.click()"); c.wait(200); ok(f'doctored backup {i + 1}: no foreign code runs', c.js('window.xss') == 0 and not c.js('app.prefs.avatar'), (c.js('window.xss'), c.js('app.prefs.avatar'))); ok('  no errors', not c.errors, c.errors); c.close()
    a.js("startAdd('name',{brand:'',model:'',ref:''})"); a.wait(400); svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" onload="window.xss=1"><script>window.xss=1</script><rect width="300" height="300"/></svg>'
    for name, kind, body, n in (('empty.jpg', 'image/jpeg', b'', 0), ('text.jpg', 'image/jpeg', b'hello', 0), ('drawing.svg', 'image/svg+xml', svg, None), ('thin.png', 'image/png', png(300, 20), None), ('huge.png', 'image/png', png(5000, 4000), None)):
        k = a.js("document.querySelectorAll('#pgrid [data-pt]').length"); a.pg.set_input_files('#f_photo', dict(name=name, mimeType=kind, buffer=body)); a.wait(1500); m = a.js("document.querySelectorAll('#pgrid [data-pt]').length")
        ok(f'photo {name}', m == k if n == 0 else m in (k, k + 1), (k, m, a.toast())); a.js('hideToast()')
    ok('no script in a photo runs', a.js('window.xss') == 0); a.leave(); a.js("document.querySelector('#tabs [data-tab=analytics]').click()"); a.wait(400); ok('the app still works', a.js("document.querySelectorAll('.hday').length") > 20); ok('no errors', not a.errors, a.errors)


def found(ref, caliber, brand='Seiko', **more):
    return {'ok': True, 'data': {'brand': brand, 'model': 'Model ' + ref, 'ref': ref, 'caliber': caliber, 'caseSize': '40', 'styles': 'Diver', **more}, 'verified': ['brand', 'model', 'caliber', 'caseSize'], 'memory': [], 'sources': ['https://www.example.com/x']}


def lookup(p, ok):
    """the lookup in the editor: fills only empty fields, never mixes two watches up, says what happened"""
    b, s = launch(p), Site(); a = App(b, s, specs=lambda q: None); say = lambda: a.text('#fillstat')
    def answer(x, status=200): r, a.held = a.held, None; r.fulfill(status=status, content_type='application/json', body=json.dumps(x)); a.wait(400)
    a.js("startAdd('ref','AAA111')"); a.wait(400); ok('a watch by its number is looked up', len(a.sent) == 1 and a.js('app.busy')); first = a.held
    a.leave(); ok('closed: nothing is running', not a.js('app.busy')); a.js("startAdd('ref','BBB222')"); a.wait(400); ok('the next one is looked up at once', len(a.sent) == 2 and a.sent[-1]['ref'] == 'BBB222')
    try: first.fulfill(status=200, content_type='application/json', body=json.dumps(found('AAA111', 'A-1')))
    except Exception: pass
    a.wait(300); ok('a late answer about the closed watch changes nothing', 'A-1' not in a.js(VALUES)); answer(found('BBB222', 'B-2')); ok('filled in', 'caliber=B-2' in a.js(VALUES), a.js(VALUES)); a.leave()
    def typed(brand, model, ref=''):
        a.js("startAdd('name',{brand:'',model:'',ref:''})"); a.wait(350)
        if ref: a.pg.fill('#f_ref', ref)
        a.pg.fill('#f_brand', brand); a.type('#f_model', model); a.wait(400)
    typed('Omega', 'Seamaster', '1675'); answer(found('1675', '1575', 'Rolex')); ok('an answer about another brand fills nothing', 'caliber= caseSize= jewels=' in a.js(VALUES) and 'Rolex' in say(), a.js(VALUES))
    n = len(a.sent); a.type('#f_brand', 'Rolex'); a.wait(500); ok('a corrected brand is looked up again', len(a.sent) == n + 1); a.js("(()=>{const e=document.querySelector('#f_caseSize');e.value='39';e.dispatchEvent(new Event('input',{bubbles:true}))})()"); answer(found('1675', '1575', 'Rolex', jewels='26')); v = a.js(VALUES); ok('what was typed meanwhile stays, the rest is filled', 'caliber=1575 caseSize=39 jewels=26' in v and 'model=Seamaster' in v, v)
    a.js(TICK); a.wait(500); w = a.named('Seamaster'); ok('saved', len(w) == 1 and str(w[0]['caseSize']) == '39' and w[0]['caliber'] == '1575', w); a.leave()
    typed('Tudor', 'Pelagos'); a.js(TICK); a.wait(500); ok('✓ during a lookup saves the watch', len(a.named('Pelagos')) == 1 and not a.js('app.busy')); a.leave()
    for x, status, text in ((dict(ok=False, error='x'), 500, 'didn’t work'), (dict(ok=False, error='limit'), 429, 'used up'), (dict(ok=False, error='busy'), 429, 'Wait a minute')):
        a.js("startAdd('ref','CCC333')"); a.wait(350); answer(x, status); ok(f'{x["error"]}: said at once', text in say() and not a.js('app.busy'), say()); a.leave()
    a.js("startAdd('ref','DDD444')"); a.wait(350); a.held.abort(); a.wait(400); ok('no internet: said at once', 'No connection' in say(), say()); a.leave(); ok('no errors', not a.errors, a.errors); a.close()
    s.html = s.html.replace('ctl.abort(),25000)', 'ctl.abort(),1200)'); a = App(b, s, specs=lambda q: None); a.js("startAdd('ref','EEE555')"); a.wait(2200); ok('no answer: said after the time limit', 'took too long' in say() and not a.js('app.busy'), say())
    same = [('Omega', 'Seamaster', 'OMEGA', 'Seamaster 300'), ('IWC', '', 'IWC Schaffhausen', 'Pilot'), ('JLC', 'Reverso', 'Jaeger-LeCoultre', 'Reverso'), ('A. Lange & Söhne', '', 'A. Lange & Sohne', 'Saxonia'), ('G-Shock', 'DW-5600E', 'Casio', 'G-Shock DW-5600E'), ('', '', 'Rolex', 'GMT-Master')]
    other = [('Omega', '', 'Rolex', 'GMT-Master'), ('Oris', '', 'Orient Star', 'Classic'), ('Seiko', 'Diver Automatic', 'Citizen', 'Promaster Diver Automatic'), ('Mido', '', 'Movado', 'Museum')]
    r = a.js('l=>l.map(x=>otherBrand({brand:x[0],model:x[1]},{brand:x[2],model:x[3]}))', same + other); ok('the same brand written differently is recognised', r == [False] * len(same) + [True] * len(other), r)


def photo_and_tick(p, ok):
    """a photo and ✓ right after it, on a slow phone"""
    b, s = launch(p), Site(); a = App(b, s, box()); a.cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); small, large, fake = (dict(name='a.png', mimeType='image/png', buffer=png(600, 600)), dict(name='b.png', mimeType='image/png', buffer=png(4000, 3000)), dict(name='c.jpg', mimeType='image/jpeg', buffer=b'hello'))
    opened = "document.querySelector('#sheet').classList.contains('open')&&!!document.querySelector('#wform')"; closed = f'!({opened})'
    def quick(files, then=TICK, mode='add'):
        a.js('m=>app.photo(m)', mode); a.js("c=>{document.querySelector('#f_photo').addEventListener('change',()=>(0,eval)(c),{once:true})}", then); a.pg.set_input_files('#f_photo', files)
    def new(brand, model): a.js("startAdd('name',{brand:'',model:'',ref:''})"); a.wait(500); a.pg.fill('#f_brand', brand); a.pg.fill('#f_model', model)
    new('Doxa', 'Sub 300'); quick(large); a.until(closed); a.wait(300); w = a.named('Sub 300'); ok('new watch: saved with the photo', len(w) == 1 and len(photos(w[0])) == 1, w)
    n = a.js("id=>new Promise(r=>{const q=indexedDB.open('watchbox');q.onsuccess=()=>{const g=q.result.transaction('photos').objectStore('photos').get(id);g.onsuccess=()=>r(g.result?.size||0)}})", photos(w[0])[0]) if w and photos(w[0]) else 0; ok('the picture is stored', n > 1000, n)
    def edit(files, i='w1', mode='add'): before = photos(a.watches()[i]); a.js('i=>app.edit(i)', i); a.wait(700); quick(files, mode=mode); a.until(closed); a.wait(300); return before, photos(a.watches()[i])
    x, y = edit(small); ok('one more photo', y[:len(x)] == x and len(y) == len(x) + 1, (len(x), len(y))); x, y = edit([small, small, small]); ok('three more photos', len(y) == len(x) + 3, (len(x), len(y)))
    x, y = edit(small, mode='replace'); ok('another photo in place of the shown one', len(y) == len(x) and y[0] != x[0] and y[1:] == x[1:], (len(x), len(y)))
    x = photos(a.watches()['w2']); a.js("app.edit('w2')"); a.wait(700); quick(fake); a.until("document.querySelector('#toast').classList.contains('show')"); ok('not a photo: stays open and says so', a.js(opened) and 'isn’t a photo' in a.toast(), a.toast()); a.js(TICK); a.until(closed); ok('  ✓ works again', photos(a.watches()['w2']) == x)
    a.js("app.edit('w2')"); a.wait(700); quick([small, fake, small]); a.until("document.querySelector('#toastMsg').textContent.includes('skipped')"); a.until(closed); a.wait(300); ok('two photos and a file that isn’t one', len(photos(a.watches()['w2'])) == len(x) + 2)
    k = len(a.watches()); new('Nomos', 'Tangente'); quick(small, f'{TICK};{TICK};setTimeout(()=>{{{TICK}}},120)'); a.until(closed); a.wait(500); ok('three quick ✓: one watch', len(a.watches()) == k + 1, len(a.watches()) - k)
    a.sent.clear(); k = len(a.watches()); a.js("async u=>{startAdd('photo',await (await fetch(u)).blob());" + TICK + "}", data_url(png(600, 600))); a.until(closed); a.wait(500); ok('Add → Photo and ✓ at once: one watch, no paid lookup', len(a.watches()) == k + 1 and not a.sent, (len(a.watches()) - k, len(a.sent)))
    a.js("startAdd('name',{brand:'',model:'',ref:''})"); a.wait(500); a.js("app.photo('add')"); a.pg.set_input_files('#f_photo', small); a.wait(2500); ok('a photo without ✓ is recognised', len(a.sent) == 1 and a.sent[0].get('mode') == 'photo' and len(a.sent[0].get('image') or '') > 500, len(a.sent)); a.leave()
    k = len(a.watches()); new('Oris', 'Aquis'); a.js("window.put=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(){if(this.name==='photos')throw new DOMException('full','QuotaExceededError');return put.apply(this,arguments)};0"); quick(small); a.until("document.querySelector('#pstat')?.textContent.includes('storage is full')"); ok('storage full: stays open and says so', a.js(opened) and len(a.watches()) == k)
    a.js('IDBObjectStore.prototype.put=put;0'); a.js(TICK); a.until(closed); a.wait(300); ok('  ✓ later saves it', len(a.watches()) == k + 1); ok('no errors', not a.errors, a.errors)


def service(p, ok):
    """the question the day after a planned service"""
    b, s, T = launch(p), Site(), datetime.datetime(2027, 1, 14, 9); D = lambda n: day(n, T.date())
    ask = "document.querySelector('#confirm').classList.contains('open')?[document.querySelector('#cTitle').textContent,document.querySelector('#cCancel').textContent,document.querySelector('#cOk').textContent]:null"
    def one(n, **k): return dict(dict(id='a', brand='Tissot', model='PRX', status='collection', styles='Sport', lastService='2024-05-02', events=[dict(id='o1', d='2024-05-02', k='service', n=''), dict(id='p1', d=D(n), k='service', n='New gaskets')]), **k)
    def start(*ws): a = App(b, s, dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=list(ws), photos={}), clock=T); a.wait(2600); return a
    a = start(one(0)); ok('on the planned day: no question', a.js(ask) is None and a.js('app.due()') == []); a.close()
    a = start(one(-1)); ok('the day after: asks', a.js(ask) == ['Was the service done?', 'Not yet', 'Done'], a.js(ask)); a.tap('#cOk'); a.wait(400); w = a.watches()['a']; ok('Done: it is the last service', w['lastService'] == D(-1) and len(w['events']) == 2, w['lastService'])
    a.tap('#toastBtn'); a.wait(400); ok('Undo puts it back', a.watches()['a']['lastService'] == '2024-05-02'); a.close()
    a = start(one(-1)); a.tap('#cCancel'); a.wait(400); ok('Not yet: asks for the new day', a.text('#jTitle') == 'New service date' and a.js("document.querySelector('#jnote').value") == 'New gaskets', a.text('#jTitle')); a.pg.fill('#jdate', D(20)); a.tap('#jOk'); a.wait(500)
    w = a.watches()['a']; ok('  moved, the last service unchanged', w['lastService'] == '2024-05-02' and [e['d'] for e in w['events']] == ['2024-05-02', D(20)], w['events']); ok('  offers the calendar', (a.js(ask) or [''])[0] == 'Add to your calendar?', a.js(ask)); a.close()
    quiet = [one(-1, id='s', status='sold'), one(-5, id='l', lastService=D(-1)), one(-1, id='n', lastService='', events=[dict(id='x', d=D(-1), k='battery', n='')]), one(0, id='o', lastService='', events=[dict(id='y', d='2024-12-01', k='service', n='')])]
    a = start(*quiet); ok('sold, battery, older than the last service, long ago: no question', a.js(ask) is None and a.js('app.due()') == [], a.js('app.due()')); ok('no errors', not a.errors, a.errors)


def opening(p, ok):
    """no internet, an outage of GitHub, a slow server, half a file, a new version"""
    b, s = launch(p), Site(); s.html = s.html.replace("&&location.protocol==='https:'", ''); whole = s.html; assert whole != SOURCE.replace(ANCHOR, HOOK + ANCHOR)
    a = App(b, s); a.js('navigator.serviceWorker.ready.then(()=>1)'); a.pg.reload(); a.wait(800); a.js("write('k1',{brand:'Seiko',model:'Turtle',status:'collection',created:'2026-01-01'})"); a.wait(200)
    def visit(url=None):
        t = time.time()
        try: a.pg.goto(url or s.url, timeout=25000, wait_until='commit'); a.pg.wait_for_function("document.readyState!=='loading'", timeout=20000); t = time.time() - t; a.wait(600)
        except Exception as e: return False, 99, str(e)[:120]
        return a.js("!!document.querySelector('#homeView .haddw')?.offsetParent"), t, a.js('document.body.innerText.slice(0,80)')
    for mode in ('404', '500', 'off'):
        for url in (s.url, s.home): s.mode = mode; x = visit(url); ok(f'{mode} at {url[-11:]}: opens from the phone', x[0], x); s.mode = 'ok'; visit()
    s.mode = 'off'; visit(); ok('the watches are there without internet', len(a.watches()) == 1 and a.js("Promise.all(['icon-192.png','manifest.webmanifest'].map(f=>fetch(f).then(r=>r.status))).then(x=>x.join())") == '200,200'); s.mode = 'ok'
    x = visit(s.home + 'nothing-here.html'); ok('an address that isn’t the app keeps its own error page', not x[0], x); visit()
    s.mode = 'slow'; x = visit(); ok('a server that answers after 8 s: opens within about 3 s', x[0] and x[1] < 5, x); time.sleep(5.5); s.mode = 'ok'; visit()
    s.html = whole[:len(whole) // 2]; visit(); s.mode = 'off'; x = visit(); ok('half a file on the server never replaces the whole one', x[0], x); s.mode, s.html = 'ok', whole; visit()
    s.html = whole.replace('No grails yet.', 'No grails yet (v2).'); a.until("document.querySelector('#toast').classList.contains('show')&&document.querySelector('#toastMsg').textContent==='A new version is ready.'", 40); a.tap('#toastBtn'); a.wait(2000); ok('Reload in the notice brings the new version', a.js("document.documentElement.outerHTML.includes('(v2)')")); s.mode = 'off'; x = visit(); ok('  also without internet', x[0] and a.js("document.documentElement.outerHTML.includes('(v2)')"), x)
    s.mode = 'ok'; visit(); s.mode = '500'; a.wait(14000); ok('an outage isn’t announced as a new version', not a.toast(), a.toast()); ok('no errors', not [e for e in a.errors if 'Unexpected end' not in e], a.errors)


def stranger(p, ok):
    """code smuggled into the page can't send anything out; the app's own things still work"""
    b, s, hits = launch(p), Site(), []
    class Far(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self): hits.append(self.path); self.send_response(200); self.send_header('Content-Type', 'image/png'); self.send_header('Access-Control-Allow-Origin', '*'); self.end_headers()
        do_POST = do_GET
    far = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Far); threading.Thread(target=far.serve_forever, daemon=True).start(); a = App(b, s, csp=False)
    try_all = """async E=>{const d=document.createElement('div');document.body.append(d);d.innerHTML=`<iframe src="${E}/frame"></iframe><img src="${E}/img"><form id=ff action="${E}/form" method=post target=_blank><input name=a value=1></form><div style="background:url(${E}/css);width:9px;height:9px"></div>`;
      try{await fetch(E+'/fetch',{method:'POST',body:'data',mode:'no-cors'})}catch(e){}try{navigator.sendBeacon(E+'/beacon','data')}catch(e){}new Image().src=E+'/new-image?d=1';try{new WebSocket(E.replace('http','ws')+'/ws')}catch(e){}try{HTMLFormElement.prototype.submit.call(document.querySelector('#ff'))}catch(e){}}"""
    a.js(try_all, f'http://127.0.0.1:{far.server_port}'); a.wait(1200); ok('nothing reached the stranger', not hits, hits)
    x = App(b, s, box(), specs=lambda q: found('SPB1', 'C-1')); x.js("startAdd('ref','SPB1')"); x.wait(700); ok('the lookup works', 'caliber=C-1' in x.js(VALUES), x.js(VALUES)); x.leave(); ok('photos are shown', x.js("(()=>{const i=[...document.querySelectorAll('#homeView img')];return i.length>3&&i.every(e=>e.complete&&e.naturalWidth>0)})()")); ok('the app itself breaks none of its rules', not x.errors, x.errors)


def everyday(p, ok, w, h):
    """add, find, edit, wear, buy, sell, delete, bring back, compare, only with real taps"""
    b, s = launch(p), Site(); a = App(b, s, box(), w=w, h=h); n = len(a.watches())
    a.tap('.hbig .haddw, .haddw[data-add]'); a.wait(300); a.tap('#addmenu [data-addby=manual]'); a.wait(600); a.type('#f_brand', 'Oris'); a.type('#f_model', 'Big Crown'); a.tap('[data-save]'); a.wait(700); ok('added by hand', len(a.named('Big Crown')) == 1); a.leave()
    a.pg.fill('#hq', 'big cr'); a.wait(300); ok('found on Home', 'Big Crown' in a.text('#hres'), a.text('#hres')); a.pg.fill('#hq', ''); a.tab('collection'); a.tap('.card', 'Big Crown'); a.wait(600); a.tap('#panel [data-edit]'); a.wait(600); a.type('#f_paid', '12 500'); a.tap('[data-save]'); a.wait(600); ok('price edited', str(a.named('Big Crown')[0].get('paid')) == '12500', a.named('Big Crown')[0].get('paid')); a.leave()
    # New type: a chip to write in, as high as the others, in the place of + Add (owner, Dec 30 2026)
    a.tab('collection'); a.tap('.card', 'Big Crown'); a.wait(600); a.tap('#panel [data-edit]'); a.wait(600); a.js("document.querySelector('.stylesrow').scrollIntoView({block:'center'})"); a.wait(200); B = "(()=>{const f=s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.x,r.y,r.width,r.height].map(v=>Math.round(v*10)/10)};return [f('.stadd,.stinp'),f('.stylesrow')]})()"
    p0, row0 = a.js(B); a.tap('[data-stadd]'); a.wait(300); p1, row1 = a.js(B); a.pg.keyboard.type('Skeleton with moon'); p2, _ = a.js(B); inside = a.js("(()=>{const i=document.querySelector('.stinp input');return i.scrollWidth<=i.clientWidth+1&&parseFloat(getComputedStyle(i).fontSize)>=16})()"); a.pg.keyboard.press('Enter'); a.wait(300)
    ok('New type is as high as a chip', p1[3] == 30 and (p1[:2] == p0[:2] and row1 == row0 or w < 375)  # on the narrowest phone it can need a new line
       , [p0, p1, row0, row1]); ok('  it grows with a long name and never makes the iPhone zoom in', p2[2] > p1[2] and inside, [p1, p2]); ok('  and becomes a chip that is on', a.js("document.querySelector('.stchip[data-style=\"Skeleton with moon\"]')?.classList.contains('on')")); a.tap('[data-save]'); a.wait(700); ok('  saved', 'Skeleton with moon' in a.named('Big Crown')[0]['styles']); a.leave()
    a.tab('home'); a.tap('.hwlog'); a.wait(600); a.tap('[data-wsadd]', 'Big Crown'); a.wait(500); ok('worn today', a.named('Big Crown')[0].get('worn') == [day()], a.named('Big Crown')[0].get('worn')); a.js('wsClose()'); a.wait(500)
    a.tab('analytics'); ok('in the Wrist log', 'Big Crown' in a.text('#analyticsView')); a.tap('[data-hcal=year]'); a.wait(400); a.tap('[data-hcal=month]'); a.wait(400)
    a.tab('wishlist'); a.tap('.card', 'Ranger'); a.wait(600); a.tap('#panel [data-bought]'); a.wait(400); a.tap('#pOk'); a.wait(500); ok('bought', a.watches()['w6']['status'] == 'collection'); a.leave()
    a.tab('collection'); a.tap('.card[data-id=w3]'); a.wait(600); a.tap('#panel [data-sold]'); a.wait(400); a.js("[...document.querySelectorAll('.confirm.open .okb,.confirm.open #cOk')].find(b=>b.offsetParent)?.click()"); a.wait(500); ok('sold', a.watches()['w3']['status'] == 'sold', a.watches()['w3']['status']); a.leave()
    a.tab('collection'); a.tap('.card', 'Big Crown'); a.wait(600); a.tap('#panel [data-edit]'); a.wait(600); a.js("document.querySelector('#panel [data-del]').scrollIntoView({block:'center'})"); a.wait(200); a.tap('#panel [data-del]'); a.wait(400); a.tap('#cOk'); a.wait(600); ok('deleted', a.named('Big Crown')[0]['status'] == 'deleted')
    a.tab('home'); a.tap('.hprof'); a.wait(500); a.tap('[data-trash]'); a.wait(600); a.tap('.trow [data-restorew]'); a.wait(500); ok('brought back from Recently deleted', sum(x['status'] == 'deleted' for x in a.watches().values()) == 1); a.leave()
    a.tap('[data-pback]'); a.wait(400); a.tab('collection'); a.tap('#viewBtn'); a.wait(400)
    for k in a.js("[...document.querySelectorAll('#vmenu [data-sort]')].map(x=>x.dataset.sort)"): a.js("document.querySelector('#vmenu').classList.contains('open')||toggleMenu(true)"); a.wait(350); a.tap(f'#vmenu [data-sort="{k}"]'); a.wait(350); ok('sorted by ' + k, a.js("document.querySelectorAll('#grid .card').length") >= 6)
    a.js('toggleMenu(false)'); a.tap('#sfilter [data-stf="Diver"]'); a.wait(300); m = a.js("document.querySelectorAll('#grid .card[data-id]').length"); ok('filtered by type', m == sum(x['status'] == 'collection' and 'Diver' in x.get('styles', '') for x in a.watches().values()), m); a.tap('.sfclear'); a.wait(300)
    a.tap('#cmpTop'); a.wait(600); a.tap('[data-cmptog]', 'Seastar'); a.wait(150); a.tap('[data-cmptog]', 'DS Action'); a.wait(150); a.tap('[data-cmpgo]'); a.wait(600); ok('compared', 'Seastar' in a.text('#panel') and 'DS Action' in a.text('#panel') and a.js("document.querySelectorAll('#panel .crow').length") > 10); a.tap('[data-cmpback]'); a.wait(500)
    ok('nothing got lost', len(a.watches()) == n + 1, len(a.watches()) - n); ok('no errors', not a.errors, a.errors)


def warranty(p, ok):
    """the end of a warranty: the chips in the editor, what is left, the reminder on Home a month before, the calendar"""
    b, s, T = launch(p), Site(), datetime.datetime(2027, 1, 14, 9); D = lambda n: day(n, T.date())
    def one(n=None, **k): return dict(dict(id='a', brand='Tissot', model='PRX', status='collection', styles='Sport', movement='Automatic', acquired='2024-02-29'), **(dict(warranty=D(n)) if n is not None else {}), **k)
    def start(*ws): a = App(b, s, dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=[dict(w, id=w['id'] if i == 0 else f'b{i}') for i, w in enumerate(ws)], photos={}), clock=T); a.js("document.querySelector('[data-nclose=install]')?.click()"); a.js("window.open=u=>{window.opened=u;return {}}"); a.wait(200); return a
    value, chip = "document.querySelector('#f_warranty').value", "[...document.querySelectorAll('.wyrs [aria-pressed=true]')].map(b=>b.textContent).join()"; put = "([i,v])=>{const e=document.getElementById(i);e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}))}"; warn = "document.querySelector('[data-fw=warranty]').textContent"
    a = start(one()); a.js("app.edit('a')"); a.wait(500); a.tap('[data-wy="3"]'); ok('3 y from purchase, bought on 29 February', a.js(value) == '2027-02-28' and a.js(chip) == '3 y', (a.js(value), a.js(chip)))
    a.js(put, ['f_acquired', '2025-03-14']); ok('a new purchase date moves it', a.js(value) == '2028-03-14' and a.js(chip) == '3 y', a.js(value)); a.tap('[data-wy="3"]'); ok('the same chip again clears it', a.js(value) == '' and a.js(chip) == '')
    a.js(put, ['f_acquired', '']); a.tap('[data-wy="2"]'); ok('without the purchase date it says what is missing', a.js(value) == '' and 'Date acquired first' in a.js(warn), a.js(warn)); a.js(put, ['f_acquired', '2025-03-14']); a.js(put, ['f_warranty', '2024-01-01']); ok('an end before the purchase is pointed out', 'before Date acquired' in a.js(warn), a.js(warn))
    a.js(put, ['f_warranty', '2030-01-01']); ok('a future day is fine, no chip is on', a.js(warn) == '' and a.js(chip) == '', a.js(warn)); a.tap('[data-wy="5"]'); a.tap('[data-save]'); a.wait(600); ok('saved', a.watches()['a']['warranty'] == '2030-03-14'); ok('the calendar is offered', a.js("document.querySelector('#confirm').classList.contains('open')") and 'Warranty ends - Tissot PRX' in a.text('#cMsg'), a.text('#cMsg'))
    a.tap('#cOk'); a.wait(300); u = a.js('window.opened') or ''; ok('  its last day, a reminder a month before', 'd=20300314' in u and 'b=30' in u and 'Warranty%20ends' in u, u); left = "[...document.querySelectorAll('#panel dt')].find(x=>x.textContent==='Warranty until')?.nextElementSibling.querySelector('small')?.textContent??''"; ok('the watch page says what is left', a.js(left) == '3 years left', a.js(left))
    a.js('window.opened=0'); a.tap('#panel [data-edit]'); a.wait(500); a.type('#f_source', 'Shop'); a.tap('[data-save]'); a.wait(600); ok('saved without a new end: no question', not a.js("document.querySelector('#confirm').classList.contains('open')")); a.leave(); a.close()
    for n, want in ((-1, 'Ended'), (0, 'Last day today'), (1, '1 day left'), (61, '61 days left'), (62, '2 months left'), (730, '23 months left'), (731, '2 years left')):
        a = start(one(n, tg=[dict(at=D(0) + 'T08:00:00Z', rate=1)])); a.js("showDetail('a')"); a.wait(200); ok(f'{n} days: {want}', a.js(left) == want, a.js(left)); a.close()
    note = lambda a: a.text('#notice .nwar b')
    for n, want in ((31, ''), (30, 'Warranty ends in 30 days'), (1, 'Warranty ends tomorrow'), (0, 'Warranty ends today'), (-1, '')): a = start(one(n)); ok(f'Home, {n} days', note(a) == want, note(a)); a.close()
    a = start(one(20), one(12, status='sold'), one(12, status='wishlist'), one(25, movement='Quartz')); ok('the nearest one, not a sold or wanted watch', note(a) == 'Warranty ends in 20 days', note(a)); a.tap('#notice .avno'); a.wait(200); ok('Not now: the next one, a quartz watch isn’t measured', note(a) == 'Warranty ends in 25 days' and a.text('#notice .avgrp button') == 'Show watch', a.text('#notice'))
    a.tap('#notice .avno'); a.wait(200); ok('Not now again: nothing left', note(a) == ''); a.pg.reload(); a.wait(700); a.js("document.querySelector('[data-nclose=install]')?.click()"); a.wait(200); ok('it stays away', note(a) == ''); a.pg.clock.set_system_time(T + datetime.timedelta(days=13)); a.js('render()'); a.wait(200); ok('in the last week once more', note(a) == 'Warranty ends in 7 days', note(a))
    a.tap('#notice [data-warm]'); a.wait(500); ok('Measure opens the Timegrapher with the watch', a.js("app.tg.watch") == 'a' and a.js("document.body.classList.contains('in-tg')")); a.close()
    a = start(one(20, tg=[dict(at=D(-11) + 'T08:00:00Z', rate=3)])); ok('measured longer than a month before the end: reminds', note(a) != ''); a.close(); a = start(one(20, tg=[dict(at=D(-9) + 'T12:00:00Z', rate=3)])); ok('measured since: no reminder', note(a) == '', note(a)); a.close()
    a = start(one(warranty='2027-02-31')); ok('a day that doesn’t exist is dropped from a backup', 'warranty' not in a.watches()['a'], a.watches()['a'].get('warranty')); ok('no errors', not a.errors, a.errors)


def reminders(p, ok):
    """notifications: what is announced and when, turning them on and off, what goes to the service, what the phone shows, what a tap opens"""
    b, s, T = launch(p), Site(), datetime.datetime(2027, 1, 14, 7, 10); s.html = s.html.replace("&&location.protocol==='https:'", ''); D = lambda n: day(n, T.date())
    ws = [dict(id='m1', brand='Halden', model='Diver 41', status='collection', styles='Diver', movement='Automatic', warranty=D(37), events=[dict(id='s1', d=D(3), k='service', n='pressure test')], worn=[D(-1)]),
          dict(id='m2', brand='Orlo', model='Dress 36', status='collection', styles='Dress', movement='Quartz', warranty=D(7)), dict(id='m3', brand='Corvo', model='Racer', status='sold', styles='Racing', warranty=D(30), events=[dict(id='s2', d=D(5), k='service', n='')]), dict(id='m4', brand='Aurel', model='Moon', status='wishlist', styles='Dress')]
    def start(data=None, clock=T, **k): a = App(b, s, clock=clock, open_=False, **k); a.pg.add_init_script(PUSH); a.go(); a.restore(data or dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=ws, photos={})) if data != 0 else None; return a
    a = start(); on = lambda: a.js("[...document.querySelectorAll('[data-nopen]')].filter(x=>x.querySelector('.nt').textContent!=='Off').map(x=>x.dataset.nopen).join()"); shut = lambda: (a.tap('#nsheet .wsdone'), a.wait(600)); flip = lambda k: (a.tap(f'[data-nopen={k}]'), a.wait(600), a.tap('#nsheet [data-note]'), a.wait(700), shut()); at = lambda: a.js("[...document.querySelectorAll('[data-nopen] .nt')].map(x=>x.textContent)"); wheel = lambda: a.js("[...document.querySelectorAll('#nsheet .wcol')].map(c=>c.scrollTop/38)"); local = lambda ms: datetime.datetime.fromtimestamp(ms / 1000, zoneinfo.ZoneInfo('Europe/Bratislava')).strftime('%Y-%m-%d %H:%M')
    plan = lambda **n: [(local(x['at']), x['title'], x['body'], x['open']) for x in a.js("n=>{app.note(n);return app.plan()}", dict(time='08:00', **n))]
    x = plan(wrist=1); ok('every morning for 60 days, today too', len(x) == 60 and x[0][0] == f'{D(0)} 08:00' and x[-1][0] == f'{D(59)} 08:00' and x[0][1:] == ('What’s on your wrist today?', 'Tap and pick your watch.', 'wrist'), (len(x), x[:1])); a.js("wristCheck('m2')"); a.wait(300); x = plan(wrist=1); ok('not on a day that is already logged', x[0][0] == f'{D(1)} 08:00', x[:1])
    x = plan(svc=1); want = [(f'{D(0)} 09:00', 'Warranty ends in 7 days', 'Dress 36. Check it while it can still be repaired for free.', 'watch:m2'), (f'{D(2)} 09:00', 'Service tomorrow', 'Diver 41: pressure test', 'journal:m1'), (f'{D(7)} 09:00', 'Warranty ends in 30 days', 'Diver 41. Measure it while it can still be repaired for free.', 'measure:m1'), (f'{D(30)} 09:00', 'Warranty ends in 7 days', 'Diver 41. Measure it while it can still be repaired for free.', 'measure:m1')]; ok('services and warranties of the Collection only', x == want, x)
    a.js("app.meta.lastBackup=0"); x = plan(backup=1, since=int(T.timestamp() * 1000)); ok('a backup once a week', [y[0] for y in x] == [f'{D(7 * i)} 09:00' for i in range(4)] and x[0][1] == 'Back up your watches', x); a.js("t=>{app.meta.lastBackup=t}", int((T - datetime.timedelta(days=16)).timestamp() * 1000)); x = plan(backup=1); ok('  14 days after the last one, then weekly', [y[0] for y in x][:2] == [f'{D(5)} 09:00', f'{D(12)} 09:00'], x[:2]); hm = dict(wrist='21:15', svc='07:30', backup='19:45'); x = [[y[0][11:] for y in plan(**{k: 1}, hm=hm)] for k in hm]; ok('each kind at its own time', [set(y) for y in x] == [{'21:15'}, {'07:30'}, {'19:45'}] and len(x[1]) == 4, x and [len(y) for y in x]); ok('nothing is switched on: nothing', plan() == []); a.js("delete app.meta.note;0")
    a.js("document.querySelector('.hprof').click()"); a.wait(400); ok('all off at first', on() == '' and at() == ['Off'] * 3, at()); a.tap('[data-nopen=svc]'); a.wait(600); ok('  its sheet: off, the wheel at 9:00 can’t be turned', a.text('#nsheet h2') == 'Service and warranty' and wheel() == [9, 0] and a.js("document.querySelector('#nsheet .whl').inert&&document.querySelector('#nsheet [data-note]').getAttribute('aria-checked')==='false'"), wheel()); shut(); ok('  Done closes it', a.js("document.querySelector('#nsheet').className") == 'wsheet'); a.js('window.allow=false'); flip('wrist'); ok('not allowed: stays off and says so', on() == '' and 'Settings' in a.toast() and not a.phoned, a.toast())
    a.js("localStorage.perm='';window.allow=true"); a.push = {'ok': False, 'error': 'not_ready'}; flip('wrist'); ok('the service isn’t ready: stays off and says so', on() == '' and 'Couldn’t' in a.toast(), (on(), a.toast())); a.push = 'offline'; flip('wrist'); ok('no internet: stays off', on() == '', on()); a.push = {'ok': True}; a.phoned.clear(); a.tap('[data-nopen=wrist]'); a.wait(600); a.tap('#nsheet [data-note]'); a.wait(500); ok('the message is seen above the sheet, not on the wheel', 'on its way' in a.toast() and a.js("(()=>{const t=document.querySelector('#toast'),r=t.getBoundingClientRect(),p=document.querySelector('#nsheet .wspanel').getBoundingClientRect();return r.bottom<=p.top&&r.top>0&&+getComputedStyle(t).zIndex>+getComputedStyle(document.querySelector('#nsheet')).zIndex})()"), a.toast()); ok('  the wheel can be turned now', not a.js("document.querySelector('#nsheet .whl').inert")); shut(); ok('on', on() == 'wrist' and at() == ['8:00', 'Off', 'Off'], (at(), a.toast()))
    q = a.phoned[-1]; ok('the service gets the address and the times, nothing about the watches', set(q) == {'endpoint', 'p256dh', 'auth', 'key', 'times', 'test'} and q['key'] == 'KEY-1' and local(q['times'][0] * 60000) == f'{D(1)} 08:00' and len(q['times']) == 59, q if len(str(q)) < 400 else list(q)); ok('  a visible message is promised', a.js('window.asked.userVisibleOnly') is True and a.js('window.asked.applicationServerKey') == 'KEY-1')
    n = len(a.phoned); a.tap('[data-nopen=wrist]'); a.wait(200); a.until("!document.querySelector('#nsheet .wspanel').getAnimations().length"); c = a.js("(r=>[r.left+r.width/2,r.top+r.height/2])(document.querySelector('#nsheet .wcol').getBoundingClientRect())")
    def drag(x, y0, y1):
        for i in range(11): a.cdp.send('Input.dispatchTouchEvent', dict(type='touchStart' if i == 0 else 'touchMove', touchPoints=[dict(x=x, y=y0 + (y1 - y0) * i / 10)])); a.wait(16)
        a.cdp.send('Input.dispatchTouchEvent', dict(type='touchEnd', touchPoints=[])); a.wait(900)
    drag(c[0], c[1] - 40, c[1] + 40); ok('a finger turns the wheel, it stops at a whole hour', wheel()[0] < 8 and wheel()[0] % 1 == 0 and at()[0] == f'{wheel()[0]:.0f}:00', (wheel(), at())); a.js("document.querySelectorAll('#nsheet .wcol')[0].scrollTop=6*38"); a.wait(400); a.js("document.querySelectorAll('#nsheet .wcol')[1].children[3].click()"); a.wait(900); ok('  a tap on a number too', wheel() == [6, 3] and at()[0] == '6:45', (wheel(), at())); drag(c[0], c[1] - 160, c[1] + 60); ok('  pulled down by its top it closes', a.js("document.querySelector('#nsheet').className") == 'wsheet')
    a.pg.clock.run_for(2000); a.wait(300); ok('another time', len(a.phoned) == n + 1 and local(a.phoned[-1]['times'][0] * 60000) == f'{D(1)} 06:45', a.phoned[-1]['times'][:1]); a.pg.clock.run_for(4000); a.js("write('m4',{brand:'Aurel',model:'Moon 2',status:'wishlist',styles:'Dress'})"); a.wait(200); a.pg.clock.run_for(2000); a.wait(300); ok('nothing new to announce: the service isn’t asked again', len(a.phoned) == n + 1, len(a.phoned) - n)
    flip('svc'); ok('one more kind', on() == 'wrist,svc' and 'test' not in a.phoned[-1] and len(a.phoned[-1]['times']) == 59 + 4, len(a.phoned[-1]['times'])); flip('wrist'); flip('svc'); ok('all off: the service is told and the phone signs out', on() == '' and a.phoned[-1]['times'] == [] and a.js('localStorage.fake') == 'null', a.phoned[-1])
    flip('wrist'); a.phoned.clear(); a.key = 'KEY-2'; a.pg.clock.run_for(4000); done = a.js("app.note(Object.assign(app.meta.note,{mark:''})).then(()=>app.sync()).then(()=>1,e=>e.message)"); ok('the service has new keys: signs up again', [bool(x) for x in a.phoned] == [True, False, True] and a.phoned[2]['key'] == 'KEY-2' and a.phoned[2]['old'] == a.phoned[0]['endpoint'] != a.phoned[2]['endpoint'], (done, a.phoned))
    a.js("app.sync()"); a.wait(200); e = a.js('localStorage.fake'); t = int(T.timestamp() // 60); a.js("t=>app.note(Object.assign(app.meta.note,{times:[t-1500,t-100]})).then(()=>app.kv('pushAt',1)).then(()=>app.sync())", t); a.wait(300); ok('two announced times without a sound: signs up again', a.js('localStorage.fake') != e and a.js('app.meta.note.miss') == 0, a.js('app.meta.note.miss'))
    e = a.js('localStorage.fake'); a.js("t=>app.note(Object.assign(app.meta.note,{times:[t-1500,t-100]})).then(()=>app.kv('pushAt',(t-99)*6e4)).then(()=>app.sync())", t); a.wait(300); ok('they arrive: stays signed up', a.js('localStorage.fake') == e and not a.js('app.meta.note.miss')); a.phoned.clear(); a.js("document.querySelector('[data-factory]').click()"); a.wait(300); a.tap('#cOk'); a.wait(300); a.tap('#cOk'); a.wait(1500); ok('a factory reset signs out too', a.phoned and a.phoned[-1]['times'] == [] and a.js('localStorage.fake') == 'null', a.phoned[-1:]); ok('no errors', not a.errors, a.errors); a.close()

    a = App(b, s, box(), service_workers='allow'); a.c.grant_permissions(['notifications']); a.js('navigator.serviceWorker.ready.then(()=>1)'); a.pg.reload(); a.wait(600); reg = {}; a.cdp.on('ServiceWorker.workerRegistrationUpdated', lambda e: [reg.update(id=r['registrationId']) for r in e['registrations'] if not r['isDeleted']]); a.cdp.send('ServiceWorker.enable'); a.wait(300)
    message = json.dumps(dict(web_push=8030, notification=dict(title='Watch Quarter', body='You have a reminder. Tap to see it.', navigate='x'), mutable=True)); shown = lambda: sorted(a.js("navigator.serviceWorker.ready.then(r=>r.getNotifications()).then(l=>l.map(n=>[n.title,n.body,n.data]))"))
    def push(): a.cdp.send('ServiceWorker.deliverPushMessage', dict(origin=s.home[:-1], registrationId=reg['id'], data=message)); a.wait(700)
    now = int(time.time() * 1000); N = lambda m, tag, title: dict(at=now + m * 60000, title=title, body='B ' + title, tag=tag, open=tag + ':w1'); a.js("n=>app.kv('notes',n)", [N(-900, 'old', 'Old'), N(-700, 'wrist', 'Yesterday'), N(-1, 'wrist', 'Now'), N(-2, 'svc', 'Service'), N(60, 'wrist', 'Later')]); push()
    ok('a push shows everything that is due, nothing old, nothing early', shown() == [['Now', 'B Now', 'wrist:w1'], ['Service', 'B Service', 'svc:w1']], shown()); ok('  it is remembered', a.js("app.kv('pushAt')") >= now and [x['title'] for x in a.js("app.kv('notes')")] == ['Later'], a.js("app.kv('notes')")); push(); ok('nothing is due: the text from the message', ['Watch Quarter', 'You have a reminder. Tap to see it.', ''] in shown(), shown())
    tap = "(async w=>{const r=await navigator.serviceWorker.ready;await app.kv('open',{what:w,at:Date.now()});document.dispatchEvent(new Event('visibilitychange'))})"; sheet = lambda: a.js("document.querySelector('#wsheet').classList.contains('open')")
    a.js(tap + "('wrist')"); a.wait(500); ok('tapped: the Wrist check', sheet() and a.js("app.kv('open')") is None); a.js('wsClose()'); a.wait(400); a.js(tap + "('journal:w1')"); a.wait(500); ok('tapped: the Journal of the watch', 'Seastar' in a.text('#panel') and a.js("document.querySelector('#panel .dpane[data-dp=journal]')?.checkVisibility()"), a.text('#panel')[:80])
    a.js(tap + "('measure:w1')"); a.wait(500); ok('tapped: the Timegrapher with the watch', a.js("app.tg.watch") == 'w1' and a.js("document.body.classList.contains('in-tg')&&!document.querySelector('#sheet').classList.contains('open')")); a.js(tap + "('backup')"); a.wait(500); ok('tapped: the backup', a.js("(()=>{const r=document.querySelector('#settingsView .bkbtn').getBoundingClientRect();return r.top>100&&r.bottom<innerHeight-60})()"))
    a.js(tap + "('measure:gone')"); a.wait(300); a.js("app.kv('open',{what:'wrist',at:Date.now()-3e5}).then(()=>document.dispatchEvent(new Event('visibilitychange')))"); a.wait(400); ok('a deleted watch or an old tap opens nothing', not sheet() and a.js("app.kv('open')") is None); ok('no errors in the app', not a.errors, a.errors)


def sold_list(p, ok):
    """five icons at the bottom; Sold opens from the title of Collection and from Home, its icon is Collection's; its Add watch also takes watches from the Collection, several at once"""
    b, s = launch(p), Site(); a = App(b, s, box()); name = lambda: a.text('#listName'); lit = lambda: a.js("[...document.querySelectorAll('#tabs [aria-pressed=true]')].map(x=>x.dataset.tab).join()"); menu = lambda: a.js("document.querySelector('#lsMenu').classList.contains('open')&&document.querySelector('[data-lsw]').getAttribute('aria-expanded')==='true'")
    count = lambda k: sum(x['status'] == k for x in a.watches().values()); ok('five icons', a.js("[...document.querySelectorAll('#tabs>[data-tab]')].map(x=>x.dataset.tab).join()") == 'home,collection,wishlist,analytics,timegrapher')
    a.tab('collection'); a.tap('[data-lsw]'); a.wait(500); ok('the title opens a menu with both lists', menu() and a.js("[...document.querySelectorAll('#lsMenu button')].map(x=>x.textContent)") == [f'✓Collection{count("collection")}', f'Sold{count("sold")}'], a.text('#lsMenu')); a.pg.touchscreen.tap(195, 700); a.wait(400); ok('a tap elsewhere closes it', not menu())
    a.leave(); a.tab('collection'); a.tap('[data-lsw]'); a.wait(500); a.tap('[data-golist=sold]'); a.wait(500); ok('Sold', name() == 'Sold' and not menu() and a.js("document.querySelectorAll('#grid .card[data-id]').length") == count('sold'), name()); ok('  the Collection icon stays lit', lit() == 'collection', lit())
    a.tab('collection'); a.wait(300); ok('its icon goes back to Collection', name() == 'Collection' and lit() == 'collection', name()); a.tab('home'); a.tap('#homeView [data-goto=sold]'); a.wait(400); ok('Sold from Home', name() == 'Sold'); a.tap('[data-lsw]'); a.wait(500); a.tap('[data-golist=collection]'); a.wait(400); ok('back with the menu', name() == 'Collection', name())
    def swipe(x0, x1):
        for i in range(9): a.cdp.send('Input.dispatchTouchEvent', dict(type='touchStart' if i == 0 else 'touchMove', touchPoints=[dict(x=x0 + (x1 - x0) * i / 8, y=600)])); a.wait(16)
        a.cdp.send('Input.dispatchTouchEvent', dict(type='touchEnd', touchPoints=[])); a.wait(900)
    a.tab('home'); a.tap('#homeView [data-goto=sold]'); a.wait(400); swipe(330, 60); ok('a swipe left from Sold: Wishlist', name() == 'Wishlist' and lit() == 'wishlist', (name(), lit())); ok('  no menu there', a.js("!document.querySelector('[data-lsw]')")); swipe(60, 330); ok('a swipe right: Collection', name() == 'Collection' and lit() == 'collection', (name(), lit()))
    a.tab('home'); a.tap('#homeView [data-goto=sold]'); a.wait(400); swipe(60, 330); ok('a swipe right from Sold: Home', a.js("document.body.classList.contains('in-home')") and lit() == 'home', lit())
    # Add watch > From Collection
    adds = lambda: a.js("[...document.querySelectorAll('#addmenu button')].filter(x=>x.offsetWidth).map(x=>x.textContent)"); rows = lambda: a.js("[...document.querySelectorAll('[data-fctog]')].map(x=>x.dataset.fctog)"); on = lambda: a.js("[...document.querySelectorAll('[data-fctog][aria-checked=true] .ccheck svg')].map(x=>x.closest('button').dataset.fctog)"); go = lambda: [a.text('[data-fcgo]'), a.js("document.querySelector('[data-fcgo]').disabled")]
    st = lambda i: (a.watches()[i]['status'], a.watches()[i].get('soldAt')); mine = [i for i, w in a.watches().items() if w['status'] == 'collection']; now = a.js("(d=>[d.getFullYear(),d.getMonth()+1,d.getDate()].map(x=>String(x).padStart(2,'0')).join('-'))(new Date())")
    def pick(sel='#stats [data-add]'): a.tap(sel); a.wait(500); m = adds(); a.tap('[data-addby=coll]'); a.wait(700); return m
    a.tab('collection'); a.tap('#stats [data-add]'); a.wait(500); ok('Add watch in Collection: as before', adds() == ['Photo', 'Reference number', 'Add manually'], adds()); a.pg.touchscreen.tap(195, 700); a.wait(400); a.leave()
    a.tab('home'); a.tap('#homeView [data-goto=sold]'); a.wait(400); m = pick(); ok('in Sold it offers the Collection too', m == ['From Collection', 'Photo', 'Reference number', 'Add manually'], m); ok('  the list holds the whole collection and nothing else, no tick, Add is off', sorted(rows()) == sorted(mine) and not on() and go() == ['Add', True], [rows(), go()])
    x, y, z = rows()[:3]; a.tap(f'[data-fctog={x}]'); a.tap(f'[data-fctog={z}]'); ok('two ticked', on() == [x, z] and go() == ['Add (2)', False], go()); a.type('#fcq', a.watches()[y]['model']); a.wait(200); ok('searching', y in rows() and len(rows()) < len(mine), rows()); a.tap(f'[data-fctog={y}]'); a.type('#fcq', 'zzz'); a.wait(200); ok('  nothing found is said', 'No watch matches' in a.text('#fclist')); a.type('#fcq', ''); a.wait(200); ok('  the ticks stay', on() == [x, y, z] and go()[0] == 'Add (3)', on()); a.tap(f'[data-fctog={y}]'); ok('a second tap takes a tick away', on() == [x, z] and go()[0] == 'Add (2)', go())
    a.tap('#panel .back'); a.wait(600); ok('back: nothing has moved', all(st(i)[0] == 'collection' for i in mine) and name() == 'Sold'); pick(); ok('  opened again: no ticks', not on() and go() == ['Add', True], on())
    a.tap(f'[data-fctog={x}]'); a.tap(f'[data-fctog={z}]'); n = count('sold'); a.tap('[data-fcgo]'); a.wait(900); ok('Add moves both with today as the date sold', st(x) == st(z) == ('sold', now) and st(y)[0] == 'collection' and a.toast() == '2 watches moved to Sold' and a.js("document.querySelectorAll('#grid .card[data-id]').length") == n + 2, [st(x), st(z), a.toast()])
    a.tap('#toastBtn', 'Undo'); a.wait(700); ok('  Undo brings both back', st(x) == st(z) == ('collection', None) and count('sold') == n, [st(x), st(z)]); pick('.ghost-card'); a.tap(f'[data-fctog={y}]'); a.tap('[data-fcgo]'); a.wait(800); ok('one, from the dashed card', st(y) == ('sold', now) and a.toast() == 'Moved to Sold', [st(y), a.toast()])
    a.js("(async()=>{for(const {id,...w} of app.watches.filter(x=>x.status==='collection'))await write(id,{...w,status:'wishlist'})})()"); a.wait(700); a.tap('#stats [data-add]'); a.wait(500); ok('an empty collection is not offered', adds() == ['Photo', 'Reference number', 'Add manually'], adds()); ok('no errors', not a.errors, a.errors)


def watch_calendar(p, ok):
    """the calendar in a watch's Journal: only its own days, + logs this watch, a picked day shows its row (swipe left = Delete), its own month; a sold watch only until its sale"""
    b, s = launch(p), Site(); D = lambda *l: [f'2026-{x}' for x in l]
    ws = [dict(id='a', brand='Halden', model='Diver', status='collection', styles='Diver', worn=D('10-30', '11-03', '11-19', '12-11', '12-13', '12-24', '12-28'), events=[dict(id='p', d='2027-02-10', k='service', n='New gaskets')]), dict(id='b', brand='Marlow', model='Field', status='collection', styles='Field', worn=D('12-12', '12-13', '12-29')),
          dict(id='c', brand='Corvo', model='Racer', status='sold', styles='Racing', soldAt='2026-10-17', worn=D('09-28', '10-02')), dict(id='d', brand='Aurel', model='Moon', status='wishlist', styles='Dress')]
    a = App(b, s, dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=ws, photos={}), clock=datetime.datetime(2026, 12, 29, 10)); P = '#panel .cmbv .cpane:nth-child(2) '; worn = lambda i: a.watches()[i]['worn']; d = lambda x: f'#panel [data-hday="2026-{x}"]'
    title = lambda v='#panel': a.text(v + ' .cmtv .cpane:nth-child(2)'); days = lambda c='worn': a.js('s=>[...document.querySelectorAll(s)].map(x=>+x.dataset.hday.slice(8))', P + '.hday.' + c); row = lambda: a.text('#panel .hdaylist'); look = lambda x: a.js("s=>{const e=document.querySelector(s),n=getComputedStyle(e.querySelector('.hnum')).color;return [getComputedStyle(e).backgroundColor,n]}", d(x))
    def open_(i): a.js("i=>{closeSheet();showDetail(i)}", i); a.wait(500); a.tap('#panel [data-dtab=journal]'); a.wait(200); a.js("(()=>{const c=document.querySelector('#panel .hcal');if(c)document.querySelector('#panel .pbody').scrollTop+=c.getBoundingClientRect().top-300})()"); a.wait(300)
    def drag(x0, x1, css):
        y = a.js("s=>{const r=document.querySelector(s).getBoundingClientRect();return r.y+r.height/2}", css)
        for i in range(9): a.cdp.send('Input.dispatchTouchEvent', dict(type='touchStart' if i == 0 else 'touchMove', touchPoints=[dict(x=x0 + (x1 - x0) * i / 8, y=y)])); a.wait(16)
        a.cdp.send('Input.dispatchTouchEvent', dict(type='touchEnd', touchPoints=[])); a.wait(900)
    open_('a'); ok('only the days of this watch, only its wears', title() == 'December 20264 wears' and days() == [11, 13, 24, 28], [title(), days()]); ok('  today is not filled when it wasn’t worn, just its number is blue', look('12-29') == [look('12-10')[0], look('12-28')[1]], look('12-29'))
    ok('  no planned service in it, nothing to go forward to', a.js("s=>!document.querySelector(s)", '#panel .hcal .svc, #panel .hcal .svcr') and a.js("document.querySelector('#panel [data-hm=\"1\"]').disabled")); old = worn('a')
    a.tap(d('12-09')); a.wait(400); ok('the first tap shows + on the day, nothing is saved yet', days('sel') == [9] and a.js('s=>!!document.querySelector(s)', d('12-09') + ' svg') and row() == '' and worn('a') == old)
    a.js("document.querySelector('#panel .phead').dataset.old=1"); a.tap(d('12-09')); a.wait(500); ok('the second one saves it for this watch', worn('a') == sorted(old + D('12-09')) and worn('b') == ws[1]['worn'] and a.toast() == 'Wrist check saved' and title() == 'December 20265 wears' and 'Times worn8' in a.text('#panel .jtiles') and days('sel') == [], [worn('a'), a.toast(), title()])
    a.tap('#toastBtn', 'Undo'); a.wait(500); ok('  Undo', worn('a') == old and title() == 'December 20264 wears'); ok('  nothing else on the page was drawn again', a.js("document.querySelector('#panel .phead').dataset.old") == '1')
    a.js("document.querySelector('#panel .pbody').scrollTop-=40"); a.wait(200); a.tap(d('12-24')); a.wait(900); low = a.js("[document.querySelector('#panel .hcal').getBoundingClientRect().bottom,innerHeight]"); ok('a worn day shows its row, without +', row() == 'Thursday 24 DecemberWrist checkDelete' and not a.js('s=>!!document.querySelector(s)', d('12-24') + ' svg'), row()); ok('  the page goes up so that it can be seen', abs(low[1] - low[0] - 50) < 1, low)
    a.tap(d('12-24')); a.wait(500); ok('  a second tap lets it go, nothing changed', row() == '' and days('sel') == [] and worn('a') == old)
    a.tap(d('12-24')); a.wait(900); drag(300, 180, '#panel .dwrow'); ok('the swiped row is cut by the card\'s round corners', a.js("(()=>{const c=getComputedStyle(document.querySelector('#panel .hcal')),l=getComputedStyle(document.querySelector('#panel .hdaylist'));return l.borderBottomLeftRadius===c.borderBottomLeftRadius&&l.borderBottomRightRadius===c.borderBottomRightRadius&&l.cornerBottomLeftShape===c.cornerBottomLeftShape&&parseFloat(l.borderBottomLeftRadius)>0&&l.overflowX==='clip'})()")); a.tap('#panel .dwrow .jdel'); a.wait(500); ok('swiped left and deleted', worn('a') == [x for x in old if x != '2026-12-24'] and a.toast() == 'Wrist check removed' and row() == '', worn('a')); a.tap('#toastBtn', 'Undo'); a.wait(500); ok('  Undo', worn('a') == old and row().startswith('Thursday 24'))
    drag(100, 290, d('12-16')); ok('a finger moves the months, the row goes away', title() == 'November 20262 wears' and row() == '', title()); drag(290, 100, '#panel [data-hday="2026-11-18"]'); drag(290, 100, d('12-16')); ok('  back, and not past this month', title() == 'December 20264 wears', title())
    a.tap('#panel [data-hcal=year]'); a.wait(300); ok('its year', title() == '20267 wears' and a.js("s=>[...document.querySelectorAll(s)].map(x=>x.textContent).join()", P + '.cymh small') == '0,0,0,0,0,0,0,0,0,1,2,4', title()); a.tap(P + '[data-hym="10"]'); a.wait(300); ok('  a tap on a month opens it', title() == 'November 20262 wears', title())
    a.js('closeSheet()'); a.wait(400); a.tab('analytics'); ok('the Wrist log keeps its own month and all the watches', title('#analyticsView') == 'December 20267 wears · 2 watches', title('#analyticsView')); a.tap('#analyticsView [data-hday="2026-12-07"]'); a.wait(200); a.tap('#analyticsView [data-hday="2026-12-07"]'); a.wait(500); ok('  its + still opens the sheet', a.js("document.querySelector('#wsheet').classList.contains('open')")); a.js('wsClose()'); a.wait(500)
    a.tap('#analyticsView .svcr'); a.wait(700); r = a.js("(()=>{const r=[...document.querySelectorAll('#panel .jrow')].find(x=>x.textContent.includes('(planned)')).getBoundingClientRect();return [r.top,r.bottom,innerHeight]})()"); ok('a planned service opens the Journal right at it', 300 < r[0] and r[1] < r[2] - 100, r)
    open_('a'); ok('opened again it starts with this month', title() == 'December 20264 wears', title()); a.tap(d('12-29')); a.wait(300); a.tap(d('12-29')); a.wait(500); ok('worn today: saved and filled', worn('a')[-1] == '2026-12-29' and a.toast() == 'Wrist check saved for today' and look('12-29')[0] != look('12-10')[0] and days() == [11, 13, 24, 28, 29], [a.toast(), look('12-29')])
    open_('c'); ok('a sold watch: the last month it was worn', title() == 'October 20261 wear', title()); a.tap(d('10-20')); a.wait(200); a.tap(d('10-20')); a.wait(300); ok('  no day after its sale', days('future')[0] == 18 and days('sel') == [] and worn('c') == ws[2]['worn']); a.tap(d('10-17')); a.wait(300); a.tap(d('10-17')); a.wait(500); ok('  the day of the sale is fine', worn('c')[-1] == '2026-10-17')
    a.js('closeSheet()'); a.wait(500); a.tab('analytics'); on = lambda: a.js("[...document.querySelectorAll('#panel .dseg [aria-checked=true]')].map(x=>x.textContent).join()+'|'+[...document.querySelectorAll('#panel .dpane')].filter(x=>!x.hidden).map(x=>x.dataset.dp).join()")
    a.tap('#analyticsView .hbar', 'Diver'); a.wait(600); ok('a watch in Wrist time opens on its Journal', on() == 'Journal|journal' and title().startswith('December 2026'), [on(), title()]); a.js('closeSheet()'); a.wait(500); a.tab('collection'); a.tap('.card', 'Diver'); a.wait(600); ok('  from the list still on Overview', on() == 'Overview|overview', on())
    open_('d'); ok('a wishlist watch has none', a.js("!document.querySelector('#panel .hcal')")); ok('no errors', not a.errors, a.errors)


def margins(p, ok):
    """the owner, Dec 29 2026: both calendars and Wrist time have the same margin, 16, on all four sides and in every row, on every width of an iPhone; many watches scroll instead of being squeezed"""
    b = launch(p); D = lambda *l: [f'2026-12-{x:02d}' for x in l]; off = lambda m: {k: v for k, v in m.items() if any(abs(x - 16) > .7 for x in v)}
    ws = [dict(id=f'w{i}', brand='Halden', model=f'Diver {i}', status='collection', styles='Diver', worn=D(*range(2, 24 - 2 * i, 3))) for i in range(5)]; many = ws + [dict(id=f'm{i}', brand='Marlow', model=f'Field {i}', status='collection', styles='Field') for i in range(20)]
    cal = """s=>{const c=document.querySelector(s),C=c.getBoundingClientRect(),q=x=>[...c.querySelectorAll(x)].map(e=>e.getBoundingClientRect()),n=q('.cmhead>.cnav'),d=q('.cmbv .cpane:nth-child(2) '+(c.querySelector('.cyear')?'.cyg i':'.hday')),L=a=>Math.min(...a.map(r=>r.left))-C.left,R=a=>C.right-Math.max(...a.map(r=>r.right));
      return {arrows:[L(n),R(n),n[0].top-C.top,n[1].top-C.top],today:[L(q('.ctoday'))],switch:[R(q('.csegrow .cseg'))],days:[L(d),R(d),C.bottom-Math.max(...d.map(r=>r.bottom))]}}"""
    for w, h in ((320, 568), (375, 667), (390, 844), (402, 874), (430, 932), (440, 956)):
        a = App(b, Site(), dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=ws, photos={}), w=w, h=h, clock=datetime.datetime(2026, 12, 29, 10)); bad = {}
        def check(name, sel):
            for v in ('month', 'year'): a.js("([s,v])=>document.querySelector(s+' [data-hcal='+v+']').click()", [sel, v]); a.wait(120); m = off(a.js(cal, sel)); bad.update({f'{name}, {v}, {k}': x for k, x in m.items()})
            a.js("s=>document.querySelector(s+' [data-hcal=month]').click()", sel); a.wait(120)
        a.tab('analytics'); check('Wrist log', '#analyticsView .hcal'); same = a.js("(()=>{const f=s=>document.querySelector('#analyticsView '+s).getBoundingClientRect().width;return Math.abs(f('.cnav')-f('.cpane:nth-child(2) .hday'))})()")
        for more in (1, 0):  # with More under the list and with three watches only
            m = a.js("""()=>{const c=document.querySelector('.hchart'),C=c.getBoundingClientRect(),q=x=>[...c.querySelectorAll(x)].map(e=>e.getBoundingClientRect()),L=a=>Math.min(...a.map(r=>r.left))-C.left,R=a=>C.right-Math.max(...a.map(r=>r.right)),b=q('.wtmore'),t=q('.hthumb');return {switch:[L(q('.wtseg')),R(q('.wtseg')),q('.wtseg')[0].top-C.top],period:[L(q('.wtchips button')),R(q('.wtchips button'))],rows:[L(t),R(q('.htrack'))],end:[C.bottom-(b[0]||t.at(-1)).bottom]}}"""); bad.update({f'Wrist time, {k}': x for k, x in off(m).items()})
            if more: a.js("(()=>{for(const i of ['w3','w4']){const x=app.watches.find(w=>w.id===i);x.status='sold';x.worn=[]}render()})()"); a.wait(200)
        a.js("showDetail('w0')"); a.wait(500); a.tap('#panel [data-dtab=journal]'); a.wait(200); check('Journal', '#panel .hcal')
        ok(f'{w} px: 16 on every side', not bad, bad); ok(f'{w} px: the arrows are as wide as a day', same < .5, same); ok('no errors', not a.errors, a.errors); a.close()
    a = App(b, Site(), dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=many, photos={}), w=430, h=932); a.tab('timegrapher'); a.js("{const T=app.tg;T.snap={S:{state:'track',bph:28800,step:3,res:{rate:-12.4,amp:284,be:.24,snr:12,step:3,bph:28800}},trace:[]};T.hist=[-12,-12,-13,-12,-12,-12];tgPaintTG(true)}"); a.wait(200); a.js('tgPick()'); a.wait(600)
    r = a.js("[...document.querySelectorAll('.tgpkr')].map(e=>Math.round(e.getBoundingClientRect().height))"); ok('25 watches to save a measurement to: full rows, they scroll', len(r) >= 25 and min(r) >= 64, r)
    # Journal: Add entry / Add service date right under the Timeline (owner, Dec 31 2026), well away from Sold / Delete watch
    J = """()=>{const p=document.querySelector('#panel .dpane[data-dp=journal]'),R=e=>e.getBoundingClientRect(),b=p.querySelector('.jbtns'),w=[...document.querySelectorAll('#panel .wacts')].find(e=>e.offsetWidth);
      return [[...p.children].map(e=>e.matches('.jbtns')?'buttons':e.querySelector('h3')?.textContent||'empty').join(),R(b).top-R(b.previousElementSibling).bottom,R(w).top-R(b).bottom]}"""
    full = [dict(ws[0], id='j1', notes='Bought in Zurich', worn=['2026-12-24'], events=[dict(id='e', d='2026-11-02', k='note', n='Bracelet sized')], tg=[dict(at='2026-12-12T10:00:00Z', rate=3.4, amp=281, be=.3, pos='Dial up'), dict(at='2026-12-20T10:00:00Z', rate=4.1, amp=279, be=.3, pos='Dial up')]), dict(ws[1], id='j2', worn=[])]
    a = App(b, Site(), dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=full, photos={}), w=430, h=932, clock=datetime.datetime(2026, 12, 29, 10))
    for i, want in (('j1', 'Wear,Accuracy,Notes,Timeline,buttons'), ('j2', 'Wear,empty,buttons')):
        a.js("i=>{closeSheet();showDetail(i)}", i); a.wait(500); a.tap('#panel [data-dtab=journal]'); a.wait(200); r = a.js(J); ok(f'the buttons stand right under the Timeline ({want})', r[0] == want, r); ok('  16 from it and far enough from Delete watch', abs(r[1] - 16) < .7 and r[2] >= 40, r)
    # Delete behind a swiped row: as far from the card's bottom (in the Timeline also top) as from its right side (owner, Dec 30 2026)
    DEL = """([row,card])=>{const R=[...document.querySelectorAll(row)].filter(e=>e.offsetWidth),c=document.querySelector(card).getBoundingClientRect(),b=e=>e.querySelector('.jdel').getBoundingClientRect(),z=b(R.at(-1)),n=[c.right-z.right,c.bottom-z.bottom];if(card.includes('jlist'))n.push(b(R[0]).top-c.top);return n.map(v=>Math.round(v*10)/10)}"""
    a.js("i=>{closeSheet();showDetail(i)}", 'j1'); a.wait(500); a.tap('#panel [data-dtab=journal]'); a.wait(200); a.js("[...document.querySelectorAll('#panel .jlist .jrow:not([data-jev])')].forEach(e=>e.remove())"); r = a.js(DEL, ['#panel .jlist .jrow', '#panel .jlist']); ok('Delete is 16 from every edge of the Timeline', all(abs(x - 16) < .7 for x in r), r)
    a.js("document.querySelector('#panel .cpane:nth-child(2) .hday.worn').click()"); a.wait(500); r = a.js(DEL, ['#panel .dwrow', '#panel .hcal']); ok('  and of the calendar in the Journal', all(abs(x - 16) < .7 for x in r), r)
    a.js("closeSheet()"); a.wait(500); a.tab('analytics'); a.wait(200); a.js("document.querySelector('#analyticsView .cpane:nth-child(2) .hday.worn').click()"); a.wait(500); r = a.js(DEL, ['#analyticsView .dwrow', '#analyticsView .hcal']); ok('  and of the Wrist log', all(abs(x - 16) < .7 for x in r), r)
    a.js("i=>{closeSheet();showDetail(i)}", 'j2'); a.wait(500); a.tap('#panel [data-dtab=journal]'); a.wait(200)
    a.tap('#panel [data-jadd]'); a.wait(400); ok('Add entry still asks what to add', a.js("!!document.querySelector('#jask')?.checkVisibility()")); ok('no errors', not a.errors, a.errors)


def accuracy(p, ok):
    """the chart in the Journal (a point a day, a new line after a service, the maker's range read from Specs); the Timegrapher as the owner wants it: three tiles, ±5 s/d, Save asks which watch"""
    b, s, d = launch(p), Site(), box(); ws = {w['id']: w for w in d['watches']}; tg = lambda *l: [dict(at=f'{x}T10:00:00Z', rate=v, amp=280, be=.2, pos=o) for x, v, o in l]
    ws['w1'].update(accuracy='−35 / +45 s/d'); ws['w2'].update(accuracy='', tg=tg(('2026-03-01', 4, 'Dial up'), ('2026-03-01', 8, 'Dial down'), ('2026-08-01', 1, 'Dial up')), events=[]); ws['w2'].pop('lastService', None); ws['w8'].update(accuracy='±10 s/d')
    ws['w4'].update(accuracy='-4/+6 s/d (COSC)', lastService='2026-05-26', tg=tg(('2025-02-03', 3.1, 'Dial up'), ('2025-08-04', 5.2, 'Dial up'), ('2026-04-20', 11.8, 'Dial up'), ('2026-07-02', 2, 'Dial up'), ('2026-11-02', 3.4, 'Dial up')), events=[dict(id='s1', d='2026-05-26', k='service', n=''), dict(id='s2', d=day(30), k='service', n='')]); a = App(b, s, d)
    for text, want in (('−35 / +45 s/d', [-35, 45]), ('-15/+25 s/day', [-15, 25]), ('+45 to −35 seconds per day', [-35, 45]), ('±10 s/d', [-10, 10]), ('+/- 5 s/day', [-5, 5]), ('-4/+6 sec./day (COSC)', [-4, 6]), ('COSC (−4/+6 s/d)', [-4, 6]), ('COSC', [-4, 6]), ('0/+5 s/d', [0, 5]), ('METAS Master Chronometer', [0, 5]), ('±1 s/day (±15 s/month)', [-1, 1]),
                       ('+25 to -15 seconds per day at temperatures between 5 °C and 35 °C', [-15, 25]), ('−20 až +40 s/deň', [-20, 40]), ('within 15 s/d', [-15, 15]), ('±0,5 s/d', [-.5, .5]), ('+10 s/d', [0, 10]), ('-5-+5 s/d', [-5, 5]), ('+15/-5 s per 24 h', [-5, 15]), ('±15 s/month', None), ('±10 seconds per year', None), ('', None), ('very good', None), ('+5 to +10 s/d', None), ('±9999 s/d', None)): ok(f'accuracy „{text}“', a.js('t=>app.range(t)', text) == want, a.js('t=>app.range(t)', text))
    res = "r=>{const T=app.tg;T.snap={S:{state:'track',bph:28800,step:3,res:{rate:r,amp:274,be:.24,snr:12,step:3,bph:28800}},trace:[]};T.hist=[r,r,r,r,r,r];tgPaintTG(true)}"
    look = lambda: a.js("[[...document.querySelectorAll('.tgset label>span')].map(x=>x.textContent).join(),[...document.querySelectorAll('.tgticks span')].map(x=>x.textContent).join(' '),[...document.querySelectorAll('.tgtrack i')].findIndex(x=>x.classList.contains('on')),Math.round(parseFloat(document.querySelector('#tgMark').style.left))]")
    a.tab('timegrapher'); a.js(res, -12.4); ok('the Timegrapher: its three tiles, green is ±5 s/d', look() == ['Beat rate,Lift angle,Position', '−20 −5 +5 +20', 1, 19], look()); a.js("(()=>{const e=document.querySelector('#tglift');e.value='38';e.dispatchEvent(new Event('change',{bubbles:true}))})()"); a.wait(300); ok('the lift angle is one for all watches', a.js('app.prefs.tgLift') == 38 and not any('lift' in w for w in a.watches().values()))
    a.tap('[data-tgsave]'); a.wait(400); ok('Save asks which watch it was', 'Which watch was it?' in a.text('#tgpk') and a.js("document.querySelectorAll('#tgpk [data-tgw]').length") == sum(w['status'] == 'collection' for w in d['watches'])); n = len(a.watches()['w1']['tg']); a.tap('#tgpk [data-tgw]', 'Seastar'); a.wait(500); t = a.watches()['w1']['tg']; ok('  saved to it, the next position is set', len(t) == n + 1 and t[-1]['rate'] == -12.4 and t[-1]['lift'] == 38 and t[-1]['pos'] == 'Dial up' and a.js('app.tg.pos') == 'Dial down' and 'Dial up' in a.text('#tgTable'), t[-1])
    a.js("tgFor('w2')"); a.wait(300); a.js(res, 3); a.tap('[data-tgsave]'); a.wait(400); ok('from the warranty reminder: its watch is the first one offered', a.js("document.querySelector('#tgpk [data-tgw]').dataset.tgw") == 'w2' and a.text('#tgTable') == ''); a.tap('#tgpk .tgpkh button'); a.wait(400)
    def chart(i): a.js("i=>{showDetail(i);[...document.querySelectorAll('#panel [data-dtab=journal]')].find(x=>x.offsetParent)?.click()}", i); a.wait(300); return a.js("(()=>{const c=document.querySelector('.accsvg');return c?[c.querySelectorAll('circle').length,c.querySelectorAll('polyline').length,[...c.querySelectorAll('text')].map(t=>t.textContent).filter(t=>/[a-z]/i.test(t)),c.parentElement.querySelector('.acch').textContent]:null})()")
    x = chart('w4'); ok('the chart: five days, a new line after the service, only a done service, the range', x and x[:2] == [5, 2] and x[2].count('Service') == 1 and 'Maker’s range −4 to +6' in ' '.join(x[2]) + a.text('.accr') and x[3].startswith('+3.4 s/d'), x)
    a.js("document.querySelector('.accsvg').scrollIntoView({block:'center'})"); a.wait(200); c = a.js("(()=>{const r=document.querySelectorAll('.accsvg circle')[2].getBoundingClientRect();return [r.x+r.width/2+6,r.y+60]})()"); a.pg.touchscreen.tap(*c); a.wait(200); ok('a tap shows the value of the nearest day', a.text('.acch').startswith('+11.8 s/d') and a.js("document.querySelectorAll('.accsvg circle.on').length") == 1, a.text('.acch')); a.leave()
    x = chart('w2'); ok('several positions in a day are one point, their average', x and x[0] == 2 and not a.text('.accr') and 'range' not in ' '.join(x[2]), x); a.js("document.querySelector('.accsvg').scrollIntoView({block:'center'})"); a.wait(200); c = a.js("(()=>{const r=document.querySelector('.accsvg circle').getBoundingClientRect();return [r.x+4,r.y+4]})()"); a.pg.touchscreen.tap(*c); a.wait(200); ok('  said so', a.text('.acch').startswith('+6.0 s/d') and 'average of 2' in a.text('.acch'), a.text('.acch')); a.leave()
    ok('one measurement or none: no chart', chart('w3') is None); a.leave(); ok('no errors', not a.errors, a.errors)


def shown(p, ok):
    """how things are written: the frequency on one line, long names end with three dots, Change buttons side by side, the backup reminder only on Home"""
    b, s, d = launch(p), Site(), box(); ws = {w['id']: w for w in d['watches']}; ws['w4'].update(movement='Quartz', frequency='235929600', hz='32768'); ws['w5'].update(hz='4'); ws['w3'].pop('frequency', None); a = App(b, s, d)
    line = "[...document.querySelectorAll('#panel dt')].filter(x=>x.textContent==='Frequency').map(x=>x.nextElementSibling.textContent).join()"; unit = "document.querySelector('#fqUnit').textContent"; put = "v=>{const e=document.querySelector('#f_frequency');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}"
    for i, want in (('w1', '25,200 vph (3.5 Hz)'), ('w4', '32,768 Hz'), ('w5', '28,800 vph (4 Hz)'), ('w3', '—')): a.js('i=>showDetail(i)', i); a.wait(120); ok(f'{i}: one frequency line', a.js(line) == want, a.js(line))
    a.js("app.edit('w5')"); a.wait(400); ok('a watch with only Hz can be edited in vph', a.js("document.querySelector('#f_frequency').value") == '28800' and a.js(unit) == 'vph (4 Hz)'); x = []
    for v in ('21600', '32768', '', 'abc'): a.js(put, v); x.append(a.js(unit))
    ok('the unit follows what is typed', x == ['vph (3 Hz)', 'Hz', 'vph', 'vph'], x); a.js(put, '21600'); a.js(TICK); a.wait(500); w = a.watches()['w5']; ok('saved as vph', w['frequency'] == 21600 and 'hz' not in w, (w.get('frequency'), w.get('hz'))); a.leave()
    for t, c in (('collection', '#grid .card'), ('home', '#homeView .hcard')):
        a.tab(t); m = a.js("c=>[...document.querySelectorAll(c+' .model')].map(e=>{const s=getComputedStyle(e);return [Math.round(e.getBoundingClientRect().height/parseFloat(s.lineHeight)),e.scrollWidth>e.clientWidth,s.textOverflow]})", c)
        ok(f'{t}: names stay on one line, a long one ends with three dots', {x[0] for x in m} == {1} and any(x[1] for x in m) and {x[2] for x in m} == {'ellipsis'}, m)
    a.tab('collection')
    a.js("document.querySelector('#cmpTop').click()"); a.wait(300); a.js("for(const i of['w9','w3'])document.querySelector(`[data-cmptog=${i}]`).click()"); a.js("document.querySelector('[data-cmpgo]').click()"); a.wait(400); y = a.js("[...document.querySelectorAll('.cchg')].map(x=>x.getBoundingClientRect().top)"); ok('Change buttons are in one line', len(y) == 2 and abs(y[0] - y[1]) < 1, y); a.leave()
    a.js("Object.assign(app.meta,{lastBackup:1,backupSnooze:0})"); note = lambda: 'Back up your watches' in a.text('#notice')
    for t in ('home', 'collection', 'wishlist', 'home'): a.tab(t); ok(f'{t}: the backup reminder ' + ('is there' if t == 'home' else 'isn’t there'), note() == (t == 'home'))
    ok('no errors', not a.errors, a.errors)


def sound(path, rate, amp, bph=28800, lift=52, sec=24, fs=48000):
    """the ticking of a made-up watch as a sound file"""
    r = random.Random(1); x = array.array('f', bytes(4 * fs * sec)); per, tp = 3600 / bph / (1 + rate / 86400), 7200 / bph / math.pi * math.asin(lift / (2 * amp)); beats = 2 * (int((sec - .1) / per) // 2); per = sec / round(sec / per / 2) / 2 if False else per
    def burst(t, a, f, dec):
        i0 = int(t * fs)
        for i in range(max(0, i0), min(len(x), i0 + int(fs * dec * 8))): u = max(0, i / fs - t); x[i] += a * math.exp(-u / dec) * math.sin(2 * math.pi * f * u) * (.6 + .8 * r.random())
    for k in range(beats): t = .03 + k * per; burst(t, .3, 4200, .0004); burst(t + .0018, .5, 5200, .0005); burst(t + tp, 1, 3800, .0006)
    y = array.array('h', (int(max(-1, min(1, v * .6 + .004 * (r.random() - .5))) * 32000) for v in x))
    with wave.open(path, 'wb') as f: f.setparams((1, 2, fs, 0, 'NONE', '')); f.writeframes(y.tobytes())


def timegrapher(p, ok):
    """the whole way through the app: microphone → result → saved with a watch"""
    f = tempfile.mktemp(suffix='.wav'); sound(f, 6, 280); b, s = launch(p, '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-audio-capture={f}', '--autoplay-policy=no-user-gesture-required'), Site()
    d = box(); d['prefs']['tgCal'] = 25  # a phone correction from an old backup: the app no longer has one (owner, Dec 30 2026)
    a = App(b, s, d); a.tab('timegrapher'); a.tap('.tgcog'); a.wait(600); g = a.text('#tgPage'); ok('? opens the Guide, without the phone correction', a.text('#tgPage .ltitle') == 'Guide' and 'HOW TO MEASURE' in g.upper() and 'orrection' not in g and 'quartz' not in g, g[:80]); a.tap('[data-tgpback]'); a.wait(600)
    a.tap('[data-tgrun]'); a.until('app.tg.snap?.S?.res', 25); a.wait(9000); r = a.js('(({rate,amp,be})=>({rate,amp,be,bph:app.tg.snap.S.bph}))(app.tg.snap.S.res)')
    ok('beat rate found', r['bph'] == 28800, r); ok('rate', abs(r['rate'] - 6) < 1.5, r); ok('amplitude', abs(r['amp'] - 280) < 15, r); ok('beat error', abs(r['be']) < .3, r); a.tap('[data-tgrun]'); a.wait(500)
    a.tap('[data-tgrun]'); a.wait(1500); on = a.js('app.tg.run'); a.tab('home'); a.wait(300); ok('going Home turns the microphone off', on and not a.js('app.tg.run') and not a.js('app.tg.stream'), on); ok('no errors', not a.errors, a.errors); os.remove(f)


def logo(p, ok):
    """the app's logo (owner, Dec 31 2026): the icons in every accent colour and the animated tile of a watch without a photo"""
    b = launch(p); a = App(b, Site(), box(), w=430, h=932, scheme='dark'); a.wait(500); acc = re.findall(r"\['(\w+)','\w+','#\w+','#\w+','#\w+','(#\w+)',", SOURCE.split('const ACCENTS=')[1].split(';')[0]); px = lambda f: a.js("async u=>{const i=new Image();i.src=u;await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;const g=c.getContext('2d');g.drawImage(i,0,0);return [i.width,i.height,...g.getImageData(4,4,1,1).data].slice(0,5)}", 'data:image/png;base64,' + base64.b64encode(open(os.path.join(ROOT, f), 'rb').read()).decode()); hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    bad = [n for n, c in acc if px(f'icons/apple-touch-icon-{n}.png') != [180, 180, *hx(c)]]; ok('an icon in each of the 8 accent colours, on exactly that colour', len(acc) == 8 and not bad, bad)
    ok('  the three main ones are the blue one', all(px(f) == [s, s, *hx(acc[0][1])] for f, s in (('apple-touch-icon.png', 180), ('icon-192.png', 192), ('icon-512.png', 512))))
    a.tap('.hprof'); a.wait(500); a.tap('#settingsView [data-accent=orange]'); a.js("document.querySelector('#tabs [data-tab=home]').click()"); a.wait(500)
    a.tab('collection'); a.wait(400); r = a.js("[...document.querySelectorAll('#grid .pic>svg.dial')].map(e=>{const a=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect(),s=[...e.querySelectorAll('.ds,.dm,.dh')].map(x=>x._sw?.playState);return [Math.round(b.width-a.width),Math.round(b.height-a.height),s.join(),getComputedStyle(e).backgroundColor]})")
    ok('a watch without a photo shows it on the dark colour of the card, whatever the accent, and it moves', len(r) >= 2 and all(x == [0, 0, 'running,running,running', 'rgb(28, 28, 30)'] for x in r), r)
    r = a.js("""()=>[...document.querySelectorAll('#grid .pic>svg.dial')].map(e=>{const R=x=>x.getBoundingClientRect(),t=R(e),k=R(e.querySelector('.dk')),cx=t.x+t.width/2,cy=t.y+t.height/2,m=e.getScreenCTM().a,c=[k.x+k.width/2-cx,k.y+k.height/2-cy];return [Math.round((m*784)/t.width*100),Math.max(...c.map(Math.abs))<1,...['ds','dm','dh'].map(h=>{const q=e.querySelector('.'+h),p=q.getScreenCTM(),o=new DOMPoint(512,512).matrixTransform(p);return Math.hypot(o.x-cx,o.y-cy)<1})]})""")
    ok('  60 % of the tile, in its middle, with every hand turning around the centre', len(r) >= 2 and all(x == [60, True, True, True, True] for x in r), r)
    a.pg.emulate_media(color_scheme='light'); a.wait(200); r = a.js("(e=>[getComputedStyle(e).backgroundColor,getComputedStyle(e.querySelector('.dk')).stroke])(document.querySelector('#grid svg.dial'))"); ok('  black on white in light mode', r == ['rgb(255, 255, 255)', 'rgb(0, 0, 0)'], r)
    r = a.js("""()=>{const D=new Date(),s=D.getSeconds()+D.getMilliseconds()/1000,m=D.getMinutes()+s/60,h=D.getHours()%12+m/60,want={ds:s*6,dm:m*6,dh:h*30};return [...document.querySelectorAll('#grid svg.dial')].map(e=>Object.keys(want).map(k=>{const q=new DOMMatrix(getComputedStyle(e.querySelector('.'+k)).transform),x=Math.atan2(q.b,q.a)*180/Math.PI-want[k];return Math.round(Math.abs(((x+540)%360+360)%360-180)*10)/10}))}""")
    ok('  its hands show the right time, the bezel stands still', len(r) >= 2 and all(x[0] < 3 and x[1] < .3 and x[2] < .3 for x in r) and a.js("!document.querySelector('svg.dial .db')&&document.querySelector('#grid svg.dial').getAnimations({subtree:true}).length===3"), r); ok('no errors', not a.errors, a.errors)


def pick(p, ok):
    """Pick today's watch: the button above Home's title, the draw, saving, closing, pulling, hiding until tomorrow and the switch in Profile"""
    b, s, T, long = launch(p), Site(), datetime.datetime(2026, 12, 27, 9), 'Chronograph Automatic Power Reserve Limited Anniversary Edition'
    W = lambda i, m, *worn, st='collection': dict(id=i, brand='Testo', model=m, status=st, worn=list(worn), retail='1')
    ws = [W('a', 'One', '2026-12-26'), W('b', 'Two', '2026-11-27'), W('c', 'Three'), W('d', 'Four', '2026-12-22'), W('e', long, '2026-12-20'), W('f', 'Wish', st='wishlist'), W('g', 'Gone', '2026-12-01', st='sold')]
    a = App(b, s, dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=ws, photos={}), clock=T, safe=(54, 34))
    box = lambda css: a.js("s=>{const e=[...document.querySelectorAll(s)].find(x=>x.checkVisibility({opacityProperty:true,visibilityProperty:true}));if(!e)return null;const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height].map(x=>Math.round(x*10)/10)}", css)
    there = lambda: box('#pkTab') is not None; worn = lambda i: a.watches()[i].get('worn', []); name = lambda: a.text('.pkn h2')
    idle = lambda: (a.until("document.querySelector('#pick').className==='pick open'"), a.wait(420)); shut = lambda: (a.until("document.querySelector('#pick').className==='pick'"), a.wait(60))
    def drag(x0, y0, x1, y1):
        for i in range(9): a.cdp.send('Input.dispatchTouchEvent', dict(type='touchStart' if i == 0 else 'touchMove', touchPoints=[dict(x=x0 + (x1 - x0) * i / 8, y=y0 + (y1 - y0) * i / 8)])); a.wait(16)
        r = a.text('#pkTab .pkb'); a.cdp.send('Input.dispatchTouchEvent', dict(type='touchEnd', touchPoints=[])); a.wait(150); return r
    # the button and the title
    t = box('#homeView .ltitle'); k = box('#pkTab'); d = box('#dock'); ok('the button sits 12 px above the menu, in the middle, as high as the others, with an icon', k and round(k[1] + k[3]) == round(d[1]) - 12 and abs(k[3] - 42) < .1 and abs(k[0] + k[2] / 2 - 195) < 1 and box('#pkTab svg'), [k, d])
    a.js("document.querySelector('#scr').scrollTop=60"); a.wait(400); ok('scrolling takes it away', not there()); a.js("document.querySelector('#scr').scrollTop=0"); a.wait(400); ok('  and back', there())
    a.tab('collection'); ok('it is only on Home', not there()); a.tab('home'); ok('  and back there', there()); a.js("document.querySelector('#hq').focus()"); a.type('#hq', 'one'); a.wait(300); ok('not while searching', not there()); a.type('#hq', ''); a.js("document.querySelector('#hq').blur()"); a.wait(300); ok('  the search is empty: there again', there())
    drag(300, 125, 80, 125); a.wait(700); ok('swiped to Collection: gone with Home', a.js("document.body.classList.contains('in-home')") is False and not there()); drag(80, 125, 300, 125); a.wait(900); ok('  swiped back: there', there() and box('#pkTab') == k, box('#pkTab'))
    c = a.js('app.pick(4000)'); ok('only the collection is drawn, the longest unworn most often', set(c) == set('abcde') and c['c'] > c['b'] > c['e'] > c['d'] > c['a'], c)
    # the draw
    a.tap('#pkTab'); a.wait(500); ok('a tap opens the card and the photos run', a.js("document.querySelector('#pick').className") == 'pick open spin' and box('.pkp') and not box('[data-pkwear]') and a.js("document.querySelector('#scr').inert") is True, a.js("document.querySelector('#pick').className"))
    idle(); c, q, g = box('.pkc'), box('.pksq'), box('.pkres .avgrp'); ok('the card stands where the button was and its background is solid', round(c[1] + c[3]) == round(k[1] + k[3]) and a.js("(()=>{const s=getComputedStyle(document.querySelector('.pkbg'));return s.opacity+s.backgroundColor})()") == '1rgb(242, 242, 247)', c); gaps = [q[0] - c[0], c[0] + c[2] - q[0] - q[2], q[1] - c[1], c[1] + c[3] - g[1] - g[3], g[0] - c[0]]; ok('the card is as wide as the page and the gaps to its edges are the same on all sides', [round(c[0]), round(c[2])] == [16, 358] and max(gaps) - min(gaps) < .3 and gaps[0] > 50, [c, q, g, gaps])
    seen = [name()]
    for i in range(4): a.tap('[data-pkmore]'); a.wait(250); idle(); seen.append(name())
    ok('Another offers each watch of the collection once', sorted(seen) == sorted(['One', 'Two', 'Three', 'Four', long]), seen); ok('nothing is saved by looking', not any('2026-12-27' in w.get('worn', []) for w in a.watches().values()))
    for i in range(6):
        if name() == long: break
        a.tap('[data-pkmore]'); a.wait(250); idle()
    h, c, g = box('.pkn h2'), box('.pkc'), box('.pkres .avgrp'); ok('a long name takes two lines at most and the card grows with it', name() == long and h[3] <= 71 and a.js("parseFloat(getComputedStyle(document.querySelector('.pkn h2')).fontSize)") < 30 and abs(c[1] + c[3] - g[1] - g[3] - gaps[0]) < .3, [name(), h, c, g])
    a.pg.touchscreen.tap(195, 110); shut(); ok('a tap beside closes it, the button is back', there() and box('#pkTab') == k and a.js("document.querySelector('#scr').inert") is False and not any('2026-12-27' in w.get('worn', []) for w in a.watches().values()), box('#pkTab'))
    a.tap('#pkTab'); idle(); n = name(); a.tap('[data-pkwear]'); a.wait(550); i = next(w['id'] for w in ws if w['model'] == n); ok('Wear today saves the wrist check and says so', '2026-12-27' in worn(i) and a.toast() == 'Wrist check saved for today' and n in a.text('.logged .pklab'), [n, a.toast(), a.text('#pick')])
    shut(); ok('  the button is gone, the title where it was', not there() and box('#homeView .ltitle') == t, box('#homeView .ltitle')); a.tap('#toastBtn', 'Undo'); a.wait(400); ok('  Undo brings it back', there() and '2026-12-27' not in worn(i))
    a.js("showDetail('a')"); a.wait(600); ok('the photo is as big as on the watch page', box('#panel .hero')[2:] == q[2:] and q[2] == q[3], [box('#panel .hero'), q]); a.js('closeSheet()'); a.wait(500)
    # a wrist check saved elsewhere
    a.tap('#homeView .hbig [data-wlog]'); a.wait(500); a.tap('[data-wsadd=d]'); a.wait(300); a.tap('[data-wsclose].wsdone,.wsdone'); a.wait(600); ok('a wrist check saved the usual way: gone too', not there()); a.js("wristCheck('d')"); a.wait(400); ok('  taken back: there again', there())
    # pulling
    ok('pulling Home down says what happens', drag(200, 420, 200, 530) == 'Release'); a.wait(300); ok('  letting go opens the card', a.js("document.querySelector('#pick').classList.contains('open')")); idle(); a.pg.touchscreen.tap(195, 110); shut()
    ok('a short pull does nothing', drag(200, 420, 200, 470) == 'Pick' and a.js("document.querySelector('#pick').className") == 'pick' and a.text('#pkTab .pkgo') == 'Today’s watchPick'); drag(195, 727, 195, 620); a.wait(300); ok('the button itself can be pushed up', a.js("document.querySelector('#pick').classList.contains('open')")); idle(); a.pg.touchscreen.tap(195, 110); shut()
    drag(195, 727, 195, 777); a.wait(400); ok('pushed down behind the menu it hides until tomorrow', not there() and a.toast() == 'Hidden until tomorrow' and box('#homeView .ltitle') == t, a.toast()); a.pg.reload(); a.wait(900); ok('  also after a restart', not there())
    a.pg.clock.fast_forward(16 * 3600 * 1000); a.wait(500); ok('  the next day it is back', there(), a.js('new Date().toString()'))
    # the cross (owner, Dec 31 2026)
    x, m = box('#pkTab .pkno'), box('#pkTab .pkgo'); ok('its ✕ stands at the right end, wide enough for a finger', x[2] >= 44 and abs(x[0] + x[2] - k[0] - k[2]) < .2 and abs(m[0] + m[2] - x[0]) < .2 and a.js("document.querySelector('.pkno').getAttribute('aria-label')") == 'Hide until tomorrow', [m, x, k])
    y = box('#pkTab .pkb'); ok('a blue Pick stands before it, as high as a chip, and says what to tap', y[3] == 30 and abs(y[1] - k[1] - (k[3] - 30) / 2) < .2 and abs(x[0] - y[0] - y[2] - 11) < .2 and a.js("(()=>{const f=s=>getComputedStyle(document.querySelector(s)).backgroundColor;return f('.pkb')===f('.hbig .hwlog')})()"), [y, k, x]); a.pg.touchscreen.tap(y[0] + y[2] / 2, y[1] + y[3] / 2); idle(); ok('  it opens the card, no watch is named before', a.js("document.querySelector('#pick').className") == 'pick open'); a.pg.touchscreen.tap(195, 110); shut()
    a.tap('#pkTab .pkno'); a.wait(600); q = box('#toast'); ok('  a tap on it hides the button until tomorrow and opens nothing', not there() and a.toast() == 'Hidden until tomorrow' and a.js("document.querySelector('#pick').className") == 'pick', a.toast()); a.tap('#toastBtn', 'Undo'); a.wait(500); ok('  Undo brings it back, the message stood above it', there() and box('#pkTab') == k and q[1] + q[3] <= k[1] - 10, [q, k])
    # Profile
    home = lambda: (a.js("document.querySelector('#tabs [data-tab=home]').click()"), a.wait(500)); sw = '#settingsView [data-pick]'; on = lambda: a.js("s=>document.querySelector(s).getAttribute('aria-checked')", sw)
    # the notes of Profile's sections: an ⓘ at each heading (owner, Dec 31 2026)
    a.tap('.hprof'); a.wait(500); open_ = lambda: a.js("[...document.querySelectorAll('.inote')].filter(e=>e.checkVisibility({opacityProperty:true})).map(e=>e.textContent.slice(0,11)).join()"); r = a.js("[...document.querySelectorAll('#settingsView .bub')].filter(e=>e.offsetWidth).map(e=>{const R=x=>e.querySelector(x).getBoundingClientRect(),i=R('.ibtn'),h=R('h3'),c=R('.form');return [e.querySelectorAll('.ibtn').length,c.right-i.right,(i.top+i.bottom-h.top-h.bottom)/2]})")
    ok('every section of Profile has an ⓘ at its heading, 16 from the edge, no note under it', len(r) == 7 and all(x[0] == 1 and abs(x[1] - 16) < .2 and abs(x[2]) < .6 for x in r) and not a.js("document.querySelector('#settingsView .bp')") and open_() == '', r)
    q = a.js("(()=>{const r=document.querySelector('.ibtn').getBoundingClientRect();return [r.x+10,r.y+10]})()"); a.pg.touchscreen.tap(*q); a.wait(500); ok('  a tap shows the text', open_() == 'Meetup mode', open_()); z = a.js("document.querySelector('[data-meetup]').getAttribute('aria-checked')"); a.pg.touchscreen.tap(60, q[1] + 40); a.wait(500); ok('  a tap beside only closes it', open_() == '' and a.js("document.querySelector('[data-meetup]').getAttribute('aria-checked')") == z)
    a.pg.touchscreen.tap(*q); a.wait(400); a.pg.touchscreen.tap(*q); a.wait(400); ok('  a second tap on it too', open_() == ''); a.pg.touchscreen.tap(*q); a.wait(400); a.js("document.querySelector('#scr').scrollTop=80"); a.wait(500); ok('  and a scroll', open_() == ''); a.js("document.querySelector('#scr').scrollTop=0"); a.wait(200)
    ok('the switch in Profile is on', on() == 'true'); ok('  it has the same name as the bar on Home', a.js("s=>document.querySelector(s).getAttribute('aria-label')+'|'+document.querySelector(s).previousElementSibling.textContent+'|'+document.querySelector('#pkTab b').textContent", sw) == '|'.join(['Today’s watch'] * 3)); a.tap(sw); a.wait(200); ok('  off', on() == 'false'); home(); ok('  the button is gone, the title where it was', not there() and box('#homeView .ltitle') == t); a.pg.reload(); a.wait(900); ok('  also after a restart', not there())
    a.tap('.hprof'); a.wait(500); a.tap(sw); home(); ok('  on again', there())
    a.js("(async()=>{for(const i of['b','c','d','e']){const{id,...w}=app.watches.find(x=>x.id===i);await write(i,{...w,status:'sold'})}})()"); a.wait(500); ok('one watch in the collection: nothing to pick', not there())
    a.restore(dict(app='watchbox', v=2, prefs=dict(currency='CZK', pick=False), watches=ws, photos={})); ok('the switch comes back from a backup', not there()); a.tap('.hprof'); a.wait(500); a.tap(sw); home()
    a.tap('#pkTab'); idle(); place = lambda: (lambda c, q: [round(x) for x in (c[0], c[2], c[1] + c[3], q[0], q[2], q[3], q[1] - c[1])])(box('.pkc'), box('.pksq')); up = place(); a.pg.touchscreen.tap(195, 110); shut(); a.pg.set_viewport_size(dict(width=844, height=390)); a.wait(700); a.inset(0, 0, 54, 34); a.wait(200)
    a.js("document.querySelector('#pkTab').click()"); idle(); ok('phone turned on its side: the same card', place() == up, [up, place()]); ok('no errors', not a.errors, a.errors); a.close()
    a = App(b, s, dict(app='watchbox', v=2, prefs=dict(currency='CZK'), watches=[dict(w, model=long) for w in ws], photos={}), w=320, h=568, clock=T, safe=(20, 0)); a.tap('#pkTab'); idle(); c = box('.pkc'); ok('a small phone: the card with a long name fits under the status bar', c[1] >= 20, c)
    a.tap('[data-pkwear]'); shut(); a.tap('#toastBtn', 'Undo'); a.wait(500); a.js("toast('Wrist check saved for today',()=>{})"); a.wait(700); m, k = box('#toast'), box('#pkTab'); ok('  messages stand above the button', k and m[1] + m[3] <= k[1] - 8, [m, k]); ok('  no errors', not a.errors, a.errors); b.close()


JOBS = [(opening, ()), (photo_and_tick, ()), (lookup, ()), (odd_files, ()), (everyday, (390, 844)), (everyday, (320, 568)), (service, ()), (warranty, ()), (reminders, ()), (sold_list, ()), (logo, ()), (pick, ()), (watch_calendar, ()), (margins, ()), (accuracy, ()), (shown, ()), (timegrapher, ()), (backup, ()), (everything, ()), (stranger, ())] + [(dates, (z,)) for z in ('Pacific/Kiritimati', 'Pacific/Apia', 'Pacific/Pago_Pago', 'Europe/Bratislava')]
if __name__ == '__main__': run('app', JOBS)
