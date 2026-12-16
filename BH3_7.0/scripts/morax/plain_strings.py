# -*- coding: utf-8 -*-
"""Extract plaintext length-prefixed strings (u32 len + utf8) from global-metadata.dat,
candidate-driven over all 4 alignments (no greedy desync)."""
import re, os, glob, struct, sys
import numpy as np

META = r'%BH3ROOT%\7.0\7.0\BH3_Data\Managed\Metadata\global-metadata.dat'
_HERE = os.path.dirname(os.path.abspath(__file__))
MORAX = os.path.join(_HERE, 'bh3_morax_strings.tsv')
SRC = r'%BH3ROOT%\7.0\rea\_rea\src'
OUT = os.path.join(_HERE, 'bh3_plain_strings.tsv')

meta = open(META, 'rb').read()
n = len(meta)
rows = {}
for shift in range(4):
    cnt = (n - shift) // 4
    arr = np.frombuffer(meta[shift:shift + cnt * 4], dtype='<u4')
    cand = np.nonzero((arr >= 1) & (arr <= 1024))[0]
    for idx in cand:
        i = shift + int(idx) * 4
        L = int(arr[idx])
        if i + 4 + L > n:
            continue
        chunk = meta[i + 4:i + 4 + L]
        try:
            s = chunk.decode('utf-8')
        except Exception:
            continue
        bad = False
        for ch in s:
            o = ord(ch)
            if o < 0x20 and o not in (9, 10, 13):
                bad = True; break
        if bad:
            continue
        rows.setdefault(s, []).append(i)

print('unique plaintext prefixed strings:', len(rows), 'occurrences:', sum(len(v) for v in rows.values()))
with open(OUT, 'w', encoding='utf-8') as f:
    for txt, offs in sorted(rows.items(), key=lambda kv: kv[1][0]):
        f.write('%#x\t%d\t%s\n' % (offs[0], len(offs), txt.replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')))
print('->', OUT)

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


mor = set()
for line in open(MORAX, encoding='utf-8'):
    a, s = line.rstrip('\n').split('\t', 1)
    mor.add(unesc_tsv(s))
plain = set(rows.keys())
merged = mor | plain
pat = re.compile(r'const\s+string\s+(\w+)\s*=\s*"((?:[^"\\]|\\.)*)"\s*;')


def unesc(s):
    out = []; k = 0
    while k < len(s):
        c = s[k]
        if c == '\\' and k + 1 < len(s):
            nx = s[k + 1]
            mp = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0', '\\': '\\', '"': '"', "'": "'"}
            if nx in mp:
                out.append(mp[nx]); k += 2; continue
            if nx == 'u' and k + 5 < len(s):
                try:
                    out.append(chr(int(s[k + 2:k + 6], 16))); k += 6; continue
                except Exception:
                    pass
        out.append(c); k += 1
    return ''.join(out)


uniq = set()
for f in glob.glob(os.path.join(SRC, '*.cs')):
    txt = open(f, encoding='utf-8', errors='ignore').read()
    for m in pat.finditer(txt):
        uniq.add(unesc(m.group(2)))
miss_mor = sorted(v for v in uniq if v not in mor and v != '')
miss_merged = sorted(v for v in uniq if v not in merged and v != '')
print('src const unique:', len(uniq))
print('missing with morax only:', len(miss_mor))
print('missing after merging plaintext:', len(miss_merged), miss_merged[:10])
print('overlap morax/plain:', len(mor & plain), 'union:', len(merged))
