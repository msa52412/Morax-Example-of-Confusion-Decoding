# morax —— 崩坏3 7.0 字符串产物（Morax 字面量池 + 明文常量池）

> 生成日期 2026-12-15　目标：`7.0\BH3_Data\Managed\Metadata\global-metadata.dat`（56,440,956 B）
> 过程文档：`..\..\docs\崩坏3_7.0_Morax字符串解密_20261215.md`

## 文件

| 文件 | 说明 |
|---|---|
| `bh3_morax_strings.tsv` | **Morax 字面量池** 77,355 条，`idx<TAB>text`（idx 0..77395；控制字符转义成 `\t\n\r`） |
| `bh3_plain_strings.tsv` | **明文常量池** 9,650 条唯一串（41,855 次出现），`offset<TAB>count<TAB>text`（metadata 0x1D7xxxx~0x1E4xxxx 区段的 u32 长度前缀串） |
| `bh3_strings_all.tsv` | **合并去重** 78,952 条，`text<TAB>src(M/P/MP)<TAB>morax_idx<TAB>plain_off` |
| `bh3_morax_dump.py` | Morax 字面量解码器（输出 `bh3_morax_strings.tsv`） |
| `plain_strings.py` | 明文常量池提取器（输出 `bh3_plain_strings.tsv`，4 对齐候选驱动） |
| `merge_strings.py` | 合并两池（输出 `bh3_strings_all.tsv`） |

上层 `..\xref.py`（RIP 相对 xref 扫描，numpy）与 `..\dis_rva.py`（capstone 窗口反汇编）是定位 Morax 解码函数用的工具。

## 关键常量（BH3 7.0，其余 build 需重取）

```
body base  = global-metadata.dat[0x118:]
ENTRY_OFF  = 0x1EC6620   STR_OFF = 0x3185984
mask(idx)  = (((idx*0x1AB6B1E4CD9A)>>11)*0x6595FC2F ^ 0x790A43A40000)>>17
len        = hi - mask - 0x25C2F1A9
off        = (lo ^ 0x2BE4EEE9) - mask
key0       = ((((idx*0x54CCBD2A6C08DF18 ^ 0x25450C2973B42381) * 0x174BDB9B4B2EC230
               ^ 0x6F7A46CC48B4908D) * 0x2BB71BC476FEFD2E) - 0x0EEA8D685E597BCC)
每 8 字节: plain = enc ^ key ; key += 0x5BB8DBE022B62203    （全程 mod 2^64）
```

- 解码函数：`UserAssembly.dll` RVA `0x43ACF0`；初始化 `0x43EC20` 把 `[0x1899DBB0F8]` 设为 `文件基址 + 0x118`
- header 块：`.rdata` 文件偏移 `0x81975F4`（首 4 字节 tag `714D2F65`）；`[blob+0x9C]+0xB36728D1 = ENTRY_OFF`，
  `[blob+0x68]+0xAC294393 = STR_OFF`
- 名字池是另一套：`0x43AB50`（packed id `len<<24|index`，`base+0x24AAC18`，见 `rea\_rea\bh3_meta_decrypt.py`）

## 覆盖校验

`rea\_rea\src\*.cs` 的 7,328 个 `const string`（5,544 唯一）：仅 Morax 池缺 424 → 合并明文池后缺 0。
