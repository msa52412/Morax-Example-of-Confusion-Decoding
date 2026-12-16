# -*- coding: utf-8 -*-
"""原神 7.2.0 (%YS72ROOT%\\client) global-metadata.dat 解密（MHY0 / Morax 体系）

实测结论（2026-12-16）:
  s_GlobalMetadata = buf + 0x210                  （初始化函数 RVA 0x53fef1/0x53ff04 附近）
  header blob      = GenshinImpact.exe .rdata RVA 0x2807d60（file 0x2806360），开头 MHY\\0
  字符串池（原语 A 同构）:
    POOL_ABS = 0x210 + (0xb7f07125 + blob[0x1c4]) = 0x43ccbf4
    key = (((index*0x6838eb6663769160 + 0xab1d56b806442b10) ^ 0x49f2143b1e15d9fc)
           * 0x6d1c485921ca3d0f) mod 2^64
    每 8 字节: plain = cipher ^ key; key += 0x7e3422d00c531c8c
  类型表:
    S = blob[0x34] ^ 0x557e082 = 0x13cae98（abs 0x13cb0a8），stride 0x46，count 89748
    +0x18 name      = (u32 + 0xcff1ba1a)  -> packed string id
    +0x10 namespace = (u32 + 0xf7a6bd0e)
    +0x04 methodStart = (u32 - 0x1ce13fd6)   (0xffffffff = none)
    +0x3c methodCount(u16) = raw ^ 0x7182
    +0x0c sentinel: 0xcf01d610（63,399 条）；+0x3a u16 -> 16B 表 S(blob[0x14]^0xbaff763)
"""
import struct

M64 = (1 << 64) - 1
M32 = 0xFFFFFFFF

BLOB_FILE_OFF = 0x2806360
BLOB_SIZE = 0x220
BASE = 0x210
POOL_ABS = 0x43CCBF4          # 0x210 + (0xb7f07125 + blob[0x1c4])
POOL_ADD = 0xB7F07125
STR_A = 0x6838EB6663769160
STR_B = 0xAB1D56B806442B10
STR_X = 0x49F2143B1E15D9FC
STR_M = 0x6D1C485921CA3D0F
STR_STEP = 0x7E3422D00C531C8C

TYPE_ABS = 0x13CB0A8
TYPE_STRIDE = 0x46
TYPE_COUNT = 89748
TYPE_NAME_ADD = 0xCFF1BA1A
TYPE_NS_ADD = 0xF7A6BD0E
TYPE_MSTART_SUB = 0x1CE13FD6
TYPE_MCOUNT_XOR = 0x7182
TYPE_SENTINEL = 0xCF01D610

# 方法表: S = blob[0x48] ^ 0x4ce0f588, stride 0x1a, count = 741021 (Σ type.methodCount)
METHOD_ABS = 0x19C8D20
METHOD_STRIDE = 0x1A
METHOD_COUNT = 741021

# 字段表: S = blob[0x1c8] ^ 0x1af207a, stride 8, count = 445462 (Σ type.fieldCount)
FIELD_ABS = 0x4066B44
FIELD_STRIDE = 8
FIELD_COUNT = 445462

# 事件表: S = blob[0x1e8] ^ 0x3a1a416a, stride 14
EVENT_ABS = 0x13B5F78
EVENT_STRIDE = 14

# 属性表: S = blob[0xcc] + 0xed3ab543 = 0x32c837c, stride 10, count 116277
PROP_ABS = 0x32C858C
PROP_STRIDE = 10
PROP_COUNT = 116277

# 参数表: S = blob[0xc0] + 0xef2e6c51 = 0x3c0c668, stride 8, count 555919（Σ method.parameterCount）
PARAM_ABS = 0x3C0C878
PARAM_STRIDE = 8
PARAM_COUNT = 555919
METHOD_PSTART_SUB = 0x344E26F1


class Genshin72Meta:
    def __init__(self, meta_path, exe_path=None):
        self.buf = open(meta_path, 'rb').read()
        if exe_path:
            with open(exe_path, 'rb') as f:
                f.seek(BLOB_FILE_OFF)
                self.blob = f.read(BLOB_SIZE)
        else:
            self.blob = None

    def dec_str(self, pid):
        pid &= M32
        if pid == 0xFFFFFFFF:
            return None
        ln = (pid >> 24) & 0xFF
        idx = pid & 0xFFFFFF
        if ln == 0:
            return ''
        if ln > 0x100:
            return None
        src = POOL_ABS + idx
        if src < 0 or src + ((ln + 7) // 8) * 8 > len(self.buf):
            return None
        key = (((idx * STR_A + STR_B) & M64) ^ STR_X) * STR_M & M64
        out = bytearray()
        for b in range((ln + 7) // 8):
            c = struct.unpack_from('<Q', self.buf, src + b * 8)[0]
            out += struct.pack('<Q', c ^ key)
            key = (key + STR_STEP) & M64
        try:
            return bytes(out[:ln]).split(b'\0')[0].decode('utf-8')
        except UnicodeDecodeError:
            return None

    def type_rec(self, i):
        r = TYPE_ABS + i * TYPE_STRIDE
        d = lambda o: struct.unpack_from('<I', self.buf, r + o)[0]
        w = lambda o: struct.unpack_from('<H', self.buf, r + o)[0]
        return {
            'idx': i,
            'name': self.dec_str((d(0x18) + TYPE_NAME_ADD) & M32),
            'namespace': self.dec_str((d(0x10) + TYPE_NS_ADD) & M32),
            'methodStart': (d(0x04) - TYPE_MSTART_SUB) & M32,
            'methodCount': w(0x3C) ^ TYPE_MCOUNT_XOR,
            'fieldStart': d(0x2C) ^ 0x4B3258A4,
            'fieldCount': w(0x38) ^ 0x21EC,
            'sentinel': d(0x0C),
        }

    @staticmethod
    def method_prf(i):
        r = (i * 0xB0BB) & M64
        r ^= 0x6EB052E1
        r = (r * 0x6695B47A) & M64
        r >>= 13
        r = (r * 0x78F2AF5D) & M64
        r = (r + 0x11ECF7A9584B0B66) & M64
        r >>= 16
        return (r ^ 0x6DB9D988) & M32

    def method_rec(self, i):
        r = METHOD_ABS + i * METHOD_STRIDE
        p = self.method_prf(i)
        raw = struct.unpack_from('<I', self.buf, r + 4)[0]
        pid = ((raw ^ 0x2DBC268D) - p) & M32
        pstart = (struct.unpack_from('<I', self.buf, r + 8)[0] - p - METHOD_PSTART_SUB) & M32
        w0c = struct.unpack_from('<H', self.buf, r + 0xC)[0]
        gc = (w0c - p - 0x392B) & 0xFFFF
        w16 = struct.unpack_from('<H', self.buf, r + 0x16)[0]
        return {
            'idx': i,
            'name': None if pid == 0xFFFFFFFF else self.dec_str(pid),
            'parameterStart': None if pstart == 0xFFFFFFFF else pstart,
            'parameterCount': (self.buf[r + 0x18] - p + 0x1A) & 0xFF,
            'genericContainer': None if gc == 0xFFFF else gc,
            'flags': (w16 - p) & 0xFFFF,
        }

    def methods(self):
        return [self.method_rec(i) for i in range(METHOD_COUNT)]

    @staticmethod
    def field_prf(i):
        r = (i * 0xB3D6) & M64
        r ^= 0x3B1F6E2F
        r = (r * 0x226AA767) & M64
        r = (r + 0x49AFA280E6) & M64
        r >>= 8
        return ((r * 0x4A8CF52F) + 0x87CB08AD) & M32

    def field_rec(self, i):
        r = FIELD_ABS + i * FIELD_STRIDE
        p = self.field_prf(i)
        raw0, raw4 = struct.unpack_from('<II', self.buf, r)
        pid = ((raw0 + 0xD622CC8A) & M32) ^ p
        return {
            'idx': i,
            'name': None if pid == 0xFFFFFFFF else self.dec_str(pid),
            'typeIdx': ((raw4 + 0xAFCA0402) & M32) ^ p,
        }

    def fields(self):
        return [self.field_rec(i) for i in range(FIELD_COUNT)]

    @staticmethod
    def event_prf(i):
        r = (i * 0x33821C6158E8 + 0x30FD33F6EB450E96) & M64
        return (r ^ 0x25B74409) & M32

    def event_rec(self, i):
        r = EVENT_ABS + i * EVENT_STRIDE
        p = self.event_prf(i)
        d = lambda o: struct.unpack_from('<I', self.buf, r + o)[0]
        return {
            'idx': i,
            'name': self.dec_str(((d(0) + 0xABA45140) & M32) ^ p),
            'typeIdx': ((d(4) + 0x983AF511) & M32) ^ p,
        }

    @staticmethod
    def prop_prf(i):
        r = (i * 0x15269B2FEB59 + 0x62F14CA79157EC0) & M64
        r >>= 0x12
        r ^= 0x722F1906
        return (r * 0x184EF841) & M32

    def prop_rec(self, i):
        r = PROP_ABS + i * PROP_STRIDE
        p = self.prop_prf(i)
        raw0 = struct.unpack_from('<I', self.buf, r)[0]
        pid = (((raw0 ^ 0x54B49C30) & M32) - p) & M32
        w6, w8 = struct.unpack_from('<HH', self.buf, r + 6)
        g = ((w6 ^ 0x4E07) - p) & 0xFFFF
        s = ((w8 ^ 0xE92A) - p) & 0xFFFF
        return {
            'idx': i,
            'name': None if pid == 0xFFFFFFFF else self.dec_str(pid),
            'getter': None if g == 0xFFFF else g,
            'setter': None if s == 0xFFFF else s,
        }

    def properties(self):
        return [self.prop_rec(i) for i in range(PROP_COUNT)]

    @staticmethod
    def param_prf(i):
        r = ((i * 0xB135 + 0x4C18A44D) & M64) ^ 0x45F490A1
        r = (r * 0x3C0B26CB) & M64
        r >>= 8
        return (r + 0x3A15E734) & M32

    def param_rec(self, i):
        r = PARAM_ABS + i * PARAM_STRIDE
        p = self.param_prf(i)
        raw0, raw4 = struct.unpack_from('<II', self.buf, r)
        pid = ((((raw4 + 0xA2BADD59) & M32) ^ p) ^ 0x15C329C1) & M32
        ti = (raw0 ^ p ^ 0x7F4A5346) & M32
        return {
            'idx': i,
            'name': None if pid == 0xFFFFFFFF else self.dec_str(pid),
            'typeIdx': None if ti == 0xFFFFFFFF else ti,
        }

    def params(self):
        return [self.param_rec(i) for i in range(PARAM_COUNT)]

    def types(self):
        return [self.type_rec(i) for i in range(TYPE_COUNT)]


if __name__ == '__main__':
    import sys
    root = sys.argv[1] if len(sys.argv) > 1 else r'%YS72ROOT%\client'
    m = Genshin72Meta(
        root + r'\GenshinImpact_Data\Managed\Metadata\global-metadata.dat',
        root + r'\GenshinImpact.exe')
    ts = m.types()
    ok = sum(1 for t in ts if t['name'] is not None and t['namespace'] is not None)
    print('types', ok, '/', len(ts))
    print('first 4:', [(t['namespace'], t['name']) for t in ts[:4]])
