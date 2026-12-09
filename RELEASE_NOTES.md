# DreamHan Serif VF v1.1.0

把 [Dream Han Serif（梦源宋体）](https://github.com/Pal3love/dream-han-cjk) 的 27 个静态字重重建为单文件可变字体；本版新增**五语种合并的 Full 版**，一个文件用 OpenType 语言系统（`lang`）切换中日韩字形。

## 内容

| 文件 | 语言 | 大小 | SHA-256 |
| --- | --- | --- | --- |
| `DreamHanSerifSCVF.ttf` | 简体中文 | 59.6 MB | `a84cceb03e6903ab74b2942128c061045d752912904eb914bcb7147b12b7461e` |
| `DreamHanSerifTCVF.ttf` | 繁体中文 | 59.6 MB | `1751deba3fd1151a795b537f98d2ce515b9d82077bb59cc0d59e6131a5ec994f` |
| `DreamHanSerifHCVF.ttf` | 香港字形 | 59.6 MB | `6239e0ad09930c0e188147121d4b0750c4feded560b6ecadb5e12941290af671` |
| `DreamHanSerifJVF.ttf` | 日文 | 59.6 MB | `90ea4150fce310bc7fae10cef72207e6e3f3a915782f661d7c1bf376b4d49a9c` |
| `DreamHanSerifKVF.ttf` | 韩文 | 59.6 MB | `63e69d1aad55a35e463ad11e4a6eaffa5a0159555fbcf681d17d8063ac03b5f6` |
| `DreamHanSerifFullVF.ttf` | 五语种合并 | 59.6 MB | `0e88094d67e7fc7b6eaafb24639e44786617c8288958fdeabccd18b879470710` |
| `DreamHanSerifFullVF.ttc` | 五语种合并（5 face） | 61.6 MB | `7ced167f86ca14d675b3f3d18ad257c261921941986e056827b47b24a72e684e` |

前五个文件与 v1.0.0 完全相同（哈希一致），合并版为新增。

## 规格

- TrueType 可变字体：`glyf` + `gvar` + `HVAR` + `VVAR` + `STAT`，UPM 2048
- 字重轴 `wght` 250–900，默认 250，**无 `avar`**（线性映射，与梦源阶梯一致）
- 27 个命名实例 `W1`…`W27`，对应 250 / 275 / … / 900
- 家族名 `Dream Han Serif {SC,TC,HC,J,K,Full} VF`；TC/HC/Full 带本地化名 `夢源明體`
- 度量、`vmtx`、`cmap`（44 779 项）、`GSUB`/`GPOS` 与梦源静态版一致

## 合并版（Full）

五个语种面共享同一套轮廓（`glyf`/`gvar`/`loca`/`hmtx`/`vmtx` 逐字节相同），差异只在 `cmap` 与 GSUB/GPOS/name。合并版因此以一套轮廓为底：

- `cmap` 取五语种并集，默认外壳为 SC
- 各语种的 GSUB lookup 复制进同一字体，注册到各自 `LangSys`（`ZHT ` / `ZHH ` / `JAN ` / `KOR `）
- 用 HarfBuzz 实测比对派生少量补充 `locl`/`vert` 规则，追加到语种**已有**的 feature 记录（HarfBuzz 每个 tag 只认第一个 feature 记录）
- 日文的 `jp78` / `jp83` / `jp90` / `nlck` 可选特性完整保留（584 / 385 / 160 / 215 条替换）

校验（`tools/verify_full.py`，全部 44 779 码点，横向与纵向各测一遍）：

| 语言 | 横向残差 | 纵向残差 |
| --- | --- | --- |
| SC（默认面） | 0 | 0 |
| TC | 72 | 72 |
| HC | 62 | 62 |
| J | 35 | 35 |
| K | 28 | 28 |

残差 100% 落在「多个码点共用一个字形」的字形上，逐条核实无遗漏。原因是单一 `cmap` + 单字替换没有上下文：例如 SC 的 cmap 把部首 U+2E95 与汉字 U+5F50 指向同一字形，繁体面却给部首单独的字形，一个字形无法同时变成两个。按区段统计，绝大多数是 CJK 兼容汉字与部首补充区，常用汉字区每语种仅 1–5 个。

## 用法

```css
@font-face {
  font-family: "Dream Han Serif SC VF";
  src: url("DreamHanSerifSCVF.ttf") format("truetype-variations");
  font-weight: 250 900;
}
```

合并版需把语言传给排版引擎：

```html
<html lang="zh-Hant">   <!-- zh-HK / ja / ko；zh-Hans 或省略 = 简体 -->
```

```css
.zh-hant { font-language-override: "ZHT"; }
.ja      { font-language-override: "JAN"; }
.ko      { font-language-override: "KOR"; }
```

## 校验（字形精度）

全量 65 535 字形与梦源静态版比对（W1/W7/W14/W27）：外框偏差 > 2 单位的字形分别为 2 / 0 / 66 / 0 个，最大 2.37 单位（0.0012 em）；字宽在两端字重逐字一致。

## 与静态版的差异

- 未合并重叠轮廓（TrueType 非零填充渲染一致，点数更多）
- 无 `BASE` 表（`varLib` 无法合并多母版 `BASE`，只影响基线对齐）
- 无 hinting（静态版也只有 `prep`）

## 许可

SIL Open Font License 1.1（见仓库 `LICENSE.txt`）。上游：Adobe Source Han Serif / Pal3love Dream Han CJK。构建脚本：MIT。