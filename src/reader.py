import json, os, glob, sys, subprocess, datetime, re
ROOT = os.path.expanduser('~/.claude/projects')
# Daybook used to be called Morning start: move its folders once and leave the old names as links
for _p in ('~/.config', '~/Library/Caches'):
    _o, _n = os.path.expanduser(_p + '/morning-start'), os.path.expanduser(_p + '/daybook')
    try:
        if os.path.isdir(_o) and not os.path.islink(_o) and not os.path.exists(_n): os.rename(_o, _n); os.symlink(_n, _o)
    except OSError: pass
CACHE_DIR = os.path.expanduser('~/Library/Caches/daybook')
CACHE = os.path.join(CACHE_DIR, 'cache.json')
SKIP = ('<scheduled-task', '<task-notification', '<side-sessions-event', '<wake', '<local-command',
        '<command-name', '<command-message', '<bash-stdout', '<bash-stderr', 'Caveat:')
BAD_ORIGIN = ('task_notification', 'peer', 'scheduled')
try:
    c = json.load(open(CACHE))
    if c.get('v') != 4: raise ValueError
except Exception:
    c = {'v': 4, 'files': {}, 'days': {}, 'titles': {}}
files, days, titles = c['files'], c['days'], c.setdefault('titles', {})

def day(d):
    return days.setdefault(d, {'p': [], 'out': 0, 'all': 0})

def text_of(m):
    if isinstance(m, str): return m, False
    if not isinstance(m, list): return '', False
    if any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in m): return '', True
    return ' '.join(b.get('text', '') for b in m if isinstance(b, dict) and b.get('type') == 'text'), False

def local(ts):
    t = datetime.datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone()
    return t.strftime('%Y-%m-%d'), t.hour * 60 + t.minute

for path in glob.glob(os.path.join(ROOT, '**', '*.jsonl'), recursive=True):
    try: size = os.path.getsize(path)
    except OSError: continue
    st = files.get(path, {'o': 0, 'id': ''})
    if size < st['o']: st = {'o': 0, 'id': ''}
    if size == st['o']: files[path] = st; continue
    proj = os.path.relpath(path, ROOT).split(os.sep)[0]
    sid = proj + '/' + os.path.basename(path)[:-6]
    f = open(path, 'rb')
    f.seek(st['o'])
    end = 0
    for line in f:
        if not line.endswith(b'\n'): break
        end += len(line)
        if b'-title"' in line:
            try:
                d = json.loads(line); tt = d.get('type')
                if tt in ('custom-title', 'ai-title'): titles.setdefault(sid, {})['c' if tt == 'custom-title' else 'a'] = d.get('customTitle') or d.get('aiTitle') or ''
            except Exception: pass
            continue
        isu = b'"type":"user"' in line
        if not isu and b'"type":"assistant"' not in line: continue
        try: d = json.loads(line)
        except Exception: continue
        t, ts = d.get('type'), d.get('timestamp')
        if not ts: continue
        if t == 'assistant':
            m = d.get('message') or {}
            mid = m.get('id') or d.get('requestId') or ''
            if mid and mid == st['id']: continue
            st['id'] = mid
            u = m.get('usage') or {}
            dd, _ = local(ts)
            o = u.get('output_tokens') or 0
            e = day(dd)
            e['out'] += o
            e['all'] += o + (u.get('input_tokens') or 0) + (u.get('cache_creation_input_tokens') or 0) + (u.get('cache_read_input_tokens') or 0)
        elif t == 'user':
            if d.get('isMeta') or d.get('isSidechain') or d.get('promptSource') == 'system': continue
            if d.get('turnOrigin') in BAD_ORIGIN: continue
            txt, tool = text_of((d.get('message') or {}).get('content'))
            if tool: continue
            if d.get('turnOrigin') != 'human' and (not txt.strip() or txt.lstrip().startswith(SKIP)): continue
            if txt.lstrip().startswith(SKIP): continue
            dd, mins = local(ts)
            e = day(dd)
            e['p'].append(mins)
            e.setdefault('pp', {}).setdefault(proj, []).append(mins)
            e.setdefault('ps', {}).setdefault(sid, []).append(mins)
    f.close()
    st['o'] += end
    files[path] = st

for p in list(files):
    if not os.path.exists(p): del files[p]
for d in days.values():
    d['p'] = sorted(set(d['p']))
    for k in d.get('pp', {}): d['pp'][k] = sorted(set(d['pp'][k]))
    for k in d.get('ps', {}): d['ps'][k] = sorted(set(d['ps'][k]))
cutoff = (datetime.date.today() - datetime.timedelta(days=400)).isoformat()
for k in [k for k in days if k < cutoff]: del days[k]

screen = None
try:
    log = subprocess.run(['pmset', '-g', 'log'], capture_output=True, text=True, timeout=20).stdout
    today = datetime.date.today().isoformat()
    for l in log.splitlines():
        if l.startswith(today) and 'Display is turned on' in l:
            hh, mm = int(l[11:13]), int(l[14:16])
            if hh >= 5: screen = hh * 60 + mm; break
except Exception:
    pass

os.makedirs(CACHE_DIR, exist_ok=True)
tmp = CACHE + '.tmp'
json.dump(c, open(tmp, 'w'))
os.replace(tmp, CACHE)

import time, urllib.request, csv
def local_tz():
    try: return os.path.realpath('/etc/localtime').split('zoneinfo/')[1]
    except Exception: return 'UTC'
TZ = local_tz()
X = lambda p: os.path.expanduser(p)
try: cfg = json.load(open(X('~/.config/daybook/config.json')))
except Exception: cfg = {}
FORCE = os.environ.get('DAYBOOK_FORCE') == '1'

def cached(name, ttl, fn, ok=lambda v: True):
    path = os.path.join(CACHE_DIR, name + '.json')
    try:
        old = json.load(open(path))
        if not FORCE and time.time() - old['at'] < ttl and ok(old['v']): return old['v']
    except Exception: old = None
    try:
        v = fn()
        if 'error' not in v: json.dump({'at': time.time(), 'v': v}, open(path, 'w'))
        return v
    except Exception as e:
        return {'error': str(e)[:300], 'stale': old['v'] if old else None, 'stale_at': old['at'] if old else None}

def posthog():
    p = cfg['posthog']
    kf = X(p.get('key_file', '~/.config/daybook/posthog-key'))
    if not os.path.exists(kf): return {'error': 'no key'}
    key = open(kf).read().strip()
    q = ("SELECT properties.$host AS h,"
         " countIf(event = '$pageview' AND timestamp > now() - INTERVAL 7 DAY) AS v7,"
         " countIf(event = '$pageview' AND timestamp <= now() - INTERVAL 7 DAY) AS p7,"
         " countIf(event = '$pageview' AND toDate(toTimeZone(timestamp, '" + TZ + "')) = toDate(toTimeZone(now(), '" + TZ + "'))) AS vt,"
         " uniqIf(properties.$session_id, event = '$pageview' AND timestamp > now() - INTERVAL 7 DAY) AS s7,"
         " countIf(event = 'Form Submit' AND timestamp > now() - INTERVAL 7 DAY) AS f7,"
         " countIf(event = 'Booking' AND timestamp > now() - INTERVAL 7 DAY) AS b7,"
         " toUnixTimestamp(min(timestamp)) AS t0"
         " FROM events WHERE timestamp > now() - INTERVAL 14 DAY AND event IN ('$pageview', 'Form Submit', 'Booking')"
         " GROUP BY h")
    sites = p.get('sites', {})
    if isinstance(sites, list): sites = {s: '@current' for s in sites}
    out, missing, errors = {}, [], []
    for pid in sorted(set(str(v) for v in sites.values() if v)):
        req = urllib.request.Request(p['host'].rstrip('/') + '/api/projects/%s/query/' % pid,
            data=json.dumps({'query': {'kind': 'HogQLQuery', 'query': q}}).encode(),
            headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        try: r = json.load(urllib.request.urlopen(req, timeout=40))
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf8', 'replace')
            try: msg = json.loads(body).get('detail') or body
            except Exception: msg = body
            errors.append('PostHog %s: %s' % (e.code, str(msg).split('\n')[0][:120]))
            continue
        for row in r.get('results', []):
            h = (row[0] or '').replace('www.', '')
            if str(sites.get(h)) != pid: continue
            v = dict(zip(['v7', 'p7', 'vt', 's7', 'f7', 'b7', 't0'], row[1:]))
            if h in out: out[h] = {k: min(out[h][k], v[k]) if k == 't0' else out[h][k] + v[k] for k in v}
            else: out[h] = v
    qd = ("SELECT properties.$host AS h, toString(toDate(toTimeZone(timestamp, '" + TZ + "'))) AS d, count() AS n"
          " FROM events WHERE event = '$pageview' AND timestamp > now() - INTERVAL 120 DAY GROUP BY h, d")
    for pid in sorted(set(str(v) for v in sites.values() if v)):
        req = urllib.request.Request(p['host'].rstrip('/') + '/api/projects/%s/query/' % pid,
            data=json.dumps({'query': {'kind': 'HogQLQuery', 'query': qd}}).encode(),
            headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        try: r = json.load(urllib.request.urlopen(req, timeout=40))
        except Exception: continue
        for h, d, n in r.get('results', []):
            h = (h or '').replace('www.', '')
            if h in out and str(sites.get(h)) == pid: out[h].setdefault('daily', {})[d] = out[h].get('daily', {}).get(d, 0) + n
    missing = [s for s, v in sites.items() if not v]
    if errors and not out: raise Exception(errors[0])
    return {'sites': out, 'missing': missing, 'errors': errors}

def plaus_daily():
    # Plausible "export data" zips in Downloads (e.g. example_com_20261126.zip) hold daily visitor rows.
    # The newest zip per site wins; the export's own day is left out because it is only part of a day.
    import zipfile, io
    # The app itself may not be allowed into Downloads, so every export read is also kept in
    # ~/.config/daybook/plaus-daily.json, and zips can be dropped into ~/.config/daybook/plausible/ too.
    keep = X('~/.config/daybook/plaus-daily.json')
    try: saved = json.load(open(keep)).get('daily', {})
    except Exception: saved = {}
    best = {}
    for p in glob.glob(X('~/Downloads/*.zip')) + glob.glob(X('~/.config/daybook/plausible/*.zip')):
        m = re.match(r'^([a-z0-9-]+(?:_[a-z0-9-]+)+)_(\d{8})\.zip$', os.path.basename(p))  # example_com_20261126.zip; a zip without Plausible's visitors file is skipped below
        if m and m.group(2) > best.get(m.group(1), ('', ''))[0]: best[m.group(1)] = (m.group(2), p)
    out = {}
    for key, (stamp, p) in best.items():
        site = key.replace('_', '.')
        try:
            with zipfile.ZipFile(p) as z:
                name = next((n for n in z.namelist() if re.match(r'^imported_visitors_.*\.csv$', n)), None)
                if not name: continue
                day = stamp[:4] + '-' + stamp[4:6] + '-' + stamp[6:]
                rows = csv.DictReader(io.TextIOWrapper(z.open(name), encoding='utf-8'))
                out[site] = {r['date']: int(r['pageviews'] or 0) for r in rows if r.get('date') and r['date'] < day}
        except Exception: continue
    merged = {k: dict(v) for k, v in saved.items()}
    for site, days in out.items(): merged[site] = {**merged.get(site, {}), **days}
    if merged != saved:
        try:
            tmp = keep + '.tmp'; json.dump({'note': 'Daily pageviews from Plausible exports, kept by Daybook.', 'daily': merged}, open(tmp, 'w')); os.replace(tmp, keep)
        except Exception: pass
    return merged

def navbar():
    n = cfg['navbar']
    sql = ("SELECT status, COUNT(*) AS n, SUM(posted_at > datetime('now','-7 days')) AS w FROM xposts GROUP BY status;"
           " SELECT name, substr(error, 1, 200) AS error, offered_at FROM xposts WHERE status = 'failed' ORDER BY offered_at DESC LIMIT 1;"
           " SELECT name, offered_at FROM xposts WHERE status = 'offered' LIMIT 1;"
           " SELECT status, COUNT(*) AS n, SUM(created_at > datetime('now','-7 days')) AS w FROM subscribers GROUP BY status;"
           " SELECT date(created_at) AS d, COUNT(*) AS n FROM subscribers WHERE status = 'confirmed' GROUP BY d;"
           " SELECT date(posted_at) AS d, COUNT(*) AS n FROM xposts WHERE status = 'posted' AND posted_at IS NOT NULL GROUP BY d;")
    env = dict(os.environ, CLOUDFLARE_ACCOUNT_ID=n['account'])
    src = " SELECT COALESCE(source, 'site') AS s, COUNT(*) AS n FROM subscribers WHERE status = 'confirmed' GROUP BY s;"
    run = lambda q: subprocess.run([X(n['wrangler']), 'd1', 'execute', n['database'], '--remote', '--json', '--command', q],
        capture_output=True, text=True, timeout=90, env=env)
    r = run(sql + src)
    if r.returncode != 0: r = run(sql)  # older table without a source column
    if r.returncode != 0:
        msg = (r.stderr or r.stdout).strip()
        try: msg = json.loads(r.stdout)['error']['text']
        except Exception: msg = msg.splitlines()[-1] if msg else 'wrangler failed'
        if 'CLOUDFLARE_API_TOKEN' in msg or 'not authenticated' in msg.lower(): msg = 'Cloudflare is logged out: run npx wrangler login.'
        raise Exception(msg)
    res = [x['results'] for x in json.loads(r.stdout)]
    return {'posts': {x['status']: {'n': x['n'], 'w': x['w'] or 0} for x in res[0]},
            'failed': res[1][0] if res[1] else None, 'offered': res[2][0] if res[2] else None,
            'subs': {x['status']: {'n': x['n'], 'w': x['w'] or 0} for x in res[3]},
            'subs_daily': {x['d']: x['n'] for x in res[4] if x['d']}, 'posts_daily': {x['d']: x['n'] for x in res[5] if x['d']},
            'subs_source': {x['s']: x['n'] for x in res[6]} if len(res) > 6 else {}}

def launch():
    root = X(cfg['launch_archive']['path'])
    today = datetime.date.today()
    week = time.time() - 7 * 86400
    L = os.path.join(root, 'data', 'launches')
    dirs = [os.path.join(L, d) for d in os.listdir(L) if os.path.isdir(os.path.join(L, d))]
    born = [os.stat(d).st_birthtime for d in dirs]
    due = 0
    with open(os.path.join(root, 'numbers.csv')) as f:
        for row in csv.DictReader(f):
            if row.get('due') and row['due'] <= today.isoformat() and not row.get('read_on'): due += 1
    log = os.path.join(root, 'data', 'capture-run.log')
    step = None
    for l in open(os.path.join(root, 'docs', 'PLAN.md')):
        if l.startswith('## Step') and '(done' not in l: step = l[3:].strip(); break
    git = subprocess.run(['git', '-C', root, 'log', '-1', '--format=%ct'], capture_output=True, text=True).stdout.strip()
    daily = {}
    for b in born:
        k = datetime.date.fromtimestamp(b).isoformat(); daily[k] = daily.get(k, 0) + 1
    return {'total': len(dirs), 'week': sum(b > week for b in born), 'due': due, 'daily': daily,
            'captured': os.path.getmtime(log) if os.path.exists(log) else None,
            'commit': int(git) if git else None, 'step': step, 'root': root}

def span(mins):
    if not mins: return 0
    return (sum(min(b - a, 20) for a, b in zip(mins, mins[1:])) + 10) / 60

def proj_name(k):
    if 'private-var' in k or k.startswith('-private') or k.startswith('-tmp'): return None
    k = re.sub(r'--claude-worktrees-.*$', '', k)
    k = re.sub(r'\.[0-9a-f]{12,}$', '', k)
    k = re.sub(r'^-Users-[^-]+-?', '', k).replace('Projects-', '').replace('Desktop-', '')
    return k or 'home folder'

SITES = list((cfg.get('posthog') or {}).get('sites', {}).keys()) + [x for x in cfg.get('sites', []) if isinstance(x, str)]

def favicons():
    import base64
    out = {}
    for site in SITES:
        for path in ('/apple-touch-icon.png', '/favicon.svg', '/favicon.png', '/favicon.ico'):
            try:
                req = urllib.request.Request('https://' + site + path, headers={'User-Agent': 'daybook'})
                resp = urllib.request.urlopen(req, timeout=10)
                ct = resp.headers.get('Content-Type', '').split(';')[0]
                b = resp.read(200000)
                if resp.status == 200 and b and ct.startswith('image/'):
                    out[site] = 'data:' + ct + ';base64,' + base64.b64encode(b).decode(); break
            except Exception: continue
    return out

# A chat belongs to a project by its title first, then by its folder. Each person's own rules live in
# config.json under "projects": {"rules": [["regex", "Name"], ...], "alias": {"foldername": "Name"}, "catchall": ["folder"]}
PCFG = cfg.get('projects', {}) if isinstance(cfg.get('projects'), dict) else {}
TITLE_RULES = [(r, n) for r, n in PCFG.get('rules', [])]
CATCHALL = set(PCFG.get('catchall', []))  # folders that hold many projects' chats: an untitled match there is not that folder's

def chat_owner(sid):
    t = titles.get(sid, {}); title = (t.get('c') or t.get('a') or '').lower()
    for rx, name in TITLE_RULES:
        if title and re.search(rx, title): return name
    n = proj_name(sid.split('/')[0])
    if n in CATCHALL: return 'other chats'
    return ALIAS.get(re.sub(r'[^a-z]', '', (n or '').lower()), n)

def projects():
    today = datetime.date.today()
    out = {}
    for i in range(150):
        d = (today - datetime.timedelta(days=i)).isoformat()
        dd = days.get(d, {})
        src = [(chat_owner(k), v) for k, v in dd['ps'].items()] if 'ps' in dd else [(proj_name(k), v) for k, v in dd.get('pp', {}).items()]
        merged = {}
        for n, mins in src:
            if n: merged.setdefault(n, set()).update(mins)
        for n, mins in merged.items():
            mins = sorted(mins)
            p = out.setdefault(n, {'h7': 0, 'h30': 0, 'last': d, 'd': {}})
            h = span(mins)
            p['d'][d] = round(p['d'].get(d, 0) + h, 2)
            if i < 30: p['h30'] += h
            if i < 7: p['h7'] += h
            if d > p['last']: p['last'] = d
    for p in out.values(): p['h7'] = round(p['h7'], 1); p['h30'] = round(p['h30'], 1)
    return out

MONTHW = r'january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec'
ALIAS = {k.lower(): v for k, v in PCFG.get('alias', {}).items()}
norm = lambda s: re.sub(r'[^a-z]', '', s.lower())

def client_key(name, aliases):
    s = re.split(r'\s*\(', name)[0]
    s = re.sub(r'\b\d+\s*/\s*\d+\b|\b(' + MONTHW + r')\d*\b|\bretainer\b|\bwork\b|\blanding\b|\d+', ' ', s, flags=re.I)
    k = norm(s)
    if k in aliases: return norm(aliases[k]), aliases[k]
    return k, s.strip(' -_')

def file_client(fn):
    s = re.sub(r'^invoice[-_ ]*', '', os.path.splitext(fn)[0], flags=re.I)
    s = re.sub(r'\b\d{4}-\d{3,4}\b', ' ', s).replace('_', ' ').replace('-', ' ')
    return s.strip()

def money(proj):
    pydir = os.path.join(CACHE_DIR, 'py')
    sys.path.insert(0, pydir)
    try: import openpyxl
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--target', pydir, 'openpyxl'], capture_output=True, timeout=240)
        import openpyxl
    import importlib.util
    m = cfg['money']
    real = X(m['builder'])
    builder, mir_err = real, None
    # macOS will not let this Python read iCloud Drive when the app starts it (it cannot even ask), so the app
    # copies the builder, the tracker and the invoice PDFs to ~/Library/Caches/daybook/icloud first (manifest.json
    # lists them with their own times). The builder finds Documents from where it sits, so the copy works as is.
    mir = os.path.join(CACHE_DIR, 'icloud')
    try: man = json.load(open(os.path.join(mir, 'manifest.json')))
    except Exception: man = None
    if man and man.get('error'): mir_err = man['error']
    elif man and man.get('builder') and os.path.exists(os.path.join(mir, man['builder'])):
        for rel, v in man.get('files', {}).items():
            try: os.utime(os.path.join(mir, rel), (v['m'] / 1000, v['m'] / 1000))
            except OSError: pass
        builder = os.path.join(mir, man['builder'])
    spec = importlib.util.spec_from_file_location('income_builder', builder)
    bd = importlib.util.module_from_spec(spec)
    try: spec.loader.exec_module(bd)
    except BaseException as e:   # the builder exits (SystemExit) when it cannot find Documents
        raise RuntimeError('Could not copy your invoices from iCloud Drive: ' + mir_err if mir_err else 'Could not read ' + os.path.basename(builder) + ': ' + str(e))
    pc_path = os.path.join(CACHE_DIR, 'invoices.json')
    try: pc = json.load(open(pc_path))
    except Exception: pc = {}
    # the year comes from the calendar, not from the builder. The year before is read too: its last quarter is
    # filed in January, and last invoices, usual amounts and unbilled hours look back past 1 January
    today = datetime.date.today()
    goal_year, Y = bd.YEAR, today.year
    orig_parse = bd.parse_invoice
    def parse(p):
        st = os.stat(p); key = '%s|%d|%d|%d' % (p, st.st_mtime, st.st_size, bd.YEAR)   # what counts as hers depends on the year
        if key not in pc:
            v = orig_parse(p)
            if v and not file_client(os.path.basename(p)):
                lines = bd.pdf_text(p).splitlines()
                for i, l in enumerate(lines):
                    if re.search(r'bill to', l, re.I) and i + 1 < len(lines):
                        v['bill_to'] = re.split(r'\s{2,}', lines[i + 1].strip())[-1]; break
            pc[key] = v
        return pc[key]
    bd.parse_invoice = parse
    fx = {}
    def read_year(y):
        bd.YEAR = y
        path = bd.latest_tracker()
        rows = []
        if path:
            wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
            for row in wb['Invoices %d' % y].iter_rows(values_only=True):
                if len(row) < 6: continue
                name, dt, no, orig, eur = row[0], row[1], row[3], row[4], row[5]
                if isinstance(dt, datetime.datetime) and isinstance(eur, (int, float)) and name and str(name).strip() and dt.year == y:
                    rows.append(dict(name=str(name).strip(), date=dt.date().isoformat(), month=dt.month, eur=float(eur),
                                     no=str(no or '').strip(), orig=bd.money(orig)))
        new, skipped = bd.invoice_rows(rows)
        # early in a year no invoice may have a printed exchange rate yet: use the last one from the year before
        printed = {r['cur']: r['rate'] for r in sorted(new, key=lambda r: r['date']) if r.get('rate')}
        for r in new:
            if r['cur'] != 'EUR' and r['cur'] not in printed and r['cur'] in fx: r['rate_used'] = fx[r['cur']]; r['eur'] = round(r['amt'] * fx[r['cur']], 2)
        fx.update(printed)
        for r in new: r['name'] = file_client(r['file']) or r.get('bill_to') or ('Invoice ' + r['no'])
        out = rows + new
        # invoices sent with no PDF in the folder (made in a chat, say), listed in config money.unfiled
        for x in m.get('unfiled', []):
            try: d = datetime.date.fromisoformat(x['date'])
            except Exception: continue
            if d.year != y or not x.get('name'): continue
            eur = float(x['eur']) if x.get('eur') else float(x.get('usd') or 0) * float(x.get('rate') or 0.86)
            out.append(dict(name=x['name'], date=d.isoformat(), month=d.month, eur=eur, no=str(x.get('no') or ''), orig=None, file=None))
        # paid in cash, never invoiced: counts toward the year, but is not a client
        inc, cash_m = [0.0] * 12, [0.0] * 12
        for r in out: r['y'] = y; inc[r['month'] - 1] += r['eur']
        for x in m.get('cash', []):
            try: d = datetime.date.fromisoformat(x['date'])
            except Exception: continue
            if d.year == y: inc[d.month - 1] += float(x.get('eur') or 0); cash_m[d.month - 1] += float(x.get('eur') or 0)
        return dict(path=path, rows=out, new=len(new), skipped=skipped, inc=inc, cash_m=cash_m)
    last, this = read_year(Y - 1), read_year(Y)
    json.dump({k: v for k, v in pc.items() if k.count('|') == 3 and os.path.exists(k.split('|')[0])}, open(pc_path, 'w'))
    allr, inc, cash_m, path = last['rows'] + this['rows'], this['inc'], this['cash_m'], this['path']
    aliases = dict(ALIAS, **{norm(k): v for k, v in m.get('aliases', {}).items()})
    cur, done = today.month, today.month - 1
    tgt = bd.GOAL / 12
    cl, label = {}, {}
    for r in allr:
        k, disp = client_key(r['name'], aliases)
        if not k: continue
        label.setdefault(k, {}); label[k][disp] = label[k].get(disp, 0) + 1
        c = cl.setdefault(k, {'ytd': 0, 'n': 0, 'last': '', 'months': set(), 'd90': 0, 'inv': []})
        if r['y'] == Y: c['ytd'] += r['eur']; c['n'] += 1; c['months'].add(r['month'])
        c['inv'].append([r['date'], round(r['eur'])])
        if r['date'] > c['last']: c['last'] = r['date']
        if (today - datetime.date.fromisoformat(r['date'])).days <= 90: c['d90'] += r['eur']
    # merge keys where one is a prefix of another (acme / acmeco)
    for k in sorted(cl, key=len, reverse=True):
        for j in cl:
            if j != k and len(j) >= 4 and k.startswith(j) and k in cl:
                a, b = cl[j], cl.pop(k)
                a['ytd'] += b['ytd']; a['n'] += b['n']; a['inv'] += b['inv']; a['months'] |= b['months']; a['d90'] += b['d90']; a['last'] = max(a['last'], b['last'])
                break
    pa = {norm(p): p for p in proj}
    ck = lambda x: client_key(x, aliases)[0]
    monthly = {ck(x) for x in m.get('monthly', [])}
    goodwill = {ck(x) for x in m.get('goodwill', [])}
    notes = {ck(x): v for x, v in m.get('notes', {}).items()}
    clients = []
    for k, c in cl.items():
        names = label.get(k, {})
        name = max(names, key=names.get) if names else k
        pk = next((p for p in pa if norm(aliases.get(p, p)) == k), None)
        pr = proj[pa[pk]] if pk else None
        since = (today - datetime.date.fromisoformat(c['last'])).days
        if k in monthly: tie = 'steady'
        elif since <= 45 or (pr and pr['h7'] > 0): tie = 'active'
        elif since <= 120: tie = 'cooling'
        else: tie = 'quiet'
        clients.append({'name': name, 'ytd': round(c['ytd']), 'd90': round(c['d90']), 'n': c['n'], 'last': c['last'],
                        'since': since, 'months': len(c['months']), 'tie': tie,
                        'note': notes.get(k), 'goodwill': k in goodwill,
                        'inv': sorted(c['inv']), 'work': pr['d'] if pr else {},
                        'h7': pr['h7'] if pr else 0, 'h30': pr['h30'] if pr else 0, 'project': pa[pk] if pk else None})
    order = {'steady': 0, 'active': 1, 'cooling': 2, 'quiet': 3}
    clients.sort(key=lambda c: (order[c['tie']], -c['d90'], -c['ytd']))
    dupes = {}
    for r in allr: dupes.setdefault(r['no'], []).append(r.get('file') or r['name'])
    return {'year': Y, 'goal': bd.GOAL, 'goal_year': goal_year, 'ytd': round(sum(inc)), 'inc': [round(x) for x in inc],
            'done': done, 'pace': round(sum(inc[:done]) - tgt * done), 'month': round(inc[cur - 1]),
            'tracker': os.path.basename(path) if path else None, 'from_pdfs': this['new'],
            'prev': {'year': Y - 1, 'ytd': round(sum(last['inc'])), 'inc': [round(x) for x in last['inc']], 'cash_m': [round(x) for x in last['cash_m']]},
            'unreadable': sorted({s['file'] for s in last['skipped'] + this['skipped'] if s['file'] not in m.get('ignore_unreadable', [])}), 'dupes': {k: v for k, v in dupes.items() if k and len(v) > 1},
            'clients': clients, 'inv_dir': os.path.join(os.path.dirname(os.path.dirname(real)), 'Invoices'), 'cash_m': [round(x) for x in cash_m]}

extra = {}
# minutes you were using a browser, from Chromium browsers' own history (Dia, Arc, Chrome, Brave, Edge, Vivaldi).
# Only the visit times are read, never the addresses. Used for days before Daybook counted time at the Mac.
def web_minutes():
    import glob, shutil, sqlite3, tempfile
    base = X('~/Library/Application Support')
    roots = ['Dia/User Data', 'Arc/User Data', 'Google/Chrome', 'BraveSoftware/Brave-Browser', 'Microsoft Edge', 'Vivaldi', 'Chromium']
    since = datetime.datetime.combine(datetime.date.today() - datetime.timedelta(days=400), datetime.time())
    lo = int((since.timestamp() + 11644473600) * 1e6)
    mins = {}
    tmp = tempfile.mkdtemp()
    try:
        for r in roots:
            for db in glob.glob(os.path.join(base, r, '*', 'History')):
                try:
                    cp = os.path.join(tmp, 'h'); shutil.copyfile(db, cp)
                    con = sqlite3.connect(cp)
                    for (t,) in con.execute('SELECT visit_time FROM visits WHERE visit_time > ?', (lo,)):
                        dt = datetime.datetime.fromtimestamp(t / 1e6 - 11644473600)
                        mins.setdefault(dt.date().isoformat(), set()).add(dt.hour * 60 + dt.minute)
                    con.close()
                except Exception:
                    pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out = {}
    for k, ms in mins.items():
        rs = []
        for m in sorted(ms):
            if rs and m - rs[-1][1] <= 10: rs[-1][1] = m + 1
            else: rs.append([m, m + 1])
        out[k] = rs
    return {'days': out}

proj = projects()
extra['projects'] = proj
if 'posthog' in cfg: extra['posthog'] = cached('posthog', 1200, posthog)
if 'navbar' in cfg: extra['navbar'] = cached('navbar', 1800, navbar)
if 'money' in cfg: extra['money'] = cached('money', 3600, lambda: money(proj), lambda v: v.get('year') == datetime.date.today().year)   # a new year is read at once
if SITES: extra['icons'] = cached('icons', 7 * 86400, favicons)
try: extra['plaus_daily'] = cached('plaus_daily', 1800, plaus_daily)
except Exception: pass
try: extra['web'] = cached('web', 6 * 3600, web_minutes)
except Exception: pass
try: extra['history'] = json.load(open(X('~/.config/daybook/history.json')))
except Exception: pass
extra['clients_cfg'] = {k: cfg.get('money', {}).get(k) for k in ('hide', 'stage', 'monthly', 'extra') if cfg.get('money', {}).get(k)}
try: extra['social'] = json.load(open(X('~/.config/daybook/social-history.json')))
except Exception: pass
try: extra['contacts'] = json.load(open(os.path.join(CACHE_DIR, 'contacts.json')))
except Exception: pass
if 'launch_archive' in cfg:
    try: extra['launch'] = launch()
    except Exception as e: extra['launch'] = {'error': str(e)[:300]}
extra['me'] = cfg.get('me') if isinstance(cfg.get('me'), dict) else {}
print(json.dumps({'days': days, 'screen': screen, 'today': datetime.date.today().isoformat(), 'now': time.time(), **extra}))
