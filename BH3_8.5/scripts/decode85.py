#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""崩坏3 8.5 global-metadata.dat 读取器（对照 7.0《元数据解密_完整算法_20261215》）

8.5 参数（从 UserAssembly.dll RVA 0x2a0ff0 初始化函数 + .rdata 头模板 0xde7f78 反出）：
  s_GlobalMetadata = buf + 0x198                       （7.0 为 +0x118）
  header blob      = UA .rdata VA 0xde7f78 (file 0xde6978)，长 0x198，开头 MHY\\0

  字符串池（同 7.0 原语 A，常数换新）:
    POOL_ABS = 0x198 + (0xef65aa25 + blob[0xa0]) = 0x2707e7c
    id: len = id>>24, index = id&0xffffff
    key = index*0x34f23a75b0b4302a + 0x40136ba835260bb9  (mod 2^64)
    每 8 字节 plain = cipher ^ key; key += 0x5227ed4d058667da

  类型表:  S(0x347870c) abs 0x34788a4, stride 0x52, count 72980
    +0x10 name      = (u32 + 0x86085dc4)
    +0x14 namespace = u32 ^ 0x4aefde1a
    +0x18 methodStart = u32 ^ 0x1558f1be    +0x3e methodCount(u16) = ^ 0x7184
    +0x1c fieldStart  = u32 ^ 0x5c2b4bb4    +0x3c fieldCount(u16)  = ^ 0xc6ce
    +0x46 count ^ 0x2f87 / +0x50 start ^ 0x5df0 -> u32 索引表 S(0x3356b78)

  方法表:  S(0x177d6dc) abs 0x177d874, stride 0x1e (30B), count 527048
    prf(i) = ((((i*0x1eb4e398a790)>>13) ^ 0x13f45cfa) * 0x44bf3766) & 0xffffffff
    +0x10 name = ((u32 ^ 0x6e58b207) - prf(i))
    +0x0c parameterStart = (u32 + 0xf746980e - prf(i)) & 0xffffffff
    +0x1c u8 parameterCount = ((b ^ 0x56) - (prf(i)&0xff)) & 0xff

  参数字段表: S(0x33e07c) abs 0x33e214, stride 12, count 432866 (= Σ method.paramCount)
    prf(k) = (((((k*0x2d291ac1215c + 0xfb3458a069348) >> 20) & 0xffffffff) ^ 0x4c17ae40) + 0x1f2c6901) & 0xffffffff
    +0 name = u32 ^ prf(k) ^ 0x60cc40f0 ^ 0x1c866e4e

  字段表:  S(0x2f71630) abs 0x2f717c8, stride 12, count 340422
    prf(i) = (((i*0xb940de08 + 0xf71a9d98) & 0xffffffff) ^ 0x151fc2a8) + 0x1795e853 & 0xffffffff
    +8 name = (u32 + 0xf36314f1) ^ prf(i)
    +0 typeIdx = u32 ^ prf(i) ^ 0x55961876   (0xffffffff = none)

  属性表:  S(0x12d7f0c) abs 0x12d80a4, stride 14, count 65870
    prf(i) = ((((i*0xd0f62282e80)>>18) * 0x4a510e88) >> 14) ^ 0x559f1d5f
    +0 name = ((u32 ^ 0x29655ed6) - prf(i))

  事件表:  S(0x12d64c0) abs 0x12d6658, stride 18, count 374
    prf(i) = ((( (i*0xe59c7aa4448)>>22) * 0x2b300f57) + 0x337c37248e79704) & 0xffffffff
    +8 name = ((u32 ^ 0x26f5c693) - prf(i))

  泛型形参表: S(0x0) abs 0x198, stride 14, count 2854
    prf(i) = (((((i*0xc7ecc4cb0f6)>>20) * 0x7a768ac4) + 0x3110b81506ac) >> 14) & 0xffffffff
    +0 name = u32 ^ prf(i) ^ 0x4b432b08

  字面量池（同 7.0 原语 B 的位置；100% 有效 UTF-8）:
    offsets S(0x2e647ec) abs 0x2e64984, 99101 个 u32 单调累计偏移 (99100 条字面量)
      prf(i) = ((((i*0x1bc02fd7) - 0x661b0c88) ^ 0x21c4c593) * 0x70f7d735) & 0xffffffff
      raw(i) -> off[i] = ((u32 + 0xc10e2a29) & 0xffffffff) ^ prf(i)
    data  S(0x3a2f1c4) abs 0x3a2f35c, 2,925,132 B (明文 = 长度前缀? 否, 直接 UTF-8 密文)
      key(i) = 0x6f08c6ce393e9ca0 * (((0x184607e97d9366c7 ^ (0x6d9543829a1b617e + 0x64f9aa9e5b8b6276 * (0x10476bbe38660778 ^ (0x203d78452d40e24f * i))))))
      per 8B: plain = cipher ^ key; key += 0x799e3c1844161df0

  usage 8B 条目表 S(0x833228) abs 0x8333c0, count 1,110,002:
    prf(k) = (((k*0x72a98907f0c48 + 0x5456fe392bf38) >> 19) & 0xffffffff)
    w0 = (u32[0] - prf(k) + 0x8bf4f817); cat = (w0>>29)-1 (0..6), index = w0 & 0x1fffffff
    w1 = (u32[4] - prf(k) + 0xb46730ca)
    cat 映射(7.0 的 1-based): 0 TypeInfo / 1 Type(空) / 2 MethodDef / 3 FieldInfo / 4 StringLiteral / 5 MethodRef / 6 FieldRef

  usage range 前缀表 S(0x1def18) abs 0x1df0b0, 348,932 个 u32 单调 start:
    prf(i) = ((((i*0xd89a ^ 0x2169df0f) * 0x1dab3c43 ^ 0x603c3f30) * 0x5b9de2e3) >> 18) & 0xffffffff
    val(i) = ((u32 ^ 0x6d4ea94b) - prf(i)) & 0xffffffff

  镜像名（206，startup-metadata.dat）: 0x2670c, stride 0x28
    name pid = (u32[+4] - i*0x97999b96 + 0x3311079a)
  程序集简单名（206，startup-metadata.dat）: 0x243a4, stride 0x2c
    +0x20 name pid = (u32 + 0xf8858ac4) ^ (((i*0x9bd480 + 0x3a437cf5) ^ 0x4ff2d37e) & 0xffffffff)
"""
import struct
import sys

M64 = (1 << 64) - 1
M32 = 0xFFFFFFFF

POOL_ABS = 0x2707E7C
STR_A = 0x34F23A75B0B4302A
STR_B = 0x40136BA835260BB9
STR_C = 0x5227ED4D058667DA

TYPE_ABS, TYPE_STRIDE, TYPE_COUNT = 0x34788A4, 0x52, 72980
METHOD_ABS, METHOD_STRIDE, METHOD_COUNT = 0x177D874, 0x1E, 527048
PARAM_ABS, PARAM_STRIDE, PARAM_COUNT = 0x33E214, 12, 432866
FIELD_ABS, FIELD_STRIDE, FIELD_COUNT = 0x2F717C8, 12, 340422
PROP_ABS, PROP_STRIDE, PROP_COUNT = 0x12D80A4, 14, 65870
EVENT_ABS, EVENT_STRIDE, EVENT_COUNT = 0x12D6658, 18, 374
GPARAM_ABS, GPARAM_STRIDE, GPARAM_COUNT = 0x198, 14, 2854
LIT_OFF_ABS, LIT_OFF_COUNT = 0x2E64984, 99101
LIT_DATA_ABS, LIT_DATA_END, LIT_COUNT = 0x3A2F35C, 0x3CF95A8, 99100
USAGE_ABS, USAGE_COUNT = 0x8333C0, 1110002
USAGE_RANGE_ABS, USAGE_RANGE_COUNT = 0x1DF0B0, 348932
IMG_STARTUP, IMG_STRIDE, IMG_COUNT = 0x2670C, 0x28, 206
ASM_STARTUP, ASM_STRIDE, ASM_COUNT = 0x243A4, 0x2C, 206


class Meta85:
    def __init__(self, meta_path, startup_path=None):
        self.buf = open(meta_path, "rb").read()
        self.st = open(startup_path, "rb").read() if startup_path else b""
        self._cache = {}

    def dec_str(self, pid):
        pid &= M32
        if pid in self._cache:
            return self._cache[pid]
        if pid == 0xFFFFFFFF:
            return None
        ln = (pid >> 24) & 0xFF
        idx = pid & 0xFFFFFF
        if ln == 0:
            val = ""
        elif ln > 0x100 or POOL_ABS + idx + ((ln + 7) // 8) * 8 > len(self.buf):
            val = None
        else:
            key = (idx * STR_A + STR_B) & M64
            out = bytearray()
            for b in range((ln + 7) // 8):
                c = struct.unpack_from("<Q", self.buf, POOL_ABS + idx + b * 8)[0]
                out += struct.pack("<Q", c ^ key)
                key = (key + STR_C) & M64
            try:
                val = bytes(out[:ln]).split(b"\0")[0].decode("utf-8")
            except UnicodeDecodeError:
                val = None
        self._cache[pid] = val
        return val

    # ---- type table ----
    def type_rec(self, i):
        r = TYPE_ABS + i * TYPE_STRIDE
        d = lambda o: struct.unpack_from("<I", self.buf, r + o)[0]
        w = lambda o: struct.unpack_from("<H", self.buf, r + o)[0]
        return {
            "idx": i,
            "name": self.dec_str((d(0x10) + 0x86085DC4) & M32),
            "namespace": self.dec_str(d(0x14) ^ 0x4AEFDE1A),
            "methodStart": d(0x18) ^ 0x1558F1BE,
            "methodCount": w(0x3E) ^ 0x7184,
            "fieldStart": d(0x1C) ^ 0x5C2B4BB4,
            "fieldCount": w(0x3C) ^ 0xC6CE,
            "ifaceOrNestedCount": w(0x46) ^ 0x2F87,
            "ifaceOrNestedStart": w(0x50) ^ 0x5DF0,
        }

    def types(self):
        return [self.type_rec(i) for i in range(TYPE_COUNT)]

    # ---- method table ----
    def method_rec(self, i):
        r = METHOD_ABS + i * METHOD_STRIDE
        prf = ((((i * 0x1EB4E398A790) >> 13) ^ 0x13F45CFA) * 0x44BF3766) & M32
        d = lambda o: struct.unpack_from("<I", self.buf, r + o)[0]
        return {
            "idx": i,
            "name": self.dec_str(((d(0x10) ^ 0x6E58B207) - prf) & M32),
            "paramStart": (d(0x0C) + 0xF746980E - prf) & M32,
            "paramCount": ((self.buf[r + 0x1C] ^ 0x56) - (prf & 0xFF)) & 0xFF,
        }

    def methods(self):
        return [self.method_rec(i) for i in range(METHOD_COUNT)]

    # ---- parameter table ----
    def param_name(self, k):
        r = PARAM_ABS + k * PARAM_STRIDE
        p = ((((k * 0x2D291AC1215C + 0xFB3458A069348) >> 20) & M32) ^ 0x4C17AE40)
        p = (p + 0x1F2C6901) & M32
        raw = struct.unpack_from("<I", self.buf, r)[0]
        return self.dec_str(raw ^ p ^ 0x60CC40F0 ^ 0x1C866E4E)

    # ---- field table ----
    def field_rec(self, i):
        r = FIELD_ABS + i * FIELD_STRIDE
        prf = ((((i * 0xB940DE08 + 0xF71A9D98) & M32) ^ 0x151FC2A8) + 0x1795E853) & M32
        raw0, raw4, raw8 = struct.unpack_from("<III", self.buf, r)
        return {
            "idx": i,
            "name": self.dec_str(((raw8 + 0xF36314F1) & M32) ^ prf),
            "typeIdx": raw0 ^ prf ^ 0x55961876,
        }

    def fields(self):
        return [self.field_rec(i) for i in range(FIELD_COUNT)]

    # ---- property table ----
    def prop_name(self, i):
        raw = struct.unpack_from("<I", self.buf, PROP_ABS + i * PROP_STRIDE)[0]
        prf = (((((i * 0xD0F62282E80) >> 18) * 0x4A510E88) >> 14) ^ 0x559F1D5F) & M32
        return self.dec_str(((raw ^ 0x29655ED6) - prf) & M32)

    # ---- event table ----
    def event_name(self, i):
        raw = struct.unpack_from("<I", self.buf, EVENT_ABS + i * EVENT_STRIDE + 8)[0]
        prf = ((((i * 0xE59C7AA4448) >> 22) * 0x2B300F57) + 0x337C37248E79704) & M32
        return self.dec_str(((raw ^ 0x26F5C693) - prf) & M32)

    # ---- generic param table ----
    def gparam_name(self, i):
        raw = struct.unpack_from("<I", self.buf, GPARAM_ABS + i * GPARAM_STRIDE)[0]
        prf = (((((i * 0xC7ECC4CB0F6) >> 20) * 0x7A768AC4) + 0x3110B81506AC) >> 14) & M32
        return self.dec_str(raw ^ prf ^ 0x4B432B08)

    # ---- literal pool ----
    @staticmethod
    def lit_prf(i):
        return ((((i * 0x1BC02FD7 - 0x661B0C88) & M32) ^ 0x21C4C593) * 0x70F7D735) & M32

    def lit_off(self, i):
        raw = struct.unpack_from("<I", self.buf, LIT_OFF_ABS + i * 4)[0]
        return ((raw + 0xC10E2A29) & M32) ^ self.lit_prf(i)

    @staticmethod
    def lit_key(i):
        r11 = (0x203D78452D40E24F * i) & M64
        r9 = 0x10476BBE38660778 ^ r11
        r11 = (0x64F9AA9E5B8B6276 * r9) & M64
        r9 = (0x6D9543829A1B617E + r11) & M64
        r11 = 0x184607E97D9366C7 ^ r9
        return (0x6F08C6CE393E9CA0 * r11) & M64

    def literal(self, i):
        s = self.lit_off(i)
        e = self.lit_off(i + 1)
        ln = e - s
        if ln < 0 or LIT_DATA_ABS + s + ln > len(self.buf):
            return None
        if ln == 0:
            return ""
        key = self.lit_key(i)
        out = bytearray()
        for b in range((ln + 7) // 8):
            c = struct.unpack_from("<Q", self.buf, LIT_DATA_ABS + s + b * 8)[0]
            out += struct.pack("<Q", c ^ key)
            key = (key + 0x799E3C1844161DF0) & M64
        try:
            return bytes(out[:ln]).decode("utf-8")
        except UnicodeDecodeError:
            return None

    # ---- metadata usage ----
    @staticmethod
    def usage_prf(k):
        return (((k * 0x72A98907F0C48 + 0x5456FE392BF38) >> 19) & M32)

    def usage_rec(self, k):
        r = USAGE_ABS + k * 8
        raw0, raw1 = struct.unpack_from("<II", self.buf, r)
        p = self.usage_prf(k)
        w0 = ((raw0 - p) + 0x8BF4F817) & M32
        w1 = ((raw1 - p) + 0xB46730CA) & M32
        return {"cat": (w0 >> 29) - 1, "index": w0 & 0x1FFFFFFF, "w1": w1}

    @staticmethod
    def usage_range_prf(i):
        r = (i * 0xD89A) & M64
        r ^= 0x2169DF0F
        r = (r * 0x1DAB3C43) & M64
        r ^= 0x603C3F30
        r = (r * 0x5B9DE2E3) & M64
        return (r >> 18) & M32

    def usage_range(self, i):
        raw = struct.unpack_from("<I", self.buf, USAGE_RANGE_ABS + i * 4)[0]
        return ((raw ^ 0x6D4EA94B) - self.usage_range_prf(i)) & M32

    # ---- images / assemblies (startup-metadata.dat) ----
    def images(self):
        res = []
        for i in range(IMG_COUNT):
            v = struct.unpack_from("<I", self.st, IMG_STARTUP + i * IMG_STRIDE + 4)[0]
            pid = (v - i * 0x97999B96 + 0x3311079A) & M32
            res.append({"idx": i, "name": self.dec_str(pid)})
        return res

    def assemblies(self):
        res = []
        for i in range(ASM_COUNT):
            r = ASM_STARTUP + i * ASM_STRIDE
            prf = ((i * 0x9BD480 + 0x3A437CF5) ^ 0x4FF2D37E) & M32
            v = struct.unpack_from("<I", self.st, r + 0x20)[0]
            res.append({"idx": i, "name": self.dec_str(((v + 0xF8858AC4) & M32) ^ prf)})
        return res


if __name__ == "__main__":
    meta = sys.argv[1] if len(sys.argv) > 1 else r"%BH3ROOT%\8.5\app\client\BH3_Data\Managed\Metadata\global-metadata.dat"
    st = sys.argv[2] if len(sys.argv) > 2 else r"%BH3ROOT%\8.5\app\client\BH3_Data\Managed\Metadata\startup-metadata.dat"
    m = Meta85(meta, st)
    print("types  :", sum(1 for i in range(TYPE_COUNT) if m.type_rec(i)["name"] is not None), "/", TYPE_COUNT)
    print("methods:", sum(1 for i in range(METHOD_COUNT) if m.method_rec(i)["name"] is not None), "/", METHOD_COUNT)
    print("fields :", sum(1 for i in range(FIELD_COUNT) if m.field_rec(i)["name"] is not None), "/", FIELD_COUNT)
    print("params :", sum(1 for i in range(PARAM_COUNT) if m.param_name(i) is not None), "/", PARAM_COUNT)
    print("props  :", sum(1 for i in range(PROP_COUNT) if m.prop_name(i) is not None), "/", PROP_COUNT)
    print("events :", sum(1 for i in range(EVENT_COUNT) if m.event_name(i) is not None), "/", EVENT_COUNT)
    print("gparams:", sum(1 for i in range(GPARAM_COUNT) if m.gparam_name(i) is not None), "/", GPARAM_COUNT)
    print("images :", sum(1 for x in m.images() if x["name"]), "/", IMG_COUNT)
    print("asms   :", sum(1 for x in m.assemblies() if x["name"]), "/", ASM_COUNT)
    print("litstrs:", sum(1 for i in range(LIT_COUNT) if m.literal(i) is not None), "/", LIT_COUNT)
    import collections
    cats = collections.Counter(m.usage_rec(k)["cat"] for k in range(USAGE_COUNT))
    print("usages :", dict(sorted(cats.items())), "total", USAGE_COUNT)
