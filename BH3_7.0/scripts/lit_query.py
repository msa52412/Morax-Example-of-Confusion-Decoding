# -*- coding: utf-8 -*-
"""Query bh3_lit_xref.tsv by literal substring; group by function.
Usage: python lit_query.py "DataVersion" "editor_compressed" ...
"""
import sys, bisect
from collections import defaultdict

XREF = r'%BH3ROOT%\7.0\reaout\meta\bh3_lit_xref.tsv'
STRMAP = r'%BH3ROOT%\7.0\reaout\meta\bh3_strlit_map.tsv'
SYMTAB = r'%BH3ROOT%\7.0\reaout\data\bh3_symtab.tsv'
BASE = 0x180000000

sm = {}
for line in open(STRMAP, encoding='utf-8'):
    p = line.rstrip('\n').split('\t', 2)
    if p[0] == 'destIdx':
        continue
    sm[int(p[0])] = p[2]

sym = {}
for i, line in enumerate(open(SYMTAB, encoding='utf-8', errors='ignore')):
    if i == 0:
        continue
    p = line.rstrip('\n').split('\t')
    try:
        rva = int(p[0], 16)
    except Exception:
        continue
    sym.setdefault(rva, []).append('%s.%s::%s' % (p[1], p[2], p[3]))

rows = []
for i, line in enumerate(open(XREF, encoding='utf-8')):
    if i == 0:
        continue
    p = line.rstrip('\n').split('\t')
    if len(p) < 4:
        continue
    rows.append((int(p[0], 16), int(p[1], 16), int(p[2]), p[3]))

def fname(fva):
    n = sym.get(fva - BASE)
    return n[0] if n else 'FUN_%X' % fva

for q in sys.argv[1:]:
    print('=== %r' % q)
    hit_rows = [r for r in rows if q in sm.get(r[2], '')]
    byfunc = defaultdict(list)
    for fva, ia, idx, txt in hit_rows:
        byfunc[fva].append((idx, sm[idx]))
    print('  refs=%d funcs=%d' % (len(hit_rows), len(byfunc)))
    for fva, lst in sorted(byfunc.items())[:25]:
        uniq = sorted(set(lst))
        print('  %s %s' % (hex(fva), fname(fva)))
        for idx, t in uniq[:6]:
            print('      [%d] %r' % (idx, t[:80]))
