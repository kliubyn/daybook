#!/bin/sh
# Checks for things in the page that have broken before (see CLAUDE.md). The build stops if one fails.
cd "$(dirname "$0")/.."
python3 - <<'EOF'
import re, sys
s = open('src/index.src.html').read()
fails = []
def need(ok, what):
    if not ok: fails.append(what)

size = re.search(r'const SIZE = \{([^}]*)\}', s)
need(size and re.search(r'maxWidth:\s*8192', size.group(1)) and re.search(r'maxHeight:\s*8192', size.group(1)),
     'window: SIZE must set maxWidth: 8192 and maxHeight: 8192')
normal = re.search(r'const NORMAL = \{([^}]*)\}', s)
need(normal and '...SIZE' in normal.group(1), 'window: NORMAL must spread ...SIZE')
glass = re.search(r'const GLASS = \{([^}]*)\}', s)
need(glass and '...SIZE' in glass.group(1), 'window: GLASS must spread ...SIZE')
for k in ('resizable', 'maximizable', 'fullscreenable'):
    need(glass and re.search(k + r':\s*true', glass.group(1)), 'window: GLASS must set ' + k + ': true')
need(re.search(r'setInterval\(async \(\) => \{\s*if \(!winMax\) return;', s) and 'desktop.window.setOptions(winOpts)' in s,
     'window: the check that lifts the size cap on a bigger screen (winMax / winTried) is missing')

need(re.search(r'function keepJson\([^)]*\) \{\s*try \{ if \(DEMO\) return; \}', s),
     'sample mode: keepJson must return first while DEMO is on')
need('for (const m of [d.money, d.money && d.money.stale])' in s,
     'sample mode: demoize must disguise money.stale as well as money')

if fails:
    print('check failed:'); [print('  - ' + f) for f in fails]; sys.exit(1)
print('checks passed')
EOF
