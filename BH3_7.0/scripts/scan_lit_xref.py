# -*- coding: utf-8 -*-
"""Full scan: find all RIP-relative references to string-literal slots (base 0x189B4A190)
in executable sections of UserAssembly.dll; map to function; write bh3_lit_xref.tsv."""
import sys, os, struct, bisect, pefile, numpy as np
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

UA = r'%BH3ROOT%\7.0\7.0\BH3_Data\Native\UserAssembly.dll'
STRMAP = r'%BH3ROOT%\7.0\reaout\meta\bh3_strlit_map.tsv'
PDATA = r'%BH3ROOT%\7.0\reaout\data\bh3_pdata_truth.tsv'
CGFUNC = r'%BH3ROOT%\7.0\reaout\data\bh3_cg_funcs.tsv'
SYMTAB = r'%BH3ROOT%\7.0\reaout\data\bh3_symtab.tsv'
OUT = r'%BH3ROOT%\7.0\reaout\meta\bh3_lit_xref.tsv'
SLOT_BASE = 0x189B4A190
N_LIT = 77396
SLOT_END = SLOT_BASE + N_LIT * 8

pe = pefile.PE(UA, fast_load=True)
BASE = pe.OPTIONAL_HEADER.ImageBase
SECS = []
for s in pe.sections:
    SECS.append((s.Name.rstrip(b'\0').decode(errors='ignore'), s.VirtualAddress,
                 s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Characteristics))
data = open(UA, 'rb').read()
MD = Cs(CS_ARCH_X86, CS_MODE_64)


def fo2va(fo):
    for nm, sva, vsz, raw, rsz, ch in SECS:
        if raw <= fo < raw + rsz:
            return BASE + sva + (fo - raw)
    return None


def load_symtab():
    d = {}
    for i, line in enumerate(open(SYMTAB, encoding='utf-8', errors='ignore')):
        if i == 0:
            continue
        p = line.rstrip('\n').split('\t')
        try:
            rva = int(p[0], 16)
        except Exception:
            continue
        d.setdefault(rva, []).append('%s.%s::%s' % (p[1], p[2], p[3]))
    return d


def load_ranges(path, has_header=False):
    arr = []
    for i, line in enumerate(open(path, encoding='utf-8', errors='ignore')):
        if has_header and i == 0:
            continue
        p = line.rstrip('\n').split('\t')
        if len(p) < 2:
            continue
        try:
            va = int(p[0], 16)
            if has_header:
                body = int(p[1])
                arr.append((va, va + max(body, 1)))
            else:
                arr.append((va, int(p[1], 16)))
        except Exception:
            pass
    arr.sort()
    return arr


def resolve_insn(fo):
    va_end = fo2va(fo)
    if va_end is None:
        return None, None
    va_end += 4
    cands = []
    for back in range(1, 11):
        p = fo - back
        if p < 0:
            continue
        va_p = va_end - (back + 4)
        insns = list(MD.disasm(data[p:p + back + 4], va_p))
        if len(insns) != 1:
            continue
        ins = insns[0]
        if ins.address + ins.size != va_end:
            continue
        if 'rip' not in ins.op_str:
            continue
        cands.append((back, ins.address, '%s %s' % (ins.mnemonic, ins.op_str)))
    if not cands:
        return None, None
    cands.sort(reverse=True)
    _, ia, txt = cands[0]
    return ia, txt


def main():
    sym = load_symtab()
    pdata = load_ranges(PDATA)
    cg = load_ranges(CGFUNC, has_header=True)
    pstarts = [a for a, b in pdata]
    cstarts = [a for a, b in cg]

    def func_of(va):
        i = bisect.bisect_right(pstarts, va) - 1
        if i >= 0 and pdata[i][0] <= va <= pdata[i][1]:
            return pdata[i][0]
        i = bisect.bisect_right(cstarts, va) - 1
        if i >= 0 and cg[i][0] <= va <= cg[i][1]:
            return cg[i][0]
        return None

    hits = []  # (fo, target_va)
    for nm, sva, vsz, raw, rsz, ch in SECS:
        if not (ch & 0x20000000):
            continue
        blob = data[raw:raw + rsz]
        va0 = BASE + sva
        n = len(blob)
        for shift in range(4):
            cnt = (n - shift) // 4
            if cnt <= 0:
                continue
            a = np.frombuffer(blob[shift:shift + cnt * 4], dtype='<u4')
            pos = shift + np.arange(cnt, dtype=np.int64) * 4
            end_va = va0 + pos + 4
            tgt = end_va + a.astype(np.int32).astype(np.int64)
            m = np.nonzero((tgt >= SLOT_BASE) & (tgt < SLOT_END) & (((tgt - SLOT_BASE) & 7) == 0))[0]
            for i in m:
                hits.append((raw + int(pos[i]), int(tgt[i])))
        print('section %-8s raw hits so far %d' % (nm, len(hits)), flush=True)

    rows = []
    for fo, tgt in hits:
        ia, txt = resolve_insn(fo)
        if ia is None:
            continue
        fva = func_of(ia)
        idx = (tgt - SLOT_BASE) // 8
        rows.append((fva or 0, ia, idx, txt))
    rows.sort()
    print('resolved refs:', len(rows))
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('func_va\tinsn_va\tliteral_idx\tinsn\n')
        for fva, ia, idx, txt in rows:
            f.write('%X\t%X\t%d\t%s\n' % (fva, ia, idx, txt))
    print('->', OUT)


if __name__ == '__main__':
    main()
