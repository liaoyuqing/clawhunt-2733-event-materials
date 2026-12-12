# 字体来源与可核验性（PROVENANCE）

本仓库随附两档中文字体，用于在没有安装任何中文系统字体的机器上复现同一套印刷 PDF。
两档字体都由上游可变字体重建而来，重建过程完全确定，可用同一命令复算校验值。

## 1 上游

| 项 | 值 |
| --- | --- |
| 家族 | Noto Sans SC（思源黑体）|
| 版本 | 2.04 |
| 上游文件 | `NotoSansSC-VF.ttf`（可变字体，含 `wght` 轴）|
| 上游字节数 | 17,773,244 |
| 上游 SHA-256 | `763146584cf0710223441356b4395e279021b0806c196614377a7a0174ae074a` |
| 发布页 | https://fonts.google.com/noto/specimen/Noto+Sans+SC |
| 发布页（noto-cjk）| https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004 |
| 许可 | SIL Open Font License 1.1，原文见 `OFL.txt` |

上游可变字体不随仓库分发（17.7 MB），只有两档实例化后的子集随仓库走。
若上游发布新版本，SVF 的 SHA-256 会变，此时以 `OFL.txt` 里的版本声明与本文档记录为准，并重跑重建脚本。

## 2 重建过程（确定的）

```bash
python scripts/bundle_fonts.py --source /path/to/NotoSansSC-VF.ttf
```

脚本做两步，均在 `scripts/bundle_fonts.py` 中显式写出：

1. **实例化**：`fontTools.varLib.instancer.instantiateVariableFont(face, {"wght": 400}, inplace=True, updateFontNames=True)`；
   字重 700 同理。固定轴后保存为静态 TrueType。
2. **子集化**：`fontTools.subset`（命令行等价物 `pyftsubset`）调用 `fontTools.subset.main([... , "--unicodes=<GBK 码位>", "--layout-features=*", "--name-IDs=*", "--drop-tables+=DSIG"])`。
   码位集合由 GBK 双字节区间（0x81–0xFE × 0x40–0xFE）逐个解码得到，再补 ASCII 可见字符与
   `· — ‘ ’ “ ” • … →`（U+00B7 / U+2014 / U+2018 / U+2019 / U+201C / U+201D / U+2022 / U+2026 / U+2192），
   共 21,887 个码位（覆盖人名里的常见生僻字）。

脚本运行时会打印 `subset charset: 21887 code points` 与两档体积，末行 `BUNDLE OK (2 faces)`。

## 3 产物与校验

| 文件 | 字节数 | SHA-256 |
| --- | --- | --- |
| `NotoSansSC-Regular.ttf` | 7,699,512 | `c7ba782152a9e49153f7da9098941d52559ee7f60988dd66fe55545eac459d29` |
| `NotoSansSC-Bold.ttf` | 7,691,816 | `ecb19e08a7ca70c63ed3ca1de77388e390c0a94dda4f11aebb1e15ecac4c71ba` |

校验（任一命令都可独立完成，互不依赖）：

```bash
python scripts/verify_assets.py            # ASSETS OK (2 files)，exit 0

# GNU coreutils 的单行写法（清单是三列，先投影成 sha256sum 认识的两列）
awk '!/^#/ {print $1"  "$3}' assets/fonts/SHA256SUMS | sha256sum -c -
```

Windows PowerShell 等价写法：

```powershell
Get-Content assets/fonts/SHA256SUMS |
  Where-Object {$_ -notmatch '^#' -and $_.Trim()} |
  ForEach-Object {
    $f = $_ -split '\s+'
    $h = (Get-FileHash "assets/fonts/$($f[2])" -Algorithm SHA256).Hash.ToLower()
    if ($h -ne $f[0]) { "MISMATCH $($f[2])" }
  }
```

`SHA256SUMS` 的数据行格式是 `<sha256>  <bytes>  <path>`：摘要与字节数都要对上，缺文件、改字节、
换摘要都会失败。`scripts/build_all.py` 在画第一笔之前先跑同一套校验，失败即中止（fail-closed），
`--skip-asset-verify` 只留给本地开发；`scripts/selfcheck.py` 还会演练「篡改字体后构建必须失败」。

## 6 信任链与 GPG 说明

- 上游固定：Noto Sans SC 2.04 可变主文件 `NotoSansSC-VF.ttf` = 17,773,244 字节，
  SHA-256 `763146584cf0710223441356b4395e279021b0806c196614377a7a0174ae074a`；
  发布页 `https://fonts.google.com/noto/specimen/Noto+Sans+SC` 与
  `https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004`。
- 本地固定：两档子集的 SHA-256 与字节数写在 `SHA256SUMS`，`OFL.txt`（4,585 字节）的 SHA-256
  是 `d2447d33e6eef2c0f0700b347402b0bc169a61074d1489a612aec95ad57b5f05`。
- 可重建：用同一条 `bundle_fonts.py` 命令从上游主文件重建，产物应与 `SHA256SUMS` 里的两条
  摘要逐字节一致；不一致即说明上游变了或子集参数被改过。
- GPG：上游 Noto 发布不提供 GPG 签名，因此不声称签名校验；口径是「上游 sha256 固定 + 本地清单 +
  构建期强制校验」三重，任一层对不上都会在克隆后的第一条命令里暴露。
- 威胁模型：字体只经 reportlab（pdfmetrics）与 fontTools 解析，不执行其中任何数据；PyMuPDF 只读本仓库
  生成的 PDF；构建期没有网络下载，也没有 `shell=True` 子进程。

## 4 为什么内嵌而不是要求系统安装

- 交付物要求「克隆即可复现」：客户或复核方机器上通常没有 Noto Sans SC，若依赖系统字体，
  同一份脚本在 macOS / Windows / 容器里会出不同字形宽度，批量字号自适应结果也就不同。
- 内嵌后 PDF 里嵌的是同一个字体子集，`fit:` 记录、行宽与裁切位置都可以逐字节复现。
- 体积代价约 14.6 MB，换来的是离线、跨平台一致；若只想要轻量版，删掉 `assets/fonts` 后
  `scripts/theme.py` 会退回系统的思源黑体或 reportlab 内置 `STSong-Light`，构建不会失败（字形会变）。

## 5 子集之外的字符

仓库字体是 GBK 子集，GBK 之外的生僻字（例如部分人名用字）会缺字形。这时用上游完整字体同名覆盖
`assets/fonts/NotoSansSC-Regular.ttf` / `-Bold.ttf` 即可，代码无需改动；覆盖后记得同步更新 `SHA256SUMS`。
