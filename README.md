# 解密项目文档与核心脚本汇总

整理日期：2026-12-16

本目录汇总了三个项目的 IL2CPP `global-metadata.dat` 解密/分析文档与核心脚本，原始文件均保留在原工程目录中，本目录为副本。

## 目录结构

```
%REPOROOT%\
├─ README.md
├─ BH3_7.0\
│  ├─ docs\                       元数据解密算法、进展、Morax 字符串解密、还原过程笔记
│  └─ scripts\                    元数据表提取/生成核心脚本；morax\ 为字面量池脚本
├─ BH3_8.5\
│  ├─ docs\                       8.5 对照 7.0 完整算法文档
│  └─ scripts\                    decode85.py 统一解码器
└─ Genshin_7.2\
   ├─ docs\                       原神 7.2 metadata 解密进展、加固分析、7.1.0 私服链路分析
   └─ scripts\                    decode_genshin72.py 统一解码器
```

---

## 1. BH3 7.0

- 原始目录：`%BH3ROOT%\7.0`
- 状态：metadata 97.4% 文件体积已归属；字符串池 34,949 名、字面量池 77,396 条全部离线可解；方法地址 398,316 / 408,458（97.52%）。
- 关键算法：
  - `s_GlobalMetadata = buf + 0x118`
  - 字符串池按 packed id 流式 XOR 解密（`POOL_OFF = 0x24AAC18`）
  - 字面量池 Morax blob（77,396 条）
  - 表字段使用逐 index `prf(i)` / `salt(i)` 扰动（64 位运算后截断）

### 文档
- `docs\元数据解密_完整算法_20261215.md`：总算法文档（表偏移、prf/salt 公式、常量速查、覆盖统计）
- `docs\元数据解密_进展.md`：阶段进展
- `docs\崩坏3_7.0_Morax字符串解密_20261215.md`：Morax 字符串/字面量专项
- `docs\meta_restore\`：还原过程笔记 15 篇（`路线B_算法还原.md` 为主）

### 核心脚本
- `scripts\bh3_meta_decrypt.py`：总解码器（192 张表结构 + 全部字符串）
- `scripts\meta_consts.py`：从 `UserAssembly.dll` 提取解密常量
- 表提取：`extract_types_full.py`、`extract_methods_v2.py`、`extract_fields.py`、`extract_props.py`、`extract_events.py`、`extract_usage.py`、`extract_generic_params.py`、`extract_fdv3.py`、`extract_images3.py`
- 引用/字符串：`scan_lit_xref.py`、`rebuild_strlit.py`、`lit_query.py`、`build_stringmap.py`
- 生成/收尾：`gen_cs.py`、`gen_sigs.py`、`gen_structs2.py`、`gen_method_addr.py`、`gen_props_v2.py`、`gen_types_v5.py`、`gen_nested.py`、`gen_layout_report.py`
- `scripts\morax\`：`bh3_morax_dump.py`、`plain_strings.py`、`merge_strings.py`

> 注：部分脚本内仍保留原始输出路径（如 `%WORKDIR%\_rea\...` 或 `%GAMEDATA%\7.0\...`），复跑前按本机路径调整。

---

## 2. BH3 8.5

- 原始目录：`%BH3ROOT%\8.5`
- 状态：MHY0 / Morax 体系已复刻并验证；字节覆盖 97.82% 归属，2.18% 未知（4 小块）。
- 关键参数：
  - `s_GlobalMetadata = buf + 0x198`
  - 类型表 72,980 条（stride `0x52`），方法表 527,048 条（stride `0x1E`），字段表 340,422 条（stride 12）
  - 参数表 432,866 条、属性表 65,870 条、事件表 374 条、泛型形参 2,854 条、字面量 99,100 条

### 文档
- `docs\元数据_8.5_对照7.0完整算法_20261216.md`

### 核心脚本
- `scripts\decode85.py`：统一解码器（types / methods / fields / params / props / events / gparams / images / assemblies / literals / usage）

---

## 3. Genshin 7.2（实际客户端 7.2.0）

- 原始目录：`%YS72ROOT%`，核心产物目录 `%YS72ROOT%\meta72`
- 状态：已解出字符串池、类型表（89,748）、方法表（741,021，含参数区间/泛型容器/flags）、字段表（445,462）、事件表（632）、属性表（116,277）、参数表（555,919）等；参数表与 `method.parameterStart/Count` 严格闭合。
- 关键参数：
  - `s_GlobalMetadata = buf + 0x210`，头模板 blob 在 exe `.rdata` RVA `0x2807D60`
  - 字符串池 `POOL_ABS = 0x43CCBF4`
  - 类型表 abs `0x13CB0A8`（stride `0x46`），方法表 abs `0x19C8D20`（stride `0x1A`），字段表 abs `0x4066B44`（stride 8），属性表 abs `0x32C858C`（stride 10），参数表 abs `0x3C0C878`（stride 8）

### 文档
- `docs\元数据解密_原神7.2_进展_20261216.md`：metadata 解密公式、表偏移、产物清单（含第 8 节属性/参数/方法补全）
- `docs\元数据与主程序加固分析_20261216.md`：主程序/DLL 加固、驱动、补丁链路分析
- `docs\元神7.1.0私服链路分析.md`：原神 7.1.0 私服链路背景分析

### 核心脚本
- `scripts\decode_genshin72.py`：统一解码器（`dec_str` / `type_rec` / `method_rec` / `field_rec` / `event_rec` / `prop_rec` / `param_rec`）

---

## 待办（Genshin 7.2）

- 泛型容器/泛型实例表（参数表后 `0x404A4F0` 起 4,427 条 ×16B 表，及其后明文 token 数组）
- 字面量池、usage 数组语义、startup-metadata 各段与辅助表
