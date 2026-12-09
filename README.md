# Dream Han Serif 可变字体（VF）

把 [Dream Han Serif（梦源宋体）](https://github.com/Pal3love/dream-han-cjk) 的 27 个静态字重重建为**单文件可变字体**，字重轴 `wght` 250–900，27 个命名实例 W1–W27。

另外提供**五语种合并的 Full 版**：同一个文件里用 OpenType 语言系统（`lang` / `font-language-override`）切换中日韩字形，`cmap`、`GSUB` 特性、`jp78`/`jp83`/`jp90`/`nlck` 全部保留。

**下载**：[Releases](https://github.com/kelsuita/dream-han-serif-vf/releases/latest) 里有五个 `DreamHanSerif<LANG>VF.ttf`，以及合并版 `DreamHanSerifFullVF.ttf` / `.ttc`。本仓库只放脚本和文档，二进制不进 Git。

## 产出

| 文件 | 语言 | 大小 |
| --- | --- | --- |
| `out/DreamHanSerifSCVF.ttf` | 简体中文 | ≈ 59.6 MB |
| `out/DreamHanSerifTCVF.ttf` | 繁体中文 | ≈ 59.6 MB |
| `out/DreamHanSerifHCVF.ttf` | 香港字形 | ≈ 59.6 MB |
| `out/DreamHanSerifKVF.ttf` | 韩文 | ≈ 59.6 MB |
| `out/DreamHanSerifJVF.ttf` | 日文 | ≈ 59.6 MB |
| `out/DreamHanSerifFullVF.ttf` | 五语种合并 | ≈ 59.6 MB |
| `out/DreamHanSerifFullVF.ttc` | 五语种合并（TTC，5 个 face） | ≈ 61.6 MB |

格式为 TrueType 可变字体（`glyf` + `gvar` + `HVAR` + `VVAR`），UPM 2048，与 DreamHan 静态版一致。

命名：

| 语言 | 家族名 | 本地化名 |
| --- | --- | --- |
| SC | Dream Han Serif SC VF | 梦源宋体 SC VF |
| TC | Dream Han Serif TC VF | 夢源明體 TC VF |
| HC | Dream Han Serif HC VF | 夢源明體 HC VF |
| J | Dream Han Serif J VF | — |
| K | Dream Han Serif K VF | — |

- PostScript 名 `DreamHanSerif<LANG>VF-Regular`
- `wght` 轴 250–900，默认 250（与静态版 W1 相同的默认字重）
- 命名实例 `W1`…`W27`（250 / 275 / … / 900，每档 +25）

## 为什么不能直接合并 27 个 TTC

梦源宋体发布的是「静态实例」，其生产链是：

```
思源宋体 CFF2 可变字体 → 按字重实例化 → 三次转二次曲线 → 合并重叠轮廓
```

**合并重叠轮廓（remove overlap）会改变点序和点数**。逐字比对 27 个 TTC 的相邻字重可以发现：约 6.5 万个字形中，有 3.5 万–6.3 万个字形的点数不一致，无法直接互操作（interpolation 要求点数与点序完全一致）。因此不能把静态 TTC 拼成可变字体。

## 实际做法：回溯母版

1. 下载思源宋体可变母版 `SourceHanSerif{VF,SC-VF,TC-VF,HC-VF,K-VF}.otf`（`release/Variable/OTF`）。
   检查 `GDEF` 的 ItemVariationStore：只有 **1 个区域** `(start 0 / peak 1 / end 1)`，即思源宋体 VF 本身就是 **2 个轮廓母版**（ExtraLight / Heavy）+ 一次线性插值。
2. 在该 VF 上分别取 `wght=250` 与 `wght=900` 的轮廓，**双母版联合**转二次曲线（`fontTools.cu2qu.cu2qu.curves_to_quadratic` 一次处理两条三次曲线，共享分段点），保证两个母版的点数、点序严格一致，误差上限 1 单位（0.001 em）。
3. 1000 UPM → 2048 UPM（DreamHan 的 UPM），重建 `glyf`/`hmtx`/`vmtx`；
   竖直度量先用源字体 `VORG`（880 @1000 → 1802 @2048）减 `yMax` 粗算，随后**把 `vmtx` 整表换成 DreamHan W1/W27 静态版的值**——
   梦源静态版的 `tsb` 并不严格等于 `VORG − yMax`（8623 个字形差 1–4 单位，3 个字形差到 26 单位）。
4. `fontTools.varLib` 生成 `gvar`/`HVAR`/`VVAR`/`fvar`/`STAT`。
5. 套用 DreamHan 的命名表、`OS/2`、`hhea`/`vhea`、`head`、`gasp`，以及**逐字的 `vmtx`**
   （梦源静态版的竖直度量并非严格等于 `VORG − yMax`，直接照抄才逐字一致）；保存后再按字节修补 `head` 的 yMin/yMax 并重建校验和。

### 关于 avar（重要）

思源宋体 VF 自带非线性的 `avar`。但梦源宋体的 W1–W27 是**在归一化设计空间里等距取样**（t = (k−1)/26），而不是在用户字重坐标里等距——去掉 `avar` 后的思源 VF 在 t=(k−1)/26 处与 DreamHan 静态版吻合到 0.1 单位（见 `tools/compare_vf.py` 的早期比对）。

因此输出**不带 `avar`**：`wght` 用户坐标线性映射到归一化坐标。这样 `wght=400` 就是 DreamHan 的 W7，`wght=575` 是 W14，以此类推。

## 验证

`tools/verify_ttf_vf.py` 用全量字形（65 535 个）比较本 VF 在 W1/W7/W14/W27 处与 DreamHan 静态 TTC 的外框与宽度：

| 字重 | 外框偏差 > 2 单位的字形 | 最大偏差 |
| --- | --- | --- |
| W1 (250) | 2 / 65535 | 2.14 单位 |
| W7 (400) | 0 / 65535 | 1.97 单位 |
| W14 (575) | 66 / 65535 | 2.37 单位 |
| W27 (900) | 0 / 65535 | 1.86 单位 |

`tools/verify_sample.py` 对 TC/HC/K/J 各抽样 1 500 个字形（W1/W7/W14/W27），结果同量级：外框最大偏差 2.06 单位，超过 2 单位的字形 0–2 个。

其他一致性检查：

- `vmtx` 与各语言静态版**逐字 0 差异**
- `cmap` 44 779 项与静态版完全相同，并补齐 Mac Roman 子表 `(1,0,6)`
- `GSUB`/`GPOS` 483 个特性、7 个脚本相同
- `head` yMin/yMax = −586 / 2357，所有表校验和合法

2 单位 = 0.001 em，在 100 px 下约 0.1 px。残差来自 DreamHan 在 **1000 UPM** 下插值、逐坐标取整、再 ×2.048 放大，而本 VF 直接在 2048 UPM 下插值，误差叠加到 2 单位出头（仅中间字重的 0.1% 字形）。字宽在两端字重完全一致，中间字重差异 ≤ 1.8 单位，同源于此取整。

## 五语种合并版（Full）

五个语种 VF 的 `glyf` / `gvar` / `hmtx` / `vmtx` / `loca` **逐字节相同**（表级 SHA-256 一致），只有 `cmap`、`GSUB`、`GPOS`、`name` 随语种变化。所以 Full 版以一套轮廓为底，把语种差异表达成 OpenType 语言系统：

1. `cmap` 取五语种并集（44 779 项），外壳引用 SC（默认面）。
2. 把 TC/HC/J/K 面的 GSUB lookup 复制进合并字体，注册到各自的 `LangSys`（`ZHT ` / `ZHH ` / `JAN ` / `KOR `）。同名字形按**字形索引**翻译（五个 face 的 post 名不同，轮廓池相同）。
3. 用 HarfBuzz 实测派生「补充单字替换」规则：对每个码点分别用 `一` 包裹后 shape，比较「当前合并字体」与「目标语种面」的结果，差异装进该语种已有的 `locl` / `vert` 特性。
4. J 面的 `jp78` / `jp83` / `jp90` / `nlck` 四个可选特性一并复制（584 / 385 / 160 / 215 条替换）。

两个踩过的坑：

- **HarfBuzz 对每个 `LangSys` 的每个 feature tag 只取第一个 feature 记录**。新建一个 `locl` 记录挂到 `FeatureIndex` 上不会生效——必须追加到该语种**已有**的 `locl`（JAN 315 / KOR 316 / ZHH 317 / ZHS 318 / ZHT 319）和 `vert`（426–431）记录里。
- **单字替换没有上下文**。如果两个码点最终落到同一个字形却需要不同目标，一个 lookup 无法同时满足。派生规则时按字形聚合并投票（优先保持现状），少数派必然残留——这是「单一 cmap」的结构性下限，不是漏做。

结果：合并后 SC（默认面）与 SC 面 0 差异；TC/HC/J/K 的横向与纵向残差分别是 72 / 62 / 35 / 28，**全部**落在「多个码点共用一个字形」的字形上（`tools/verify_full.py` 会逐条核对并统计）。按区段分布，绝大多数是 CJK 兼容汉字（U+F900–FAFF）与部首补充区，常用汉字区只有 1–5 个：

| 语言 | 残差（横向 = 纵向） | 兼容汉字 | 部首补充 + 康熙部首 | 常用汉字区 | 其他（Ext-B / 标点） |
| --- | --- | --- | --- | --- | --- |
| TC | 72 | 47 | 19 | 1 | 5 |
| HC | 62 | 40 | 15 | 3 | 4 |
| J | 35 | 15 | 10 | 5 | 5 |
| K | 28 | 4 | 16 | 4 | 4 |

典型例子：SC 的 `cmap` 把 U+2E95（部首「⼕」）和 U+5F50（汉字「彐」）指向同一个字形，而繁体面给部首用了专门的部首字形——一个字形没法同时变成两个，合并版保留汉字字形。

`tools/inspect_full_ttc.py` 确认 TTC 的 5 个 face 共享 `glyf`/`loca`/`gvar`/`hmtx`/`vmtx`/`HVAR`/`VVAR`，各自独立的只有 `GSUB`/`GPOS`/`cmap`/`name`。

## 与 DreamHan 静态版的差异

- **没有合并重叠轮廓**。思源母版保留笔画自交（重叠）的原始轮廓，TrueType 非零环绕填充规则下渲染结果一致；但点数比静态版多，字形轮廓的节点结构不同。
- **未包含 `BASE` 表**（`varLib` 无法合并多母版的 `BASE`；该表只影响基线对齐，可忽略）。
- **无 hinting**（DreamHan 静态版也只有 `prep`，实际几乎无指令）。
- `head` 的 yMin/yMax 沿用 DreamHan 的 −586 / 2357（而不是轮廓实际极值），与静态版保持一致；方法是保存后做字节级修补 + 重算校验和。
- 横向/纵向度量的端点字重与静态版逐字一致；`cmap`（44 779 项）、`GSUB`/`GPOS`（483 个特性）、`vmtx` 均与梦源静态版对齐，Mac Roman 子表 `(1,0,6)` 也补上了。
- Full 版是「一个字形池 + 五套语言规则」，不是把五个文件简单拼起来：SC 面 0 差异，其余语种合计 197 个码点（每方向）因共用字形无法区分而沿用 SC 字形，详见上文统计。

## 使用

CSS：

```css
@font-face {
  font-family: "Dream Han Serif SC VF";
  src: url("DreamHanSerifSCVF.ttf") format("truetype-variations");
  font-weight: 250 900;
}
body { font-family: "Dream Han Serif SC VF", serif; }
h1 { font-weight: 700; }         /* 或 250..900 之间任意值 */
```

设计软件中作为可变字体加载，可在字重轴 250–900 上连续拖动，或直接选命名实例 W1–W27。

### 合并版怎么选语言

Full 版靠 OpenType 语言系统切换字形，所以必须把语言传给排版引擎：

```html
<html lang="zh-Hant">  <!-- 或 zh-HK / ja / ko；zh-Hans 或省略 = 简体 -->
```

```css
/* 页面语言不可控时，用 CSS 强制 */
.zh-hant { font-language-override: "ZHT"; }
.ja      { font-language-override: "JAN"; }
.ko      { font-language-override: "KOR"; }
```

桌面软件（Figma、Illustrator、Word）一般跟随「语言」或「东亚语言」设置；不设置语言时按简体（SC）渲染。若只用一个语种，直接用对应的 `DreamHanSerif<LANG>VF.ttf` 更省心。

## 复现

```powershell
# 1. 下载母版（一次性，约 275 MB）
#    https://github.com/adobe-fonts/source-han-serif/release/Variable/OTF
#    SourceHanSerifSC-VF.otf / TC / HC / K / SourceHanSerif-VF.otf(日文)
#    放到 vf_src/ ，日文版命名 SourceHanSerifJ-VF.otf

# 2. 构建单个语言
python tools/ttf_vf.py --lang SC

# 3. 构建全部
python tools/build_all.py

# 4. 校验
python tools/verify_ttf_vf.py SC

# 5. 合并五语种（生成的 TTF + TTC）
python tools/build_full.py --ttc

# 6. 校验合并版的语种行为与结构
python tools/verify_full.py
python tools/inspect_full_ttc.py
```

`out/cache/<LANG>-masters.pkl` 缓存了转换后的两个母版（约 400 MB），`<LANG>-built.ttf` 缓存了 `varLib` 的产物；删掉即可从头重算。

## 依赖

Python 3.12 + `fonttools` 4.68（`pip install fonttools`）。未使用 `cffsubr`/`afdko`。

## 许可

- 字体：SIL Open Font License 1.1（见 `LICENSE.txt`）。母版来自 Adobe Source Han Serif，DreamHan 亦为 OFL；派生字体的名称表中保留版权、许可与来源信息。家族名不含上游保留名 "Source"。
- `tools/` 下的脚本：MIT。
- 说明：本仓库只做「静态实例 → 可变字体」的重建，未修改字形设计。