# Shared by app.py and screens.py: the app on a small web server of its own, invented watches and pictures, taps, a runner.
# The lookup service is always made up here (no test ever reaches the real one) and no real person's data are used.
import base64, datetime, http.server, json, multiprocessing, os, shutil, struct, sys, tempfile, threading, time, traceback, zlib
from playwright.sync_api import sync_playwright

os.environ['TZ'] = 'Europe/Bratislava'; time.tzset()  # the made-up phone's own clock, wherever the tests run (GitHub's computers are in UTC)
ROOT = os.environ.get('APP') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # APP=folder tests another version of the app
CHROME = os.environ.get('CHROME') or shutil.which('google-chrome') or shutil.which('google-chrome-stable') or shutil.which('chromium')
SOURCE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

# The app keeps its functions to itself; the copy on the test server also puts these on the page, so that a test can start a screen directly.
HOOK = '''Object.assign(window,{addJournal,autoFill,cleanPhotos,delJournal,exportBackup,importBackup,importWorn,markBought,markSold,save,startAdd,wipeAll,wristCheck,write});
window.app={okYmd:x=>okYmd(x),get watches(){return watches},get editing(){return editing},get busy(){return fillBusy},get prefs(){return prefs},get tg(){return TGM},get meta(){return META},photo(m){photoMode=m},edit(id){showEditor(watches.find(w=>w.id===id))},range:t=>tgRange(t),pick:n=>{const c={};for(let i=0;i<n;i++){PK.seen=new Set();const w=pkChoose();c[w.id]=(c[w.id]||0)+1}PK.seen=new Set();return c},plan:t=>notePlan(t),sync:x=>noteSync(x),note:o=>{META.note=o;return saveMeta()},kv:(k,v)=>v===undefined?IDB.get('kv',k):IDB.put('kv',k,v),due(){return watches.flatMap(w=>svcDue(w).map(e=>w.id+':'+e.id))}};
'''
ANCHOR = 'function showEditor(w,dr){'
assert SOURCE.count(ANCHOR) == 1, 'index.html changed: the tests hook in before ' + ANCHOR


class Site:
    """The app at an address of its own. mode: ok, 404, 500 (GitHub answers with an error page), slow (after 8 s), off (no internet)."""
    def __init__(self, hook=True):
        self.html, self.mode = SOURCE.replace(ANCHOR, HOOK + ANCHOR) if hook else SOURCE, 'ok'
        self.dir = tempfile.mkdtemp(prefix='watchbox-')
        for f in ('sw.js', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'apple-touch-icon.png'): shutil.copy(os.path.join(ROOT, f), self.dir)
        site = self

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a): super().__init__(*a, directory=site.dir)
            def log_message(self, *a): pass
            def do_GET(self):
                path = self.path.split('?')[0]
                if site.mode == 'off': self.close_connection = True; return self.connection.shutdown(2)
                if site.mode == 'slow': time.sleep(8)
                if site.mode in ('404', '500'): return self.answer(int(site.mode), b'<!doctype html><title>Site not found</title><h1>Unicorn!</h1>', 'text/html')
                if path in ('/', '/index.html'): return self.answer(200, site.html.encode(), 'text/html; charset=utf-8')
                super().do_GET()
            def answer(self, code, body, kind):
                self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body))); self.end_headers()
                try: self.wfile.write(body)
                except OSError: pass
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler); self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.home = f'http://127.0.0.1:{self.server.server_port}/'; self.url = self.home + 'index.html'
    def close(self): self.server.shutdown(); self.server.server_close(); shutil.rmtree(self.dir, ignore_errors=True)


def png(w, h, dial=(40, 70, 110), back=(225, 222, 215)):
    """a picture of a round dial"""
    r, rows = min(w, h) * .42, []
    for y in range(h):
        d = r * r - (y - h / 2) ** 2; half = int(d ** .5) if d > 0 else 0; left = w // 2 - half
        rows.append(b'\0' + bytes(back) * left + bytes(dial) * (2 * half) + bytes(back) * (w - left - 2 * half))
    chunk = lambda k, x: struct.pack('>I', len(x)) + k + x + struct.pack('>I', zlib.crc32(k + x))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(rows), 6)) + chunk(b'IEND', b'')
data_url = lambda b, kind='image/png': f'data:{kind};base64,' + base64.b64encode(b).decode()
DIALS = [(30, 60, 110), (25, 80, 60), (90, 30, 40), (30, 30, 34), (200, 160, 70), (120, 130, 140)]


def day(n=0, start=None): return ((start or datetime.date.today()) + datetime.timedelta(days=n)).isoformat()


def box():
    """a backup with every kind of watch: all fields, no photo, wishlist, sold, very long names, deleted, planned service"""
    full = dict(produced='2023–present', origin='Switzerland', about='A diving watch with a ceramic bezel and a long power reserve.', caliber='L888.5', baseMovement='ETA A31.L11', movement='Automatic', frequency='25200', hz='3.5', powerReserve='72',
                jewels='21', functions='Date', accuracy='±5 s/d', hacking='Yes', handWinding='Yes', certification='None', caseSize='41', thickness='11.9', lugWidth='21', material='Stainless steel', bezel='Ceramic, unidirectional', crystal='Sapphire',
                caseBack='Solid', waterResistance='300', strap='Steel bracelet', clasp='Folding, micro-adjust')
    ws = [
        dict(id='w1', brand='Tissot', model='Seastar 1000', ref='T120.407.11.041.00', status='collection', styles='Diver, Everyday', photos=['a0', 'a1', 'a2'], paid='18500', retail='21900', acquired='2025-03-14', warranty='2030-03-14', source='Shop', condition='Excellent',
             boxPapers='Full set', serial='TEST-0001', year='2024', notes='A test watch.', worn=[day(-n) for n in range(2, 13)], lastService='2026-06-01', tg=[dict(at='2026-11-02T10:00:00Z', rate=3.4, amp=281, be=.3, pos='Dial up')],
             events=[dict(id='e1', d='2026-06-01', k='service', n='Regulated'), dict(id='e2', d='2026-08-12', k='note', n='New strap ordered'), dict(id='p1', d=day(20), k='service', n='Pressure test and new gaskets'), dict(id='b1', d='2026-05-02', k='battery', n=''), dict(id='s1', d='2026-07-02', k='strap', n='Tropic rubber')], **full),
        dict(id='w2', brand='Certina', model='DS Action', ref='C032.407.11.051.00', status='collection', styles='Diver', photos=['a3'], paid='14000', retail='16500', acquired='2025-09-01', worn=[day(-20), day(-21)], **full),
        dict(id='w3', brand='Casio', model='F-91W', status='collection', styles='Everyday, Vintage', photos=['a4'], paid='450', retail='500', worn=[day(-1)]),
        dict(id='w4', brand='Seiko', model='Chronograph', ref='SSB401', status='collection', styles='Chronograph', photos=['a5'], paid='6900', worn=[day(-1)], events=[dict(id='p2', d=day(300), k='service', n='')]),
        dict(id='w5', brand='Hamilton', model='Khaki Aviation', status='collection', styles='Field', paid='11900', notes='Long note ' + 'lorem ipsum dolor sit amet ' * 8),
        dict(id='w6', brand='Tudor', model='Ranger', ref='M79950', status='wishlist', styles='Field', retail='82000', photos=['a1'], **full),
        dict(id='w7', brand='Omega', model='Speedmaster Professional Moonwatch', status='wishlist', styles='Chronograph', retail='189000'),
        dict(id='w8', brand='Seiko', model='SKX009', status='sold', styles='Diver', paid='5000', soldAt='2025-11-20', photos=['a2']),
        dict(id='w9', brand='A. Lange & Söhne', model='Grand Lange 1 Moon Phase “25th Anniversary” Limited Edition', ref='139.044 / LS1394AD-XXL-0099', status='collection', styles='Dress, Everyday, Chronograph, Diver, Field, Pilot', paid='12345678.9', retail='23456789.5', year='2023'),
        dict(id='w10', brand='Fossil', model='Old one', status='deleted', deletedAt=datetime.datetime.now().isoformat(), deletedFrom='collection')]
    return dict(app='watchbox', v=2, prefs=dict(currency='CZK', accent='orange', name='Test'), watches=ws, photos={f'a{i}': data_url(png(420, 420, c)) for i, c in enumerate(DIALS)})


class App:
    """one phone with the app open"""
    ALL = "new Promise(r=>{const q=indexedDB.open('watchbox');q.onsuccess=()=>{const out=[],c=q.result.transaction('watches').objectStore('watches').openCursor();c.onsuccess=()=>{const x=c.result;if(!x){q.result.close();return r(out)}out.push({id:x.key,...x.value});x.continue()}}})"
    def __init__(self, browser, site, data=None, w=390, h=844, scheme='light', specs=None, clock=None, safe=(47, 34), open_=True, csp=True, **k):
        self.site, self.errors, self.sent, self.answer = site, [], [], specs or (lambda q: {'ok': False, 'error': 'empty'}); self.phoned, self.push, self.key = [], {'ok': True}, 'KEY-1'
        self.c = browser.new_context(**{**dict(viewport={'width': w, 'height': h}, color_scheme=scheme, has_touch=True, is_mobile=True, timezone_id='Europe/Bratislava', locale='en-GB'), **k})
        self.c.route('**/*.workers.dev/**', self._service)
        self.pg = self.c.new_page(); self.pg.on('pageerror', lambda e: self.errors.append(str(e)[:300]))
        if csp: self.pg.on('console', lambda m: self.errors.append(m.text[:300]) if 'Content Security Policy' in m.text else None)
        self.cdp = self.c.new_cdp_session(self.pg)
        if safe: self.inset(*safe)
        if clock: self.pg.clock.install(time=clock)
        if open_: self.go()
        if data: self.restore(data)
    def _service(self, r):
        if '?push' in r.request.url: # the notification service: gives its key, takes the phone's address and times
            q = json.loads(r.request.post_data) if r.request.method == 'POST' else None; self.phoned.append(q)
            a = self.push if self.push == 'offline' or not self.push['ok'] else {'ok': True, 'key': self.key} if q is None else {'ok': True} if q['key'] == self.key else {'ok': False, 'error': 'key'}
            return r.abort() if a == 'offline' else r.fulfill(status=200, content_type='application/json', body=json.dumps(a))
        if r.request.method != 'POST': return r.fulfill(status=200, content_type='application/json', body='{}')
        q = json.loads(r.request.post_data); self.sent.append(q); a = self.answer(q)
        if a is None: self.held = r # the test answers later
        elif a == 'offline': r.abort()
        else: r.fulfill(status=a.pop('status', 200) if isinstance(a, dict) else 200, content_type='application/json', body=json.dumps(a))
    def inset(self, top, bottom, left=0, right=0):
        self.cdp.send('Emulation.setSafeAreaInsetsOverride', {'insets': dict(top=top, topMax=top, bottom=bottom, bottomMax=bottom, left=left, leftMax=left, right=right, rightMax=right)})
    def js(self, code, *a): return self.pg.evaluate(code, *a)
    def wait(self, ms): self.pg.wait_for_timeout(ms)
    def until(self, code, s=12, *a): self.pg.wait_for_function(code, *a, timeout=s * 1000)
    def go(self): self.pg.goto(self.site.url); self.until("document.querySelector('#homeView .haddw')?.offsetParent"); self.wait(250)
    def restore(self, data):
        self.js("document.querySelector('.hprof').click()"); self.wait(250)
        self.pg.set_input_files('#impfile', dict(name='backup.json', mimeType='application/json', buffer=(data if isinstance(data, str) else json.dumps(data)).encode()))
        self.until("document.querySelector('#confirm.open')||document.querySelector('#toastMsg').textContent.startsWith('Import')"); self.wait(100); self.js("document.querySelector('#confirm.open #cOk')?.click()")  # an empty app asks nothing
        self.until("document.querySelector('#toastMsg').textContent.startsWith('Imported')", 60); self.pg.reload(); self.until("document.querySelector('#homeView .haddw')?.offsetParent"); self.wait(350)
        self.js("document.querySelector('[data-nclose]')?.click()")
    def watches(self): return {w['id']: w for w in self.js(self.ALL)}
    def named(self, model): return [w for w in self.watches().values() if w.get('model') == model]
    def toast(self): return self.js("document.querySelector('#toast').classList.contains('show')?document.querySelector('#toastMsg').textContent:''")
    def text(self, css): return self.js("s=>document.querySelector(s)?.textContent??''", css)
    def seen(self, css):
        """really on the screen: the picture changes when it goes away (a tap in a test reaches a dialog even when a page is drawn over it)"""
        r = self.js("s=>{const b=document.querySelector(s)?.getBoundingClientRect();return b&&b.width?{x:b.x,y:b.y,width:b.width,height:b.height}:null}", css)
        if not r: return False
        hide = "([s,o])=>{const x=document.querySelector(s).style;x.transition=o?'none':'';x.opacity=o}"; one = self.pg.screenshot(clip=r); self.js(hide, [css, '0']); two = self.pg.screenshot(clip=r); self.js(hide, [css, '']); return one != two
    def tab(self, name): self.tap(f'#tabs [data-tab="{name}"]'); self.wait(350)
    def tap(self, css, text=None):
        """a real tap in the middle of the first visible one; fails when it doesn't show up in 5 s or something else lies over it"""
        find = """([s,t])=>{const e=[...document.querySelectorAll(s)].find(x=>x.checkVisibility({opacityProperty:true,visibilityProperty:true})&&(!t||x.textContent.trim().includes(t)));if(!e)return 'not there';
          let r=e.getBoundingClientRect();if(r.top<0||r.bottom>innerHeight||r.left<0||r.right>innerWidth){e.scrollIntoView({block:'center',inline:'center'});r=e.getBoundingClientRect()}
          const x=r.left+r.width/2,y=r.top+r.height/2,h=document.elementFromPoint(x,y);return h&&(e===h||e.contains(h)||h.contains(e)&&h.tagName==='LABEL')?[x,y]:'covered by '+(h?h.outerHTML.slice(0,90):'nothing')}"""
        for i in range(50):
            p = self.js(find, [css, text])
            if not isinstance(p, str): break
            self.wait(100)
        else: raise AssertionError(f'tap on {css} {text or ""}: {p}')
        self.pg.touchscreen.tap(*p); self.wait(60)
    def type(self, css, value): self.pg.fill(css, value); self.js("s=>document.querySelector(s).dispatchEvent(new Event('change',{bubbles:true}))", css)
    def leave(self): self.js("document.querySelector('#sheet.open #wform')?leaveEdit():closeSheet()"); self.wait(150); self.js("document.querySelector('#confirm.open #cOk')?.click()"); self.wait(350)
    def close(self): self.c.close()


class Checks:
    def __init__(self): self.n, self.bad = 0, []
    def __call__(self, name, good, info=''):
        self.n += 1
        if not good: self.bad.append(f'{name}   {str(info)[:500]}')


def launch(p, *args): return p.chromium.launch(executable_path=CHROME, args=list(args))


def _one(job):
    """one test in a process of its own"""
    f, a = job; ok, t = Checks(), time.time()
    try:
        with sync_playwright() as p: f(p, ok, *a)
    except Exception as e:
        ok.n += 1; ok.bad.append('stopped: ' + ' '.join(str(e).split())[:400] + ' | ' + ' < '.join(f'{x.name}:{x.lineno}' for x in reversed(traceback.extract_tb(e.__traceback__)) if 'tests' in x.filename))
    return f.__name__ + (' ' + ' '.join(map(str, a)) if a else ''), ok.n, ok.bad, round(time.time() - t)


def run(title, jobs):
    """runs the tests side by side, prints what failed and ends with an error if anything did"""
    want = sys.argv[1:]; jobs = [j for j in jobs if not want or any(w in ' '.join([j[0].__name__, *map(str, j[1])]) for w in want)]; total = failed = 0
    with multiprocessing.get_context('spawn').Pool(min(4, os.cpu_count() or 2), maxtasksperchild=1) as pool:
        for name, n, bad, s in pool.imap_unordered(_one, jobs):
            total += n; failed += len(bad); print(f'{"FAIL" if bad else "ok  "} {name} ({n} checks, {s} s)', flush=True)
            for b in bad: print('     ' + ('::error::' if os.environ.get('GITHUB_ACTIONS') else '') + b, flush=True)
    print(f'{title}: {total - failed} passed, {failed} failed'); sys.exit(1 if failed or not total else 0)
