# DreamHan Serif VF v1.0.0

把 [Dream Han Serif（梦源宋体）](https://github.com/Pal3love/dream-han-cjk) 的 27 个静态字重重建为单文件可变字体。

## 内容

| 文件 | 语言 | 大小 | SHA-256 |
| --- | --- | --- | --- |
| `DreamHanSerifSCVF.ttf` | 简体中文 | 59.6 MB | `a84cceb03e6903ab74b2942128c061045d752912904eb914bcb7147b12b7461e` |
| `DreamHanSerifTCVF.ttf` | 繁体中文 | 59.6 MB | `1751deba3fd1151a795b537f98d2ce515b9d82077bb59cc0d59e6131a5ec994f` |
| `DreamHanSerifHCVF.ttf` | 香港字形 | 59.6 MB | `6239e0ad09930c0e188147121d4b0750c4feded560b6ecadb5e12941290af671` |
| `DreamHanSerifJVF.ttf` | 日文 | 59.6 MB | `90ea4150fce310bc7fae10cef72207e6e3f3a915782f661d7c1bf376b4d49a9c` |
| `DreamHanSerifKVF.ttf` | 韩文 | 59.6 MB | `63e69d1aad55a35e463ad11e4a6eaffa5a0159555fbcf681d17d8063ac03b5f6` |

## 规格

- TrueType 可变字体：`glyf` + `gvar` + `HVAR` + `VVAR` + `STAT`，UPM 2048
- 字重轴 `wght` 250–900，默认 250，**无 `avar`**（线性映射，与梦源阶梯一致）
- 27 个命名实例 `W1`…`W27`，对应 250 / 275 / … / 900
- 家族名 `Dream Han Serif {SC,TC,HC,J,K} VF`；TC/HC 本地化名 `夢源明體`
- 度量、`vmtx`、`cmap`（44 779 项）、`GSUB`/`GPOS`（483 特性）与梦源静态版一致

## 为什么不是合并静态 TTC

梦源静态 TTC 在生成时做过「合并重叠轮廓」，相邻字重之间有 3.5 万–6.3 万个字形点数不一致，已经无法插值。本字体因此回溯到 Adobe Source Han Serif VF 的 CFF2 母版重建：在 250/900 取轮廓、双母版联合转二次曲线（点数点序严格一致），再用 `varLib` 生成 `gvar`。

## 校验

全量 65 535 字形与梦源静态版比对（W1/W7/W14/W27）：

| 字重 | 外框偏差 > 2 单位 | 最大偏差 |
| --- | --- | --- |
| W1 (250) | 2 / 65535 | 2.14 单位 |
| W7 (400) | 0 / 65535 | 1.97 单位 |
| W14 (575) | 66 / 65535 | 2.37 单位 |
| W27 (900) | 0 / 65535 | 1.86 单位 |

2 单位 = 0.001 em。残差来自梦源在 1000 UPM 下插值取整再 ×2.048，而非字形设计差异。字宽在两端字重逐字一致，中间字重差 ≤1.8 单位。

## 与静态版的差异

- 未合并重叠轮廓（TrueType 非零填充渲染一致，点数更多）
- 无 `BASE` 表（`varLib` 无法合并多母版 `BASE`，只影响基线对齐）
- 无 hinting（静态版也只有 `prep`）

## 用法

```css
@font-face {
  font-family: "Dream Han Serif SC VF";
  src: url("DreamHanSerifSCVF.ttf") format("truetype-variations");
  font-weight: 250 900;
}
```

## 许可

SIL Open Font License 1.1（见仓库 `LICENSE.txt`）。上游：Adobe Source Han Serif / Pal3love Dream Han CJK。构建脚本：MIT。