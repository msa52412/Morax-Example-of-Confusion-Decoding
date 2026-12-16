# -*- coding: utf-8 -*-
"""Build the complete string map from bh3_lit_xref.tsv + bh3_strlit_map.tsv + bh3_symtab.tsv.

Outputs (reaout/meta/):
  bh3_stringmap.tsv      func_va, func_name, module, literal_idx, text, insn_va   (one row per reference)
  bh3_strlit_index.tsv   literal_idx, ref_count, func_count, text                 (one row per literal)
  bh3_strlit_unref.tsv   literal_idx, text                                        (literals with no resolved ref)
"""
import os, sys, bisect
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
META = os.path.join(os.path.dirname(HERE), 'meta')
DATA = os.path.join(os.path.dirname(HERE), 'data')
XREF = os.path.join(META, 'bh3_lit_xref.tsv')
PDATA = os.path.join(DATA, 'bh3_pdata_truth.tsv')
STRMAP = os.path.join(META, 'bh3_strlit_map.tsv')
SYMTAB = os.path.join(DATA, 'bh3_symtab.tsv')
OUT_MAP = os.path.join(META, 'bh3_stringmap.tsv')
OUT_IDX = os.path.join(META, 'bh3_strlit_index.tsv')
OUT_UNREF = os.path.join(META, 'bh3_strlit_unref.tsv')
BASE = 0x180000000


def esc(s):
    return s.replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')


def main():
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
        if len(p) < 9:
            continue
        try:
            rva = int(p[0], 16)
        except Exception:
            continue
        if rva not in sym:
            name = '%s.%s::%s' % (p[1], p[2], p[3]) if p[1] else '%s::%s' % (p[2], p[3])
            sym[rva] = (name, p[8])

    # pdata fallback for refs whose func_va == 0 (IFix-patched bodies / gap regions)
    pd = []
    for line in open(PDATA, encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if len(p) >= 2:
            try:
                pd.append((int(p[0], 16), int(p[1], 16)))
            except Exception:
                pass
    pd.sort()
    pstarts = [a for a, b in pd]

    def fix_fva(fva, ia):
        if fva:
            return fva
        i = bisect.bisect_right(pstarts, ia) - 1
        if i >= 0 and ia - pd[i][0] < 0x20000:
            return pd[i][0]
        return 0

    rows = []
    for i, line in enumerate(open(XREF, encoding='utf-8')):
        if i == 0:
            continue
        p = line.rstrip('\n').split('\t')
        if len(p) < 4:
            continue
        fva = int(p[0], 16)
        ia = int(p[1], 16)
        idx = int(p[2])
        fva = fix_fva(fva, ia)
        rows.append((fva, ia, idx))

    refcnt = Counter()
    funcset = defaultdict(set)
    for fva, ia, idx in rows:
        refcnt[idx] += 1
        funcset[idx].add(fva)

    with open(OUT_MAP, 'w', encoding='utf-8') as f:
        f.write('func_va\tfunc_name\tmodule\tliteral_idx\ttext\tinsn_va\n')
        for fva, ia, idx in rows:
            nm, mod = sym.get(fva - BASE, ('FUN_%X' % fva, ''))
            f.write('%X\t%s\t%s\t%d\t%s\t%X\n' % (fva, esc(nm), mod, idx, esc(sm.get(idx, '')), ia))

    with open(OUT_IDX, 'w', encoding='utf-8') as f:
        f.write('literal_idx\tref_count\tfunc_count\ttext\n')
        for idx in range(77396):
            f.write('%d\t%d\t%d\t%s\n' % (idx, refcnt.get(idx, 0), len(funcset.get(idx, ())), esc(sm.get(idx, ''))))

    unref = [idx for idx in range(77396) if refcnt.get(idx, 0) == 0]
    with open(OUT_UNREF, 'w', encoding='utf-8') as f:
        f.write('literal_idx\ttext\n')
        for idx in unref:
            f.write('%d\t%s\n' % (idx, esc(sm.get(idx, ''))))

    print('refs', len(rows), 'literals', len(sm), 'referenced', len(refcnt), 'unref', len(unref))
    modc = Counter()
    for fva, ia, idx in rows:
        modc[sym.get(fva - BASE, ('', '?'))[1] or '?'] += 1
    print('top modules by ref count:', modc.most_common(8))
    byfunc = Counter(r[0] for r in rows)
    print('distinct functions with string refs:', len(byfunc))
    print('top funcs by literal refs:', byfunc.most_common(5))
    zero = sum(1 for r in rows if r[0] == 0)
    print('refs still with func_va=0:', zero)
    print('->', OUT_MAP, OUT_IDX, OUT_UNREF)


if __name__ == '__main__':
    main()
