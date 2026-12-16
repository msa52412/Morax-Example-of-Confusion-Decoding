# -*- coding: utf-8 -*-
"""Dump all Morax strings from BH3 7.0 global-metadata.dat (base = file[0x118:])."""
import struct, sys

M64 = (1 << 64) - 1
META = r'%BH3ROOT%\7.0\7.0\BH3_Data\Managed\Metadata\global-metadata.dat'
BASE_OFF = 0x118
ENTRY_OFF = 0x1EC6620
STR_OFF = 0x3185984
STEP = 0x5bb8dbe022b62203


def mask_of(idx):
    rax = ((idx & 0xffffffff) * 0x1ab6b1e4cd9a) & M64
    rax >>= 11
    r9 = (rax * 0x6595fc2f) & M64
    r9 ^= 0x790a43a40000
    r9 >>= 17
    return r9 & 0xffffffff


def key0(idx):
    r8 = idx & M64
    r8 = (r8 * 0x54ccbd2a6c08df18) & M64
    r8 ^= 0x25450c2973b42381
    r8 = (r8 * 0x174bdb9b4b2ec230) & M64
    r8 ^= 0x6f7a46cc48b4908d
    r8 = (r8 * 0x2bb71bc476fefd2e) & M64
    r8 = (r8 - 0x0eea8d685e597bcc) & M64
    return r8


def decode(base, idx):
    r9 = mask_of(idx)
    eo = ENTRY_OFF + idx * 8
    if eo + 8 > len(base):
        return None
    lo, hi = struct.unpack_from('<II', base, eo)
    ln = (hi - r9 - 0x25c2f1a9) & 0xffffffff
    if ln == 0 or ln > 8192:
        return None
    off = ((lo ^ 0x2be4eee9) - r9) & 0xffffffff
    addr = (STR_OFF + off) & 0xffffffff
    nq = (ln + 7) // 8
    if addr + nq * 8 > len(base):
        return None
    k = key0(idx)
    out = bytearray()
    for i in range(nq):
        q = struct.unpack_from('<Q', base, addr + i * 8)[0] ^ k
        out += q.to_bytes(8, 'little')
        k = (k + STEP) & M64
    return bytes(out[:ln])


def main():
    meta = open(META, 'rb').read()
    base = meta[BASE_OFF:]
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, 'bh3_morax_strings.tsv')
    n = 0
    bad_run = 0
    max_idx = 0
    f = open(out_path, 'w', encoding='utf-8')
    for idx in range(0, 400000):
        r = decode(base, idx)
        ok = False
        if r is not None:
            try:
                s = r.decode('utf-8')
                if '\x00' not in s and all((ord(c) >= 32 or c in '\t\n\r') for c in s):
                    ok = True
            except Exception:
                ok = False
        if ok:
            esc = s.replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')
            f.write('%d\t%s\n' % (idx, esc))
            n += 1
            max_idx = idx
            bad_run = 0
        else:
            bad_run += 1
            if bad_run >= 5000 and idx > 10000:
                break
    f.close()
    print('decoded strings:', n, 'max_idx:', max_idx, '->', out_path)


if __name__ == '__main__':
    main()
