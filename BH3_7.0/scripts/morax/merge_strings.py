# -*- coding: utf-8 -*-
"""Merge Morax literal pool + plaintext const pool -> bh3_strings_all.tsv

Columns (TAB): text (control chars escaped as \\t \\n \\r \\\\) | src (M/P/MP) | morax_idx | plain_off
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MORAX = os.path.join(HERE, 'bh3_morax_strings.tsv')
PLAIN = os.path.join(HERE, 'bh3_plain_strings.tsv')
OUT = os.path.join(HERE, 'bh3_strings_all.tsv')


def unesc_tsv(s):
    out = []; k = 0
    while k < len(s):
        c = s[k]
        if c == '\\' and k + 1 < len(s):
            nx = s[k + 1]
            mp = {'n': '\n', 'r': '\r', 't': '\t', '\\': '\\'}
            if nx in mp:
                out.append(mp[nx]); k += 2; continue
        out.append(c); k += 1
    return ''.join(out)


def esc(s):
    return s.replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')


mor = {}
for line in open(MORAX, encoding='utf-8'):
    a, s = line.rstrip('\n').split('\t', 1)
    mor[unesc_tsv(s)] = int(a)
plain = {}
for line in open(PLAIN, encoding='utf-8'):
    o, c, s = line.rstrip('\n').split('\t', 2)
    plain[unesc_tsv(s)] = o

allkeys = sorted(set(mor) | set(plain), key=lambda x: (mor.get(x, 1 << 60), x))
with open(OUT, 'w', encoding='utf-8') as f:
    for k in allkeys:
        src = ('M' if k in mor else '') + ('P' if k in plain else '')
        f.write('%s\t%s\t%s\t%s\n' % (esc(k), src, mor.get(k, ''), plain.get(k, '')))
print('morax:', len(mor), 'plain:', len(plain), 'union:', len(allkeys), '->', OUT)
